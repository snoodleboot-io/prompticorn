"""`prompticorn switch` warns about features the target will lose, before switching (PRO-114)."""

from unittest.mock import patch

import pytest
from click.testing import CliRunner

from prompticorn.builders import capabilities
from prompticorn.builders.capability_preflight import lost_on_switch
from prompticorn.builders.degradation_policy import DegradationPolicy
from prompticorn.builders.feature import Feature
from prompticorn.cli import cli

_CONFIG = {"active_personas": ["fullstack_software_engineer"], "ai_tool": "kilo-ide"}


class _Manager:
    current_tool = "kilo-ide"

    def __init__(self, order: list[str]) -> None:
        self.order = order

    def remove_outputs_created_by(self, tool: str) -> list[str]:
        self.order.append("remove")
        return []


class _Builder:
    def __init__(self, order: list[str]) -> None:
        self.order = order

    def build(self, *args: object, **kwargs: object) -> list[str]:
        self.order.append("build")
        return []


def _invoke_switch(order: list[str], tool: str = "claude"):
    with (
        patch("prompticorn.cli.ConfigHandler.config_exists", return_value=True),
        patch("prompticorn.cli.ConfigHandler.load_config", return_value=dict(_CONFIG)),
        patch("prompticorn.cli.ConfigHandler.save_config"),
        patch("prompticorn.cli.ToolOutputManager", return_value=_Manager(order)),
        patch("prompticorn.cli._get_builder", return_value=_Builder(order)),
    ):
        return CliRunner().invoke(cli, ["switch", tool])


@pytest.mark.unit
def test_preflight_reports_dropped_permissions_for_claude() -> None:
    lost = {d.feature for d in lost_on_switch("claude", _CONFIG)}
    assert Feature.PERMISSIONS in lost


@pytest.mark.unit
def test_preflight_for_kilo_ide_reports_nothing_the_config_does_not_use() -> None:
    assert lost_on_switch("kilo-ide", _CONFIG) == []


@pytest.mark.unit
def test_preflight_ignores_glob_scoped_rules_nothing_uses() -> None:
    assert Feature.GLOB_SCOPED_RULES not in {d.feature for d in lost_on_switch("kilo-cli", _CONFIG)}


@pytest.mark.unit
def test_preflight_policies_come_from_the_matrix() -> None:
    lost = {d.feature: d.policy for d in lost_on_switch("aider", _CONFIG)}
    assert lost[Feature.SKILLS] is DegradationPolicy.OMIT
    assert lost[Feature.PERMISSIONS] is DegradationPolicy.WARN


@pytest.mark.unit
def test_switch_warns_before_removing_or_building() -> None:
    order: list[str] = []
    result = _invoke_switch(order)
    assert result.exit_code == 0, result.output
    assert "claude cannot express these features" in result.output
    assert "Permissions not supported by claude" in result.output
    assert result.output.index("cannot express") < result.output.index("Removing old artifacts")
    assert order == ["remove", "build"]


@pytest.mark.unit
def test_switch_to_the_most_capable_tool_does_not_warn_about_permissions() -> None:
    result = _invoke_switch([], tool="kilo-ide")
    assert result.exit_code == 0, result.output
    assert "cannot express" not in result.output
    assert "Permissions" not in result.output


@pytest.mark.unit
def test_switch_aborts_before_touching_files_when_policy_is_fail(monkeypatch) -> None:
    monkeypatch.setitem(
        capabilities.POLICY_OVERRIDES, ("claude", Feature.PERMISSIONS), DegradationPolicy.FAIL
    )
    order: list[str] = []
    result = _invoke_switch(order)
    assert result.exit_code != 0
    assert "Aborting" in result.output
    assert order == []
