"""Dropped skills/workflows/rules obey the degradation policy; rebuilt agents keep ir_version
(PRO-203, PRO-204)."""

import warnings
from pathlib import Path
from unittest.mock import patch

import pytest

from prompticorn.agent_registry.discovery import RegistryDiscovery
from prompticorn.builders import capabilities
from prompticorn.builders.capability_usage import content_features
from prompticorn.builders.degradation_policy import DegradationPolicy
from prompticorn.builders.errors import UnsupportedFeatureError, UnsupportedFeatureWarning
from prompticorn.builders.feature import Feature
from prompticorn.ir.models import Agent
from prompticorn.prompt_builder import PromptBuilder

_CONFIG = {"active_personas": None}


def _snapshot(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def _build(tool: str, out: Path):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        PromptBuilder(tool).build(out, dict(_CONFIG))
    return [w for w in caught if issubclass(w.category, UnsupportedFeatureWarning)]


# One builder per drop path: aider drops skills+workflows (omit), opencode drops workflows and
# skills (warn) and rules (omit). Cline is not one: it inlines workflows (PRO-192).
@pytest.mark.unit
@pytest.mark.parametrize(
    ("tool", "message"),
    [
        ("aider", "Skills omitted by aider"),
        ("opencode", "Skills not supported by opencode"),
        ("opencode", "Workflows / slash commands not supported by opencode"),
        ("opencode", "Rule files omitted by opencode"),
    ],
)
def test_dropped_content_warns_during_build(tool, message, tmp_path) -> None:
    warns = _build(tool, tmp_path)
    assert message in {str(w.message) for w in warns}


@pytest.mark.unit
def test_warning_does_not_change_generated_files(tmp_path) -> None:
    with_warn, without = tmp_path / "a", tmp_path / "b"
    _build("opencode", with_warn)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        PromptBuilder("opencode").build(without, dict(_CONFIG))
    assert _snapshot(with_warn) == _snapshot(without)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("tool", "feature"),
    [
        ("opencode", Feature.SKILLS),
        ("opencode", Feature.WORKFLOWS),
        ("opencode", Feature.RULES),
    ],
)
def test_fail_policy_stops_build_before_writing(tool, feature, monkeypatch, tmp_path) -> None:
    monkeypatch.setitem(capabilities.POLICY_OVERRIDES, (tool, feature), DegradationPolicy.FAIL)
    with pytest.raises(UnsupportedFeatureError):
        PromptBuilder(tool).build(tmp_path, dict(_CONFIG))
    assert list(tmp_path.iterdir()) == []


@pytest.mark.unit
def test_supported_target_emits_no_content_warning(tmp_path) -> None:
    warns = _build("claude", tmp_path)
    assert not {w for w in warns if "Skills" in str(w.message) or "Rule" in str(w.message)}


@pytest.mark.unit
def test_content_features_reads_only_what_is_used() -> None:
    bare = Agent(name="a", description="d", system_prompt="p")
    rich = Agent(name="b", description="d", system_prompt="p", skills=["s"], workflows=["w"])
    assert content_features({"a": bare}) == {
        Feature.AGENTS,
        Feature.RULES,
        Feature.ROOT_INSTRUCTIONS,
    }
    assert Feature.SKILLS in content_features({"b": rich})
    assert content_features({}) == set()
    assert Feature.GLOB_SCOPED_RULES not in content_features({"b": rich})


@pytest.mark.unit
def test_content_features_uses_the_resolved_agent() -> None:
    bare = Agent(name="a", description="d", system_prompt="p")
    rich = bare.model_copy(update={"skills": ["s"]})
    assert Feature.SKILLS in content_features({"a": bare}, lambda _k, _a: rich)


def _agent_dir(root: Path, ir_version: str) -> Path:
    d = root / "code" / "minimal"
    d.mkdir(parents=True)
    (d / "prompt.md").write_text(
        f"---\nname: code\ndescription: d\nir_version: '{ir_version}'\nsystem_prompt: p\n---\n\nBody\n",
        encoding="utf-8",
    )
    return root


@pytest.mark.unit
def test_discovery_keeps_declared_ir_version(tmp_path) -> None:
    root = _agent_dir(tmp_path, "1.1")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        agents = RegistryDiscovery(root).discover_agents()
    assert agents["code"].ir_version == "1.1"


@pytest.mark.unit
def test_prompt_builder_passes_declared_ir_version_to_builder(tmp_path) -> None:
    agent = Agent(ir_version="1.1", name="code", description="d", system_prompt="p")
    pb = PromptBuilder("claude")
    with patch.object(pb.registry, "get_all_agents", return_value={"code": agent}):
        with patch.object(pb.builder, "build", return_value="x") as build:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                pb.build(tmp_path, dict(_CONFIG), dry_run=True)
    assert build.call_args.args[0].ir_version == "1.1"
