"""Entry-point providers, trust levels, and prompticorn.api (PRO-126)."""

from __future__ import annotations

import sys
from importlib import metadata
from pathlib import Path

import pytest
from click.testing import CliRunner

from prompticorn import api
from prompticorn.cli import cli
from prompticorn.publish.artifact_provider import ArtifactProvider
from prompticorn.publish.artifact_validator import ArtifactValidator
from prompticorn.publish.errors import ProviderError, UnsafePublishInputError
from prompticorn.publish.provider_discovery import ProviderDiscovery
from prompticorn.publish.trust_level import TrustLevel
from tests.unit.publish.conftest import put


class FakeProvider(ArtifactProvider):
    def generate(self, output: Path) -> None:
        put(
            output / "artifact.yaml",
            "name: acme/from-wiki\nversion: '0.1.0'\nir_version: '1.0'\n",
        )
        api.add_agent(
            "wiki", description="From the wiki", prompt="Answer from the wiki.", root=output
        )


class NotAProvider:
    pass


def entry(name: str, value: str) -> metadata.EntryPoint:
    return metadata.EntryPoint(name=name, value=value, group=ProviderDiscovery.group)


def discovery(*entries: metadata.EntryPoint) -> ProviderDiscovery:
    return ProviderDiscovery(lambda group: metadata.EntryPoints(entries))


class TestDiscovery:
    def test_discovers_registered_providers_sorted(self):
        found = discovery(
            entry("zeta", "tests.unit.publish.test_providers_and_api:FakeProvider"),
            entry("alpha", "tests.unit.publish.test_providers_and_api:FakeProvider"),
        ).discover()
        assert [p.name for p in found] == ["alpha", "zeta"]
        assert all(p.trust is TrustLevel.CODE for p in found)

    def test_discovery_does_not_import_the_provider(self):
        marker = "prompticorn_test_never_imported_module"
        found = discovery(entry("ghost", f"{marker}:Provider")).discover()
        assert [p.name for p in found] == ["ghost"]
        assert marker not in sys.modules

    def test_group_name(self):
        assert ProviderDiscovery.group == "prompticorn.artifact_providers"

    def test_generate_runs_provider(self, tmp_path):
        out = tmp_path / "out"
        discovery(entry("wiki", "tests.unit.publish.test_providers_and_api:FakeProvider")).generate(
            "wiki", out
        )
        assert ArtifactValidator().validate(out).ok

    def test_unknown_provider(self, tmp_path):
        with pytest.raises(ProviderError, match="no provider named"):
            discovery().generate("nope", tmp_path)

    def test_wrong_type_is_refused(self, tmp_path):
        with pytest.raises(ProviderError, match="not an ArtifactProvider"):
            discovery(
                entry("bad", "tests.unit.publish.test_providers_and_api:NotAProvider")
            ).generate("bad", tmp_path / "o")

    def test_failing_import_is_reported(self, tmp_path):
        with pytest.raises(ProviderError, match="failed to load"):
            discovery(entry("bad", "no_such_module_xyz:Thing")).generate("bad", tmp_path / "o")

    def test_provider_name_is_validated(self, tmp_path):
        with pytest.raises(ProviderError, match="not a valid provider name"):
            discovery().generate("--evil", tmp_path)


class TestArtifactList:
    def test_trust_levels_are_shown(self, tmp_path, monkeypatch, artifact_dir):
        registry = tmp_path / "registry"
        CliRunner().invoke(cli, ["publish", str(artifact_dir), "--to", f"dir:{registry}"])
        monkeypatch.setattr(
            "prompticorn.commands.artifact.ProviderDiscovery",
            lambda: discovery(entry("wiki", "acme_prompts.provider:WikiProvider")),
        )
        result = CliRunner().invoke(cli, ["artifact", "list", "--from", f"dir:{registry}"])
        assert result.exit_code == 0, result.output
        assert "acme/house@1.0.0" in result.output
        assert "declarative" in result.output and "verified by digest" in result.output
        assert "wiki" in result.output and "acme_prompts.provider:WikiProvider" in result.output
        assert "code" in result.output and "executes Python on import" in result.output

    def test_no_providers_installed(self, monkeypatch, tmp_path):
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr("prompticorn.commands.artifact.ProviderDiscovery", lambda: discovery())
        result = CliRunner().invoke(cli, ["artifact", "list"])
        assert result.exit_code == 0
        assert "(none installed)" in result.output

    def test_generate_command_warns_about_trust(self, tmp_path, monkeypatch):
        monkeypatch.setattr(
            "prompticorn.commands.artifact.ProviderDiscovery",
            lambda: discovery(
                entry("wiki", "tests.unit.publish.test_providers_and_api:FakeProvider")
            ),
        )
        out = tmp_path / "gen"
        result = CliRunner().invoke(cli, ["artifact", "generate", "wiki", "--out", str(out)])
        assert result.exit_code == 0, result.output
        assert "executes Python" in result.output
        assert (out / "agents" / "wiki" / "prompt.md").is_file()


class TestApi:
    def test_add_agent_skill_workflow_produce_a_valid_artifact(self, tmp_path):
        put(tmp_path / "artifact.yaml", "name: acme/built\nversion: '1.0.0'\n")
        api.add_agent("reviewer", description="Reviews", prompt="Review diffs.", root=tmp_path)
        api.add_skill("lint", description="Lint rules", instructions="Run ruff.", root=tmp_path)
        api.add_workflow("release", description="Cut", steps=["Tag", "Push"], root=tmp_path)
        report = ArtifactValidator().validate(tmp_path)
        assert report.ok, report.render()
        assert (tmp_path / "agents" / "reviewer" / "prompt.md").is_file()
        assert (tmp_path / "skills" / "lint" / "minimal" / "SKILL.md").is_file()
        assert (tmp_path / "workflows" / "release" / "minimal" / "workflow.md").is_file()

    def test_defaults_to_current_directory(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        path = api.add_skill("here", description="d", instructions="i")
        assert path.resolve().is_relative_to(tmp_path.resolve())

    def test_rerunning_a_script_overwrites(self, tmp_path):
        api.add_skill("s", description="d", instructions="first", root=tmp_path)
        api.add_skill("s", description="d", instructions="second", root=tmp_path)
        text = (tmp_path / "skills" / "s" / "minimal" / "SKILL.md").read_text(encoding="utf-8")
        assert "second" in text and "first" not in text

    @pytest.mark.parametrize("name", ["../escape", "a/b", "Upper", "", "..", "a\\b"])
    def test_names_cannot_escape_the_tree(self, tmp_path, name):
        with pytest.raises(UnsafePublishInputError):
            api.add_skill(name, description="d", instructions="i", root=tmp_path / "tree")
        assert not (tmp_path / "escape").exists()

    def test_workflow_needs_steps(self, tmp_path):
        with pytest.raises(UnsafePublishInputError):
            api.add_workflow("w", description="d", steps=[], root=tmp_path)

    def test_module_is_importable_on_its_own(self):
        import subprocess

        done = subprocess.run(
            [sys.executable, "-W", "error", "-c", "import prompticorn.api"],
            capture_output=True,
            text=True,
        )
        assert done.returncode == 0, done.stderr
