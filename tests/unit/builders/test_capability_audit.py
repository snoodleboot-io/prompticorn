"""Audit the declared capability matrix against what every builder really emits (PRO-114).

A builder that claims a feature must produce output for it, and a builder that
produces output for a feature must claim it: ``claimed == probed`` for every
(builder, feature) cell. The probes drive the real builders and layouts; they
never read the matrix.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from prompticorn.agent_registry import Registry
from prompticorn.builders import BuilderFactory
from prompticorn.builders.base import BuildOptions
from prompticorn.builders.capabilities import MATRIX, supports
from prompticorn.builders.feature import Feature
from prompticorn.builders.layouts import ToolLayout, get_layout
from prompticorn.tools import TOOLS

_CONFIG: dict[str, Any] = {
    "spec": {"language": "python"},
    "active_personas": ["fullstack_software_engineer"],
    "variant": "minimal",
}
_BUILDERS = sorted({spec.builder_name for spec in TOOLS.values()})


@pytest.fixture(scope="module")
def base_agent() -> Any:
    """A real shipped agent with subagents, permissions and no tools."""
    agent = Registry.from_resolver().get_all_agents()["architect"]
    return agent.model_copy(update={"tools": [], "permissions": None, "workflows": []})


def _flatten(output: str | dict[str, Any]) -> str:
    return output if isinstance(output, str) else json.dumps(output, default=str, sort_keys=True)


def _build(name: str, agent: Any) -> str | dict[str, Any]:
    return BuilderFactory.get_builder(name).build(agent, BuildOptions(), _CONFIG)


def _written(tmp_path: Path, files: list[str]) -> bool:
    return bool(files) and all((tmp_path / f).exists() for f in files)


def _probe_agents(name: str, agent: Any, tmp_path: Path) -> bool:
    return _written(tmp_path, get_layout(name).write_agent(tmp_path, "probe", _build(name, agent)))


def _probe_subagents(name: str, agent: Any, tmp_path: Path) -> bool:
    out = _build(name, agent)
    keys = list(out) if isinstance(out, dict) else []
    return get_layout(name).writes_subagents or any("subagent" in k for k in keys)


def _probe_skills(name: str, agent: Any, tmp_path: Path) -> bool:
    skill = "---\nname: probe\ndescription: A probe skill.\n---\n\nBody.\n"
    return _written(tmp_path, get_layout(name).write_skill(tmp_path, "probe", skill))


def _probe_workflows(name: str, agent: Any, tmp_path: Path) -> bool:
    layout = get_layout(name)
    if layout.writes_workflows:
        return _written(tmp_path, layout.write_workflow(tmp_path, "probe", "# Probe\n\nStep.\n"))
    if layout.shares_workflows:
        # Single-file targets inline each workflow once (PRO-192).
        builder = BuilderFactory.get_builder(name)
        builder.write_shared_workflows(tmp_path, ["accessibility"], "minimal")
        written = " ".join(
            f.read_text(encoding="utf-8") for f in tmp_path.rglob("*") if f.is_file()
        )
        return "accessibility" in written.lower()
    # Claude emits workflows from inside the builder, keyed by path.
    wf_agent = agent.model_copy(update={"workflows": ["accessibility"]})
    out = _build(name, wf_agent)
    return isinstance(out, dict) and any("workflow" in k for k in out)


def _rule_texts(name: str, tmp_path: Path) -> list[str]:
    builder = BuilderFactory.get_builder(name)
    files = builder.write_rules_files(tmp_path, _CONFIG)
    return [(tmp_path / f).read_text(encoding="utf-8") for f in files]


def _probe_rules(name: str, agent: Any, tmp_path: Path) -> bool:
    # Claude ships conventions through generate_all_conventions, not write_rules_files.
    return bool(_rule_texts(name, tmp_path)) or get_layout(name).emits_claude_md


def _probe_glob_rules(name: str, agent: Any, tmp_path: Path) -> bool:
    return any(
        marker in text for text in _rule_texts(name, tmp_path) for marker in ("globs", "applyTo")
    )


def _probe_root(name: str, agent: Any, tmp_path: Path) -> bool:
    layout: ToolLayout = get_layout(name)
    return layout.emits_agents_md or layout.emits_claude_md


def _probe_tools(name: str, agent: Any, tmp_path: Path) -> bool:
    with_tools = agent.model_copy(update={"tools": ["read"]})
    return _flatten(_build(name, agent)) != _flatten(_build(name, with_tools))


def _probe_permissions(name: str, agent: Any, tmp_path: Path) -> bool:
    guarded = agent.model_copy(update={"permissions": {"edit": {"*": "deny"}, "read": "allow"}})
    return _flatten(_build(name, agent)) != _flatten(_build(name, guarded))


_PROBES = {
    Feature.AGENTS: _probe_agents,
    Feature.SUBAGENTS: _probe_subagents,
    Feature.SKILLS: _probe_skills,
    Feature.WORKFLOWS: _probe_workflows,
    Feature.RULES: _probe_rules,
    Feature.GLOB_SCOPED_RULES: _probe_glob_rules,
    Feature.ROOT_INSTRUCTIONS: _probe_root,
    Feature.TOOL_RESTRICTIONS: _probe_tools,
    Feature.PERMISSIONS: _probe_permissions,
}


@pytest.mark.unit
def test_matrix_covers_exactly_the_registered_builders() -> None:
    assert sorted(MATRIX) == _BUILDERS


@pytest.mark.unit
def test_every_feature_has_a_probe() -> None:
    assert set(_PROBES) == set(Feature)


@pytest.mark.unit
@pytest.mark.parametrize("feature", list(Feature), ids=lambda f: f.value)
@pytest.mark.parametrize("name", _BUILDERS)
def test_claimed_support_matches_real_output(
    name: str, feature: Feature, base_agent: Any, tmp_path: Path
) -> None:
    produced = _PROBES[feature](name, base_agent, tmp_path)
    claimed = supports(name, feature)
    assert claimed == produced, (
        f"{name} {'claims' if claimed else 'does not claim'} {feature.value} "
        f"but {'produces' if produced else 'does not produce'} output for it"
    )
