"""Fixtures for publish tests."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
import yaml

from prompticorn.publish.artifact_scaffolder import ArtifactScaffolder
from prompticorn.text_writer import write_text


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    """Keep the git cache and config out of the real home directory."""
    monkeypatch.setenv("PROMPTICORN_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def artifact_dir(tmp_path: Path) -> Path:
    """A freshly scaffolded, valid artifact `acme/house` at 1.0.0."""
    return ArtifactScaffolder().scaffold("acme/house", tmp_path / "house", "1.0.0")


@pytest.fixture
def bare_repo(tmp_path: Path) -> Path:
    path = tmp_path / "registry.git"
    subprocess.run(["git", "init", "--bare", "--quiet", str(path)], check=True)
    return path


def rewrite_manifest(directory: Path, **changes) -> None:
    """Edit artifact.yaml in an authoring tree."""
    path = directory / "artifact.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data.update(changes)
    write_text(path, yaml.safe_dump(data, sort_keys=False))


def put(path: Path, text: str) -> None:
    """Write a file, creating parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    write_text(path, text)
