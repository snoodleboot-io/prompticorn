"""`AtomicApply` on its own: generic staged-files-plus-restore (PRO-122)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from prompticorn.lockfile.atomic_apply import AtomicApply


def tree(root: Path, *, ignoring_transaction: bool = False) -> dict[str, bytes]:
    found = {
        p.relative_to(root).as_posix(): p.read_bytes() if p.is_file() else b"<dir>"
        for p in sorted(root.rglob("*"))
    }
    if ignoring_transaction:
        found = {k: v for k, v in found.items() if not k.startswith(".prompticorn-txn")}
    return found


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


# ── crash recovery (PRO-207) ──────────────────────────────────────────────────

_CRASH_SCRIPT = """
import os, sys
from pathlib import Path
from prompticorn.lockfile.atomic_apply import AtomicApply

root = Path(sys.argv[1])
stage = sys.argv[2]
real_replace = os.replace
count = 0

def replace(source, destination):
    global count
    count += 1
    if stage == "mid-rename" and count == 2:
        os._exit(137)  # what SIGKILL looks like from the outside: no cleanup runs
    real_replace(source, destination)

os.replace = replace
with AtomicApply(root, ["out/", "meta"]) as tx:
    (root / "out" / "a.md").write_text("half-built")
    (root / "out" / "new.md").write_text("created")
    if stage == "mid-build":
        os._exit(137)
    tx.stage_all({"meta/lock": "new lock", "meta/extra": b"beside the lock"})
    tx.commit()
"""


def _crash(root: Path, stage: str) -> int:
    import subprocess
    import sys

    return subprocess.run(
        [sys.executable, "-c", _CRASH_SCRIPT, str(root), stage], check=False
    ).returncode


@pytest.mark.parametrize("stage", ["mid-build", "mid-rename"])
def test_a_killed_run_is_rolled_back_by_the_next_one(root: Path, stage: str) -> None:
    before = tree(root)

    assert _crash(root, stage) == 137
    assert tree(root) != before  # the crash really did leave damage behind
    assert (root / ".prompticorn-txn").is_dir()

    with AtomicApply(root, ["out/", "meta"]) as tx:
        assert tx.recovered
        assert tree(root, ignoring_transaction=True) == before

    assert tree(root) == before


def test_recovery_runs_for_any_tracked_set_under_the_same_root(root: Path) -> None:
    before = tree(root)
    _crash(root, "mid-rename")

    with AtomicApply(root, ["meta"]) as tx:
        assert tx.recovered

    assert tree(root) == before


def test_a_clean_run_leaves_nothing_behind_and_recovers_nothing(root: Path) -> None:
    with AtomicApply(root, ["out/"]) as tx:
        assert not tx.recovered
    assert not (root / ".prompticorn-txn").exists()


def test_a_failed_run_leaves_nothing_behind(root: Path) -> None:
    with pytest.raises(RuntimeError):
        with AtomicApply(root, ["out/"]):
            raise RuntimeError
    assert not (root / ".prompticorn-txn").exists()


def test_a_run_that_died_while_snapshotting_is_just_cleaned_up(root: Path) -> None:
    before = tree(root)
    leftover = root / ".prompticorn-txn" / "backup" / "out"
    leftover.mkdir(parents=True)
    (leftover / "a.md").write_text("partial copy")

    with AtomicApply(root, ["out/"]) as tx:
        assert not tx.recovered  # nothing had been changed, so nothing was undone

    assert tree(root) == before


def test_a_live_owner_is_never_rolled_back_underneath(root: Path) -> None:
    from prompticorn.lockfile.errors import LockError

    outer = AtomicApply(root, ["out/"])
    with outer:
        (root / "out" / "a.md").write_text("in flight")
        # Same pid counts as ours, so fake a different, live owner.
        journal = root / ".prompticorn-txn" / "journal.json"
        import json

        data = json.loads(journal.read_text())
        data["pid"] = os.getppid()
        journal.write_text(json.dumps(data))

        with pytest.raises(LockError, match="another prompticorn process"):
            with AtomicApply(root, ["out/"]):
                pass

        assert (root / "out" / "a.md").read_text() == "in flight"


def test_a_failed_recovery_keeps_the_snapshot_for_the_next_attempt(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from prompticorn.lockfile.errors import RollbackFailedError

    before = tree(root)
    _crash(root, "mid-rename")

    real_copy = AtomicApply._copy

    def fail(source: Path, destination: Path) -> None:
        raise OSError("disk gone")

    monkeypatch.setattr(AtomicApply, "_copy", staticmethod(fail))
    with pytest.raises(RollbackFailedError):
        AtomicApply(root, ["out/"]).__enter__()
    monkeypatch.setattr(AtomicApply, "_copy", staticmethod(real_copy))

    assert (root / ".prompticorn-txn" / "journal.json").is_file()
    with AtomicApply(root, ["out/"]) as tx:
        assert tx.recovered
    assert tree(root) == before
