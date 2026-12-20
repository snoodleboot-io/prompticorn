"""`prompticorn build` is all-or-nothing (PRO-207).

The same crash-injection shape as `TestAtomicity` in ``test_cli_upgrade.py``:
fail the build at each step and assert the whole tree - generated output, the
resolution trace and the lock - comes back byte for byte. Then kill the process
outright and assert the next run puts things right.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from prompticorn.lockfile import ExitCode, LockService
from prompticorn.prompt_builder import PromptBuilder
from tests.unit.test_cli_lock_build import MANIFEST, run
from tests.unit.upgrade_support import snapshot

TRACE = ".prompticorn/resolution.json"


@pytest.fixture
def project(tmp_path: Path, monkeypatch) -> Path:
    """Built and locked, then edited so the next plain build must re-lock."""
    config_dir = tmp_path / ".prompticorn"
    config_dir.mkdir()
    (config_dir / ".prompticorn.yaml").write_text(MANIFEST, encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    run("build")
    run("lock")
    manifest = config_dir / ".prompticorn.yaml"
    manifest.write_text(manifest.read_text(encoding="utf-8") + "\n# edited\n", encoding="utf-8")
    return tmp_path


class TestAtomicity:
    def test_builder_dies_after_writing_some_output(self, project: Path, monkeypatch) -> None:
        before = snapshot(project)
        real = PromptBuilder.build

        def half_then_die(self, *args, **kwargs):
            real(self, *args, **kwargs)
            (project / "CLAUDE.md").write_text("half-written", encoding="utf-8")
            (project / ".claude" / "rogue.md").write_text("new", encoding="utf-8")
            (project / TRACE).write_text("{}", encoding="utf-8")
            raise RuntimeError("boom")

        monkeypatch.setattr(PromptBuilder, "build", half_then_die)

        result = run("build")

        assert result.exit_code != ExitCode.CLEAN
        assert "Nothing was changed" in result.output
        assert snapshot(project) == before

    def test_failure_between_the_output_write_and_the_lock_write(
        self, project: Path, monkeypatch
    ) -> None:
        before = snapshot(project)

        def die(*args, **kwargs):
            raise OSError("disk full")

        monkeypatch.setattr(LockService, "prepare", die)

        result = run("build")

        assert result.exit_code != ExitCode.CLEAN
        assert snapshot(project) == before

    def test_failure_while_replacing_the_lock_itself(self, project: Path, monkeypatch) -> None:
        before = snapshot(project)
        real_replace = os.replace

        def fail_on_lock(source, destination):
            if str(destination).endswith("prompticorn.lock"):
                raise OSError("cannot rename")
            real_replace(source, destination)

        monkeypatch.setattr(os, "replace", fail_on_lock)

        result = run("build")

        assert result.exit_code != ExitCode.CLEAN
        assert snapshot(project) == before

    def test_an_interrupt_is_rolled_back_too(self, project: Path, monkeypatch) -> None:
        before = snapshot(project)
        real = PromptBuilder.build

        def interrupted(self, *args, **kwargs):
            real(self, *args, **kwargs)
            raise KeyboardInterrupt

        monkeypatch.setattr(PromptBuilder, "build", interrupted)

        run("build")

        assert snapshot(project) == before

    def test_a_successful_build_leaves_no_transaction_behind(self, project: Path) -> None:
        result = run("build")

        assert result.exit_code == ExitCode.CLEAN, result.output
        assert not (project / ".prompticorn-txn").exists()
        assert not list(project.rglob("*.prompticorn-staging"))


class TestFrozenIsUnchanged:
    def test_frozen_still_writes_output_but_never_the_lock(self, project: Path) -> None:
        lock = LockService.lock_path(project)
        lock_before = lock.read_bytes()
        (project / "CLAUDE.md").write_text("hand edited", encoding="utf-8")

        result = run("build", "--frozen")

        assert result.exit_code == ExitCode.DRIFT
        assert lock.read_bytes() == lock_before
        assert (project / "CLAUDE.md").read_text(encoding="utf-8") != "hand edited"
        assert not (project / ".prompticorn-txn").exists()


_KILL_SCRIPT = """
import os, sys
from click.testing import CliRunner
from prompticorn.cli import cli

real_replace = os.replace

def replace(source, destination):
    if str(destination).endswith("prompticorn.lock"):
        os._exit(137)  # SIGKILL from the outside: nothing gets to clean up
    real_replace(source, destination)

os.replace = replace
CliRunner().invoke(cli, ["build"])
"""


class TestKilledMidCommit:
    def test_the_next_build_rolls_the_interrupted_one_back_and_redoes_it(
        self, project: Path
    ) -> None:
        before = snapshot(project)

        killed = subprocess.run(
            [sys.executable, "-c", _KILL_SCRIPT], cwd=project, check=False
        ).returncode

        assert killed == 137
        assert (project / ".prompticorn-txn" / "journal.json").is_file()

        result = run("build")

        assert result.exit_code == ExitCode.CLEAN, result.output
        assert "interrupted" in result.output
        assert not (project / ".prompticorn-txn").exists()
        assert LockService.lock_path(project).read_bytes() != dict_lock(before)
        assert run("build", "--frozen").exit_code == ExitCode.CLEAN


def dict_lock(state: dict[str, bytes]) -> bytes:
    return state[".prompticorn/prompticorn.lock"]
