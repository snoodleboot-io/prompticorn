"""Unit and acceptance tests for the capability matrix and degradation policy (PRO-114)."""

import ast
import inspect
import warnings

import pytest

from prompticorn.builders import capabilities
from prompticorn.builders.base import Builder, BuildOptions
from prompticorn.builders.capabilities import (
    DEFAULT_POLICY,
    MATRIX,
    POLICY_OVERRIDES,
    capability,
    degradations,
    enforce,
    policy_for,
    resolve_builder,
    supports,
)
from prompticorn.builders.degradation_policy import DegradationPolicy
from prompticorn.builders.errors import UnsupportedFeatureError, UnsupportedFeatureWarning
from prompticorn.builders.feature import Feature
from prompticorn.builders.support_level import SupportLevel
from prompticorn.builders.claude_builder import ClaudeBuilder
from prompticorn.builders.kilo_builder import KiloBuilder
from prompticorn.builders.opencode_builder import OpenCodeBuilder
from prompticorn.builders.aider_builder import AiderBuilder
from prompticorn.ir.models import Agent


def _agent(**kw: object) -> Agent:
    base: dict[str, object] = {"name": "probe", "description": "Probe.", "system_prompt": "Do."}
    return Agent(**(base | kw))  # type: ignore[arg-type]


@pytest.mark.unit
class TestDeclaredAsData:
    """AC: the matrix is declared as data, not scattered conditionals."""

    def test_module_level_declarations_are_plain_dicts(self) -> None:
        assert isinstance(MATRIX, dict)
        assert isinstance(DEFAULT_POLICY, dict)
        assert isinstance(POLICY_OVERRIDES, dict)

    def test_every_feature_has_a_default_policy(self) -> None:
        assert set(DEFAULT_POLICY) == set(Feature)

    def test_overrides_reference_real_builders_and_features(self) -> None:
        for builder, feature in POLICY_OVERRIDES:
            assert builder in MATRIX
            assert feature in Feature

    def test_no_functions_branch_on_a_builder_name(self) -> None:
        """Querying code never special-cases a builder; only the tables name them."""
        tree = ast.parse(inspect.getsource(capabilities))
        names = set(MATRIX)
        for func in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
            literals = {
                c.value
                for c in ast.walk(func)
                if isinstance(c, ast.Constant) and isinstance(c.value, str)
            }
            assert not (literals & names), f"{func.name} hard-codes a builder name"

    def test_absent_cell_is_unsupported(self) -> None:
        assert capability("aider", Feature.SKILLS).level is SupportLevel.UNSUPPORTED
        assert not supports("aider", Feature.SKILLS)

    def test_partial_counts_as_emitted(self) -> None:
        assert capability("cline", Feature.AGENTS).level is SupportLevel.PARTIAL
        assert supports("cline", Feature.AGENTS)


@pytest.mark.unit
class TestResolveBuilder:
    @pytest.mark.parametrize("spelling", ["copilot_chat", "copilot-chat", "copilotchat"])
    def test_spellings_resolve(self, spelling: str) -> None:
        assert resolve_builder(spelling) == "copilot_chat"

    def test_unknown_is_none(self) -> None:
        assert resolve_builder("nonesuch") is None


@pytest.mark.unit
class TestDegradationPolicy:
    """AC: policy applied consistently; omit never silent at default verbosity."""

    def test_supported_features_are_never_degraded(self) -> None:
        supported = [f for f in Feature if supports("kilo", f)]
        assert degradations("kilo", supported) == []

    def test_only_unsupported_used_features_are_reported(self) -> None:
        lost = degradations("claude", [Feature.PERMISSIONS, Feature.SKILLS])
        assert [d.feature for d in lost] == [Feature.PERMISSIONS]

    def test_override_beats_default(self) -> None:
        assert policy_for("aider", Feature.SKILLS) is DegradationPolicy.OMIT
        assert policy_for("claude", Feature.PERMISSIONS) is DegradationPolicy.WARN

    def test_warn_emits_a_visible_warning(self) -> None:
        with pytest.warns(UnsupportedFeatureWarning, match="Permissions not supported by claude"):
            enforce("claude", [Feature.PERMISSIONS])

    def test_omit_is_not_silent(self) -> None:
        assert policy_for("opencode", Feature.RULES) is DegradationPolicy.OMIT
        with pytest.warns(UnsupportedFeatureWarning, match="omitted by opencode"):
            enforce("opencode", [Feature.RULES])

    def test_fail_raises_before_any_warning(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setitem(POLICY_OVERRIDES, ("claude", Feature.PERMISSIONS), DegradationPolicy.FAIL)
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            with pytest.raises(UnsupportedFeatureError) as exc:
                enforce("claude", [Feature.TOOL_RESTRICTIONS, Feature.PERMISSIONS])
        assert exc.value.builder_name == "claude"
        assert exc.value.feature_name == "permissions"

    def test_every_unsupported_cell_surfaces_something(self) -> None:
        """No (builder, feature) pair can drop content without a warning or an error."""
        for builder in MATRIX:
            for feature in Feature:
                if supports(builder, feature):
                    continue
                try:
                    with pytest.warns(UnsupportedFeatureWarning):
                        enforce(builder, [feature])
                except UnsupportedFeatureError:
                    pass


@pytest.mark.unit
class TestBuilderIntegration:
    """Builders consult the matrix when a build drops something."""

    def test_claude_warns_about_dropped_permissions(self) -> None:
        agent = _agent(permissions={"edit": "deny"})
        with pytest.warns(UnsupportedFeatureWarning, match="Permissions"):
            ClaudeBuilder().enforce_capabilities(agent)

    def test_kilo_keeps_permissions_without_warning(self) -> None:
        agent = _agent(permissions={"edit": "deny"}, tools=["read"])
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            KiloBuilder().enforce_capabilities(agent)

    def test_plain_agent_warns_nothing_anywhere(self) -> None:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            for builder in (AiderBuilder(), OpenCodeBuilder(), ClaudeBuilder()):
                builder.enforce_capabilities(_agent())

    def test_aider_build_announces_dropped_tools(self) -> None:
        with pytest.warns(UnsupportedFeatureWarning, match="Tool restrictions omitted by aider"):
            AiderBuilder().build(_agent(tools=["read"]), options=BuildOptions())

    def test_supports_feature_reads_the_matrix(self) -> None:
        assert KiloBuilder().supports_feature("permissions")
        assert KiloBuilder().supports_feature("tools")
        assert not ClaudeBuilder().supports_feature("permissions")
        assert not Builder.supports_feature(OpenCodeBuilder(), "skills")
        assert not KiloBuilder().supports_feature("telepathy")
