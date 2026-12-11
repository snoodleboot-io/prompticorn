"""`AtomicApply` on its own: generic staged-files-plus-restore (PRO-122)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from prompticorn.lockfile.atomic_apply import AtomicApply


def tree(root: Path) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes() if p.is_file() else b"<dir>"
        for p in sorted(root.rglob("*"))
    }


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "a.md").write_text("a", encoding="utf-8")
    (tmp_path / "meta").mkdir()
    (tmp_path / "meta" / "lock").write_text("old lock", encoding="utf-8")
    (tmp_path / "keep.txt").write_text("untracked", encoding="utf-8")
    return tmp_path


def test_success_commits_every_staged_file(root: Path) -> None:
    with AtomicApply(root, ["out/", "meta"]) as tx:
        tx.stage_all({"meta/lock": "new lock", "meta/extra": b"beside the lock"})
        tx.commit()

    assert (root / "meta" / "lock").read_text() == "new lock"
    assert (root / "meta" / "extra").read_bytes() == b"beside the lock"
    assert not list(root.rglob("*.prompticorn-staging"))


def test_exception_restores_changed_deleted_and_created(root: Path) -> None:
    before = tree(root)

    with pytest.raises(RuntimeError):
        with AtomicApply(root, ["out/", "meta"]):
            (root / "out" / "a.md").write_text("changed")
            (root / "out" / "new.md").write_text("created")
            (root / "meta" / "lock").unlink()
            raise RuntimeError("boom")

    assert tree(root) == before


def test_directories_created_by_the_attempt_are_removed(root: Path) -> None:
    before = tree(root)

    with pytest.raises(RuntimeError):
        with AtomicApply(root, [".github/copilot.md", "meta"]):
            (root / ".github").mkdir()
            (root / ".github" / "copilot.md").write_text("x")
            raise RuntimeError

    assert tree(root) == before


def test_failure_midway_through_the_renames_restores_everything(root: Path, monkeypatch) -> None:
    before = tree(root)
    real = os.replace
    calls = []

    def second_fails(source, destination):
        calls.append(destination)
        if len(calls) == 2:
            raise OSError("second rename fails")
        real(source, destination)

    monkeypatch.setattr(os, "replace", second_fails)

    with pytest.raises(OSError):
        with AtomicApply(root, ["meta"]) as tx:
            tx.stage_all({"meta/a": "1", "meta/b": "2"})
            tx.commit()

    assert len(calls) == 2
    assert tree(root) == before


def test_staging_outside_the_tracked_paths_is_refused(root: Path) -> None:
    with AtomicApply(root, ["meta"]) as tx:
        with pytest.raises(ValueError):
            tx.stage("keep.txt", "x")


def test_untracked_files_are_left_alone(root: Path) -> None:
    with pytest.raises(RuntimeError):
        with AtomicApply(root, ["out/"]):
            (root / "keep.txt").write_text("edited elsewhere")
            raise RuntimeError

    assert (root / "keep.txt").read_text() == "edited elsewhere"


def test_the_backup_is_removed_afterwards(root: Path) -> None:
    with AtomicApply(root, ["out/"]) as tx:
        backup = tx._backup
        assert backup is not None and backup.exists()

    assert not backup.exists()


def test_a_staged_delete_lands_with_the_writes(root: Path) -> None:
    with AtomicApply(root, ["meta"]) as tx:
        tx.stage("meta/lock", "new")
        tx.stage_delete("meta/gone")
        tx.commit()

    assert not (root / "meta" / "gone").exists()
    assert (root / "meta" / "lock").read_text() == "new"


def test_a_staged_delete_is_undone_by_a_later_failure(root: Path) -> None:
    (root / "meta" / "gone").write_text("keep me")
    before = tree(root)

    with pytest.raises(RuntimeError):
        with AtomicApply(root, ["meta"]) as tx:
            tx.stage_delete("meta/gone")
            tx.commit()
            raise RuntimeError

    assert tree(root) == before
