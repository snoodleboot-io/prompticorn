"""Acceptance: init -> validate -> publish -> consume from another repo (PRO-126)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from prompticorn.artifact.artifact_id import ArtifactId
from prompticorn.cli import cli
from prompticorn.content.unit_id import UnitId
from prompticorn.sources.git_source import GitSource
from prompticorn.sources.local_directory_source import LocalDirectorySource
from tests.unit.publish.conftest import put, rewrite_manifest


def run(*args: str):
    return CliRunner().invoke(cli, list(args))


def tags(repo: Path) -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(repo), "tag", "--list"], capture_output=True, text=True, check=True
    )
    return out.stdout.split()


class TestEndToEndGit:
    def test_init_validate_publish_consume(self, tmp_path, bare_repo, monkeypatch):
        # init
        author = tmp_path / "author"
        author.mkdir()
        monkeypatch.chdir(author)
        result = run("artifact", "init", "acme/house", "--version", "1.2.0")
        assert result.exit_code == 0, result.output
        artifact = author / "house"
        assert (artifact / "artifact.yaml").is_file()

        # validate
        result = run("artifact", "validate", str(artifact))
        assert result.exit_code == 0, result.output

        # publish
        result = run("publish", str(artifact), "--to", str(bare_repo))
        assert result.exit_code == 0, result.output
        assert "acme/house@1.2.0" in result.output
        assert tags(bare_repo) == ["acme/house@1.2.0"]

        # consume, from a different place with its own cache
        consumer = tmp_path / "consumer"
        consumer.mkdir()
        monkeypatch.chdir(consumer)
        source = GitSource(str(bare_repo), cache_root=tmp_path / "consumer-cache")
        resolved = source.resolve_version("acme/house", ">=1.0.0,<2.0.0")
        assert resolved == ArtifactId.parse("acme/house@1.2.0")
        fetched = source.fetch(resolved)  # verifies the digest
        assert fetched.digest == fetched.computed_digest()
        unit = UnitId.parse("agent/house")
        assert "Describe the agent here." in fetched.content.read(unit)

    def test_published_digest_matches_what_publish_reported(self, artifact_dir, bare_repo):
        result = run("publish", str(artifact_dir), "--to", f"git:{bare_repo}")
        digest = next(
            line.split(": ")[1] for line in result.output.splitlines() if line.startswith("digest")
        )
        source = GitSource(str(bare_repo), cache_root=bare_repo.parent / "cache")
        fetched = source.fetch(ArtifactId.parse("acme/house@1.0.0"))
        assert fetched.digest == digest

    def test_second_version_alongside_first(self, artifact_dir, bare_repo):
        assert run("publish", str(artifact_dir), "--to", str(bare_repo)).exit_code == 0
        rewrite_manifest(artifact_dir, version="1.1.0")
        assert run("publish", str(artifact_dir), "--to", str(bare_repo)).exit_code == 0
        assert tags(bare_repo) == ["acme/house@1.0.0", "acme/house@1.1.0"]
        source = GitSource(str(bare_repo), cache_root=bare_repo.parent / "cache")
        assert source.resolve_version("acme/house", ">=1.0.0").version.render() == "1.1.0"


class TestEndToEndLocalDirectory:
    def test_publish_and_consume(self, artifact_dir, tmp_path):
        registry = tmp_path / "registry"
        result = run("publish", str(artifact_dir), "--to", f"dir:{registry}")
        assert result.exit_code == 0, result.output
        source = LocalDirectorySource(registry)
        fetched = source.fetch(ArtifactId.parse("acme/house@1.0.0"))
        assert fetched.digest == fetched.computed_digest()

    def test_existing_directory_is_a_directory_source(self, artifact_dir, tmp_path):
        registry = tmp_path / "plain"
        registry.mkdir()
        assert run("publish", str(artifact_dir), "--to", str(registry)).exit_code == 0
        assert (registry / "acme" / "house" / "1.0.0" / "artifact.yaml").is_file()

    def test_only_unit_files_are_published(self, artifact_dir, tmp_path):
        put(artifact_dir / "skills" / "house" / "minimal" / "notes.txt", "scratch")
        registry = tmp_path / "registry"
        assert run("publish", str(artifact_dir), "--to", f"dir:{registry}").exit_code == 0
        published = registry / "acme" / "house" / "1.0.0"
        assert not (published / "skills" / "house" / "minimal" / "notes.txt").exists()
        assert (published / "skills" / "house" / "minimal" / "SKILL.md").is_file()


class TestImmutability:
    @pytest.mark.parametrize("kind", ["git", "dir"])
    def test_republishing_a_version_fails(self, artifact_dir, bare_repo, tmp_path, kind):
        target = str(bare_repo) if kind == "git" else f"dir:{tmp_path / 'registry'}"
        assert run("publish", str(artifact_dir), "--to", target).exit_code == 0
        again = run("publish", str(artifact_dir), "--to", target)
        assert again.exit_code != 0
        assert "already published" in again.output
        assert "--force" in again.output

    def test_failed_republish_leaves_original_bytes(self, artifact_dir, bare_repo):
        run("publish", str(artifact_dir), "--to", str(bare_repo))
        put(
            artifact_dir / "agents" / "house" / "prompt.md",
            "---\nname: house\ndescription: changed\n---\nnew\n",
        )
        assert run("publish", str(artifact_dir), "--to", str(bare_repo)).exit_code != 0
        source = GitSource(str(bare_repo), cache_root=bare_repo.parent / "cache")
        fetched = source.fetch(ArtifactId.parse("acme/house@1.0.0"))
        assert "Describe the agent here." in fetched.content.read(UnitId.parse("agent/house"))

    @pytest.mark.parametrize("kind", ["git", "dir"])
    def test_force_overwrites(self, artifact_dir, bare_repo, tmp_path, kind):
        target = str(bare_repo) if kind == "git" else f"dir:{tmp_path / 'registry'}"
        run("publish", str(artifact_dir), "--to", target)
        put(
            artifact_dir / "agents" / "house" / "prompt.md",
            "---\nname: house\ndescription: changed\n---\nnew body\n",
        )
        result = run("publish", str(artifact_dir), "--to", target, "--force")
        assert result.exit_code == 0, result.output
        if kind == "git":
            source = GitSource(str(bare_repo), cache_root=tmp_path / "cache2")
            fetched = source.fetch(ArtifactId.parse("acme/house@1.0.0"))
            assert "new body" in fetched.content.read(UnitId.parse("agent/house"))
        else:
            fetched = LocalDirectorySource(tmp_path / "registry").fetch(
                ArtifactId.parse("acme/house@1.0.0")
            )
            assert "new body" in fetched.content.read(UnitId.parse("agent/house"))


class TestPublishRefusedWhenInvalid:
    def test_invalid_artifact_is_not_published(self, artifact_dir, bare_repo):
        rewrite_manifest(artifact_dir, requires={"ir": ">=2.0.0"})
        result = run("publish", str(artifact_dir), "--to", str(bare_repo))
        assert result.exit_code != 0
        assert "incompatible-requires" in result.output
        assert tags(bare_repo) == []

    def test_force_does_not_bypass_validation(self, artifact_dir, tmp_path):
        rewrite_manifest(artifact_dir, version="nope")
        registry = tmp_path / "registry"
        result = run("publish", str(artifact_dir), "--to", f"dir:{registry}", "--force")
        assert result.exit_code != 0
        assert not registry.exists() or not any(registry.iterdir())


class TestTargets:
    def test_unknown_target_is_an_error(self, artifact_dir):
        result = run("publish", str(artifact_dir), "--to", "nowhere-at-all")
        assert result.exit_code != 0
        assert "not a declared source" in result.output

    def test_no_target_and_no_manifest_is_an_error(self, artifact_dir, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        result = run("publish", str(artifact_dir))
        assert result.exit_code != 0
        assert "--to" in result.output
