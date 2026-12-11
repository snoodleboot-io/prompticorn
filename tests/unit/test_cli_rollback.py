"""`prompticorn rollback` (PRO-123).

Rollback is `regenerate` run from the previous lock, so most of what matters is
that it behaves like `regenerate` where they overlap - refusing when the sources
moved - and like `upgrade` where atomicity is concerned.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from prompticorn.lockfile import ExitCode, LockService
from prompticorn.prompt_builder import PromptBuilder
from tests.unit.upgrade_support import (
    lock_path,
    make_project,
    run,
    snapshot,
    write_manifest,
)


@pytest.fixture
def pair(tmp_path: Path, monkeypatch) -> tuple[Path, Path]:
    return make_project(tmp_path, monkeypatch)


@pytest.fixture
def project(pair: tuple[Path, Path]) -> Path:
    return pair[0]


def prev_path(project: Path) -> Path:
    return LockService.previous_path(project)


class TestPreviousLock:
    def test_an_upgrade_keeps_the_replaced_lock(self, project: Path) -> None:
        old = lock_path(project).read_bytes()

        run("upgrade", "--yes")

        assert prev_path(project).read_bytes() == old

    def test_an_unchanged_lock_does_not_displace_the_previous_one(self, project: Path) -> None:
        old = lock_path(project).read_bytes()
        run("upgrade", "--yes")
        run("lock")  # nothing changed: the lock is not replaced

        assert prev_path(project).read_bytes() == old

    def test_lock_keeps_the_replaced_lock_too(self, project: Path, pair) -> None:
        old = lock_path(project).read_bytes()
        write_manifest(project, pair[1], ">=1.0.0,<2.0.0")

        run("lock")

        assert prev_path(project).read_bytes() == old

    def test_only_one_generation_is_kept(self, project: Path) -> None:
        run("upgrade", "--yes", "--to", "1.1.0")
        middle = lock_path(project).read_bytes()
        run("upgrade", "--yes")

        assert prev_path(project).read_bytes() == middle

    def test_verify_tolerates_it(self, project: Path) -> None:
        run("upgrade", "--yes")
        assert prev_path(project).is_file()

        assert run("verify").exit_code == ExitCode.CLEAN

    def test_it_is_gitignored_in_this_repository(self) -> None:
        ignore = (Path(__file__).resolve().parents[2] / ".gitignore").read_text()

        assert ".prompticorn/prompticorn.lock.prev" in ignore


class TestRollback:
    def test_after_an_upgrade_restores_byte_identical_output(self, project: Path) -> None:
        before = snapshot(project)
        run("upgrade", "--yes")
        assert snapshot(project) != before

        result = run("rollback")

        assert result.exit_code == ExitCode.CLEAN, result.output
        assert snapshot(project) == before

    def test_the_result_verifies_and_builds_frozen(self, project: Path) -> None:
        run("upgrade", "--yes")
        run("rollback")

        assert run("verify").exit_code == ExitCode.CLEAN
        assert run("build", "--frozen").exit_code == ExitCode.CLEAN

    def test_no_previous_lock_is_a_clear_message(self, project: Path) -> None:
        before = snapshot(project)

        result = run("rollback")

        assert result.exit_code == ExitCode.DRIFT
        assert "Nothing to roll back" in result.output
        assert isinstance(result.exception, SystemExit)
        assert snapshot(project) == before

    def test_rolling_back_twice_does_not_oscillate(self, project: Path) -> None:
        run("upgrade", "--yes")
        run("rollback")
        settled = snapshot(project)

        second = run("rollback")

        assert second.exit_code == ExitCode.DRIFT
        assert "Nothing to roll back" in second.output
        assert snapshot(project) == settled

    def test_an_upgrade_after_a_rollback_can_be_rolled_back_again(self, project: Path) -> None:
        before = snapshot(project)
        run("upgrade", "--yes")
        run("rollback")
        run("upgrade", "--yes")

        assert run("rollback").exit_code == ExitCode.CLEAN
        assert snapshot(project) == before

    def test_an_unusable_previous_lock_is_reported(self, project: Path) -> None:
        run("upgrade", "--yes")
        prev_path(project).write_text("not: [valid", encoding="utf-8")
        before = snapshot(project)

        result = run("rollback")

        assert result.exit_code == ExitCode.UNUSABLE_LOCK
        assert snapshot(project) == before

    def test_works_offline(self, project: Path, monkeypatch) -> None:
        import socket

        run("upgrade", "--yes")

        def refuse(*args, **kwargs):
            raise AssertionError("rollback touched the network")

        monkeypatch.setattr(socket.socket, "connect", refuse)

        assert run("rollback").exit_code == ExitCode.CLEAN


class TestRefusal:
    def test_refuses_when_the_sources_no_longer_match_the_previous_lock(
        self, project: Path, pair
    ) -> None:
        run("upgrade", "--yes")
        write_manifest(project, pair[1], ">=2.0.0")  # the old 1.0.0 is no longer admitted
        before = snapshot(project)

        result = run("rollback")

        assert result.exit_code == ExitCode.DRIFT
        assert "no longer match the previous lock" in result.output
        assert "manifest" in result.output.lower()
        assert snapshot(project) == before

    def test_agrees_with_regenerate_about_when_to_refuse(self, project: Path, pair) -> None:
        run("upgrade", "--yes")
        write_manifest(project, pair[1], ">=2.0.0")

        assert run("regenerate").exit_code == ExitCode.DRIFT
        assert run("rollback").exit_code == ExitCode.DRIFT


class TestAtomicity:
    def test_a_failure_replacing_the_lock_changes_nothing(self, project: Path, monkeypatch) -> None:
        run("upgrade", "--yes")
        before = snapshot(project)
        real_replace = os.replace

        def fail_on_lock(source, destination):
            if str(destination).endswith("prompticorn.lock"):
                raise OSError("cannot rename")
            real_replace(source, destination)

        monkeypatch.setattr(os, "replace", fail_on_lock)

        result = run("rollback")

        assert result.exit_code != ExitCode.CLEAN
        assert snapshot(project) == before
        assert prev_path(project).is_file(), "a failed rollback must not consume the previous lock"

    def test_a_builder_dying_mid_rebuild_changes_nothing(self, project: Path, monkeypatch) -> None:
        run("upgrade", "--yes")
        before = snapshot(project)
        real = PromptBuilder.build

        def half_then_die(self, *args, **kwargs):
            real(self, *args, **kwargs)
            (project / "CLAUDE.md").write_text("half-written", encoding="utf-8")
            raise RuntimeError("boom")

        monkeypatch.setattr(PromptBuilder, "build", half_then_die)

        run("rollback")

        assert snapshot(project) == before
