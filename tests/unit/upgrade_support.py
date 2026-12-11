"""Shared fixtures-as-functions for the upgrade, rollback and upgrade-all tests."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import yaml
from click.testing import CliRunner

from prompticorn.artifact.artifact_digest import artifact_digest
from prompticorn.cli import cli
from prompticorn.content.digest import digest_text
from prompticorn.lockfile import LockReader, LockService, LockWriter

UNIT = "skill/testing-strategies/minimal"
COORDINATE = "local/house-standards"


def run(*args: str, input: str | None = None):
    return CliRunner().invoke(cli, list(args), input=input)


def publish(registry: Path, version: str, body: str = "# One\n") -> None:
    """Write one version of the local artifact with a correct digest."""
    directory = registry / "local" / "house-standards" / version
    skill = directory / "skills" / "testing-strategies" / "minimal"
    skill.mkdir(parents=True, exist_ok=True)
    (skill / "SKILL.md").write_text(body, encoding="utf-8")
    (directory / "artifact.yaml").write_text(
        yaml.safe_dump({"digest": artifact_digest([(UNIT, digest_text(body))])}),
        encoding="utf-8",
    )


def write_manifest(project: Path, registry: Path, version_range: str = ">=1.0.0") -> None:
    config = project / ".prompticorn"
    config.mkdir(parents=True, exist_ok=True)
    manifest = {
        "version": "2.0",
        "repository": {"type": "single-language"},
        "spec": {"language": "python"},
        "variant": "minimal",
        "active_personas": ["software_engineer"],
        "ai_tool": "claude",
        "sources": [{"name": "shared", "type": "local-dir", "path": str(registry)}],
        "artifacts": [{"name": COORDINATE, "version": version_range, "source": "shared"}],
    }
    (config / ".prompticorn.yaml").write_text(yaml.safe_dump(manifest), encoding="utf-8")


def snapshot(project: Path) -> dict[str, bytes]:
    """Every file under the project, keyed by relative path, plus directories."""
    state: dict[str, bytes] = {}
    for path in sorted(project.rglob("*")):
        key = path.relative_to(project).as_posix()
        state[key] = path.read_bytes() if path.is_file() else b"<dir>"
    return state


def lock_path(project: Path) -> Path:
    return LockService.lock_path(project)


def corrupt_a_unit_digest(project: Path) -> None:
    """Make the lock claim a unit had different content under the same versions."""
    lock = LockReader.read(lock_path(project))
    units = (replace(lock.units[0], digest="f" * 64), *lock.units[1:])
    LockWriter.write(replace(lock, units=units), lock_path(project))


def make_project(tmp_path: Path, monkeypatch) -> tuple[Path, Path]:
    """A project built and locked at 1.0.0, with 1.1.0 and 2.0.0 since published.

    Returns:
        ``(project, registry)``, with the working directory set to the project.
    """
    from prompticorn.store import store_paths

    monkeypatch.setenv(store_paths.HOME_VARIABLE, str(tmp_path / "store"))
    registry = tmp_path / "registry"
    registry.mkdir()
    publish(registry, "1.0.0")
    project = tmp_path / "project"
    project.mkdir()
    write_manifest(project, registry, ">=1.0.0")
    monkeypatch.chdir(project)
    run("build")
    run("lock")
    publish(registry, "1.1.0", "# Two\n")
    publish(registry, "2.0.0", "# Three\n")
    return project, registry
