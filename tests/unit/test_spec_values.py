"""Tests for scalar-or-list spec value rendering (PRO-170)."""

import jinja2
import pytest

from prompticorn.builders.template_handlers.resolvers.custom_filters import (
    register_custom_filters,
)
from prompticorn.spec_values import as_list, effective_linters, join_values


@pytest.mark.unit
class TestJoinValues:
    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            (["ruff", "pyright"], "ruff, pyright"),
            ("ruff", "ruff"),
            ([], ""),
            ("", ""),
            (None, ""),
            (("a", "", None, "b"), "a, b"),
        ],
    )
    def test_renders_scalar_or_list_as_text(self, value, expected):
        assert join_values(value) == expected

    def test_registered_as_custom_filter(self):
        environment = jinja2.Environment()
        register_custom_filters(environment)
        template = environment.from_string('{{ x | join_values or "e.g., none" }}')
        assert template.render(x=["ruff", "pyright"]) == "ruff, pyright"
        assert template.render(x=[]) == "e.g., none"

    def test_as_list_wraps_scalars(self):
        assert as_list("ruff") == ["ruff"]
        assert as_list(["ruff"]) == ["ruff"]
        assert as_list(None) == []


@pytest.mark.unit
class TestEffectiveLinters:
    def test_seeded_linters_follow_the_linter_answer(self):
        # init seeds linters=[ruff]; the user answered ruff + pyright.
        spec = {"language": "python", "linter": ["ruff", "pyright"], "linters": ["ruff"]}
        assert effective_linters(spec) == ["ruff", "pyright"]

    def test_untouched_seed_does_not_contradict_a_deselected_default(self):
        # The user dropped ruff; the seed must not resurface it.
        spec = {"language": "python", "linter": ["pyright"], "linters": ["ruff"]}
        assert effective_linters(spec) == ["pyright"]

    def test_explicit_linters_are_kept(self):
        spec = {"language": "python", "linter": "ruff", "linters": ["ruff", "mypy"]}
        assert effective_linters(spec) == ["ruff", "mypy"]

    def test_no_linter_answer_keeps_linters(self):
        assert effective_linters({"language": "python", "linters": ["ruff"]}) == ["ruff"]
        assert effective_linters({}) == []
