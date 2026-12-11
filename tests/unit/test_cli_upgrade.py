"""`prompticorn upgrade` (PRO-122).

Acceptance tests first, driven through the CLI against a local-directory source,
so no network is involved anywhere. `TestAtomicity` is the crash-injection
suite: it fails the upgrade at each step and asserts the whole tree - lock
included - is byte-identical to where it started.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from prompticorn.lockfile import ExitCode, LockReader
from prompticorn.lockfile.lock_service import LockService
from prompticorn.prompt_builder import PromptBuilder
from prompticorn.store import store_paths
from prompticorn.verify.output_verifier import OutputVerifier
from prompticorn.verify.verification_finding import VerificationFinding
from prompticorn.verify.verification_kind import VerificationKind
from prompticorn.verify.verification_report import VerificationReport
from tests.unit.upgrade_support import (
    COORDINATE,
    corrupt_a_unit_digest,
    lock_path,
    publish,
    run,
    snapshot,
    write_manifest,
)


@pytest.fixture
def registry(tmp_path: Path) -> Path:
    root = tmp_path / "registry"
    root.mkdir()
    publish(root, "1.0.0")
    return root


@pytest.fixture
def project(tmp_path: Path, registry: Path, monkeypatch) -> Path:
    """Built and locked at 1.0.0, with 1.1.0 and 2.0.0 since published."""
    monkeypatch.setenv(store_paths.HOME_VARIABLE, str(tmp_path / "store"))
    root = tmp_path / "project"
    root.mkdir()
    write_manifest(root, registry, ">=1.0.0")
    monkeypatch.chdir(root)
    run("build")
    run("lock")
    publish(registry, "1.1.0", "# Two\n")
    publish(registry, "2.0.0", "# Three\n")
    return root


def locked_version(project: Path) -> str:
    lock = LockReader.read(lock_path(project))
    return next(a for a in lock.artifacts if a.identity.coordinate == COORDINATE).identity.render()


class TestDryRun:
    def test_shows_the_version_transition_and_writes_nothing(self, project: Path) -> None:
        before = snapshot(project)

        result = run("upgrade", "--dry-run")

        assert result.exit_code == ExitCode.CLEAN, result.output
        assert COORDINATE in result.output
        assert "1.0.0" in result.output and "2.0.0" in result.output
        assert snapshot(project) == before

    def test_exits_zero_where_a_frozen_build_exits_one(self, project: Path) -> None:
        manifest = project / ".prompticorn" / ".prompticorn.yaml"
        manifest.write_text(manifest.read_text() + "# touched\n", encoding="utf-8")

        assert run("build", "--frozen").exit_code == ExitCode.DRIFT
        assert run("upgrade", "--dry-run").exit_code == ExitCode.CLEAN

    def test_flags_a_unit_changed_under_an_unchanged_version(self, project: Path) -> None:
        corrupt_a_unit_digest(project)

        # --to the locked version: the artifact does not move, only the unit
        # digest differs, which is exactly the "changed under a version" case.
        result = run("upgrade", "--dry-run", "--to", "1.0.0")

        assert result.exit_code == ExitCode.CLEAN
        assert "!!" in result.output
        assert "version" in result.output.lower()


class TestApply:
    def test_confirmation_is_asked_without_yes(self, project: Path) -> None:
        before = snapshot(project)

        result = run("upgrade")  # no input: the prompt reads EOF and aborts

        assert result.exit_code != ExitCode.CLEAN
        assert "Apply this upgrade?" in result.output
        assert snapshot(project) == before

    def test_answering_yes_applies(self, project: Path) -> None:
        result = run("upgrade", input="y\n")

        assert result.exit_code == ExitCode.CLEAN, result.output
        assert locked_version(project).endswith("2.0.0")

    def test_yes_applies_without_asking(self, project: Path) -> None:
        result = run("upgrade", "--yes")

        assert result.exit_code == ExitCode.CLEAN, result.output
        assert "Apply this upgrade?" not in result.output
        assert locked_version(project).endswith("2.0.0")

    def test_the_tree_and_lock_agree_afterwards(self, project: Path) -> None:
        run("upgrade", "--yes")

        assert run("verify").exit_code == ExitCode.CLEAN
        assert run("build", "--frozen").exit_code == ExitCode.CLEAN

    def test_up_to_date_writes_nothing(self, project: Path) -> None:
        run("upgrade", "--yes")
        before = snapshot(project)

        result = run("upgrade", "--yes")

        assert result.exit_code == ExitCode.CLEAN
        assert "up to date" in result.output
        assert snapshot(project) == before

    def test_suspicious_drift_is_shown_but_never_applied(self, project: Path) -> None:
        corrupt_a_unit_digest(project)
        before = snapshot(project)

        result = run("upgrade", "--yes", "--to", "1.0.0")

        assert result.exit_code == ExitCode.DRIFT
        assert "prompticorn lock" in result.output
        assert snapshot(project) == before

    def test_no_lock_is_reported_not_a_traceback(self, project: Path) -> None:
        lock_path(project).unlink()

        result = run("upgrade", "--yes")

        assert result.exit_code == ExitCode.UNUSABLE_LOCK
        assert result.exception is None or isinstance(result.exception, SystemExit)


class TestTo:
    def test_resolves_the_requested_version_not_the_newest(self, project: Path) -> None:
        result = run("upgrade", "--yes", "--to", "1.1.0")

        assert result.exit_code == ExitCode.CLEAN, result.output
        assert locked_version(project).endswith("1.1.0")

    def test_a_named_artifact_can_be_targeted(self, project: Path) -> None:
        result = run("upgrade", "--yes", "--to", f"{COORDINATE}@1.1.0")

        assert result.exit_code == ExitCode.CLEAN, result.output
        assert locked_version(project).endswith("1.1.0")

    def test_a_version_outside_the_declared_range_is_refused(
        self, project: Path, registry: Path
    ) -> None:
        write_manifest(project, registry, ">=1.0.0,<2.0.0")
        run("lock")
        before = snapshot(project)

        result = run("upgrade", "--yes", "--to", "2.0.0")

        assert result.exit_code == ExitCode.DRIFT
        assert "outside the range" in result.output
        assert snapshot(project) == before

    def test_a_version_the_source_does_not_carry_is_a_source_error(self, project: Path) -> None:
        before = snapshot(project)

        result = run("upgrade", "--yes", "--to", "1.5.0")

        assert result.exit_code == ExitCode.SOURCE_ERROR, result.output
        assert snapshot(project) == before

    def test_a_malformed_version_is_refused(self, project: Path) -> None:
        result = run("upgrade", "--dry-run", "--to", "banana")

        assert result.exit_code == ExitCode.DRIFT
        assert "not a version" in result.output


class TestOffline:
    def test_a_local_source_needs_no_network(self, project: Path, monkeypatch) -> None:
        import socket

        def refuse(*args, **kwargs):
            raise AssertionError("upgrade touched the network")

        monkeypatch.setattr(socket.socket, "connect", refuse)

        assert run("upgrade", "--dry-run").exit_code == ExitCode.CLEAN
        assert run("upgrade", "--yes").exit_code == ExitCode.CLEAN


class TestAtomicity:
    """Fail the upgrade at each step; the tree must come back byte for byte."""

    def test_builder_dies_after_writing_some_output(self, project: Path, monkeypatch) -> None:
        before = snapshot(project)
        real = PromptBuilder.build

        def half_then_die(self, *args, **kwargs):
            real(self, *args, **kwargs)
            (project / "CLAUDE.md").write_text("half-written", encoding="utf-8")
            (project / ".claude" / "rogue.md").write_text("new", encoding="utf-8")
            raise RuntimeError("boom")

        monkeypatch.setattr(PromptBuilder, "build", half_then_die)

        result = run("upgrade", "--yes")

        assert result.exit_code == ExitCode.DRIFT
        assert "rolled back" in result.output
        assert snapshot(project) == before

    def test_failure_between_the_output_write_and_the_lock_write(
        self, project: Path, monkeypatch
    ) -> None:
        before = snapshot(project)

        def die(*args, **kwargs):
            raise OSError("disk full")

        monkeypatch.setattr(LockService, "prepare", die)

        result = run("upgrade", "--yes")

        assert result.exit_code == ExitCode.DRIFT
        assert snapshot(project) == before

    def test_failure_while_replacing_the_lock_itself(self, project: Path, monkeypatch) -> None:
        before = snapshot(project)
        real_replace = os.replace

        def fail_on_lock(source, destination):
            if str(destination).endswith("prompticorn.lock"):
                raise OSError("cannot rename")
            real_replace(source, destination)

        monkeypatch.setattr(os, "replace", fail_on_lock)

        result = run("upgrade", "--yes")

        assert result.exit_code == ExitCode.DRIFT
        assert snapshot(project) == before

    def test_an_interrupt_is_rolled_back_too(self, project: Path, monkeypatch) -> None:
        before = snapshot(project)
        real = PromptBuilder.build

        def interrupted(self, *args, **kwargs):
            real(self, *args, **kwargs)
            raise KeyboardInterrupt

        monkeypatch.setattr(PromptBuilder, "build", interrupted)

        run("upgrade", "--yes")

        assert snapshot(project) == before

    def test_a_tree_that_fails_verification_is_not_committed(
        self, project: Path, monkeypatch
    ) -> None:
        before = snapshot(project)
        finding = VerificationFinding(VerificationKind.MISSING, "CLAUDE.md")
        monkeypatch.setattr(
            OutputVerifier, "verify", lambda self, lock: VerificationReport(findings=(finding,))
        )

        result = run("upgrade", "--yes")

        assert result.exit_code == ExitCode.DRIFT
        assert "nothing was changed" in result.output
        assert snapshot(project) == before

    def test_a_clean_run_after_a_failed_one_still_works(self, project: Path, monkeypatch) -> None:
        def die(*args, **kwargs):
            raise OSError("disk full")

        with monkeypatch.context() as patch:
            patch.setattr(LockService, "prepare", die)
            run("upgrade", "--yes")

        assert run("upgrade", "--yes").exit_code == ExitCode.CLEAN
        assert locked_version(project).endswith("2.0.0")
