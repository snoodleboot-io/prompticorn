"""Guard: every core init answer is read by a convention template (PRO-170 family).

A question's answer is stored under ``spec_key_for(question, language)``. If no
template reads that key, the user's choice is silently dropped. That is exactly
how JavaScript's package manager/test framework (PRO-173), the HTML version
(PRO-174) and the C/C++/Terraform/R/Julia versions (PRO-178) went missing.

For every language in ``question_pipelines.yaml``, each core question's spec key
must be referenced by the language's convention or the core conventions, or be
in ``CONSUMED_ELSEWHERE`` with the reason it never appears as a template
variable. References are read from the Jinja2 AST, not by regex.
"""

import jinja2
import pytest
from jinja2 import meta, nodes

from prompticorn.content.content_resolver import read_core_convention, read_language_convention
from prompticorn.questions.handlers.handle_single_language_questions import spec_key_for
from prompticorn.questions.language import _load_pipelines, get_core_questions
from prompticorn.spec_values import register_spec_filters

# Spec keys that are read, but not as a template variable of the same name.
# Each entry must say where the value is consumed.
CONSUMED_ELSEWHERE: dict[str, str] = {
    # The convention context turns layout_style into the rendered
    # ``source_layout`` (get_source_layout), which the core conventions read.
    "layout_style": "rendered as source_layout by the convention context",
    # The convention context exposes the coverage preset/dict as
    # ``coverage_targets`` (a bare ``coverage`` would collide with the macro
    # module alias the templates import).
    "coverage": "rendered as coverage_targets by the convention context",
}

_PIPELINE_LANGUAGES = sorted(_load_pipelines())


def _environment() -> jinja2.Environment:
    environment = jinja2.Environment()
    register_spec_filters(environment)
    return environment


def _referenced_names(source: str) -> set[str]:
    """Template variables a convention reads, including ``config.<field>``."""
    ast = _environment().parse(source)
    names = set(meta.find_undeclared_variables(ast))
    for node in ast.find_all(nodes.Getattr):
        if isinstance(node.node, nodes.Name) and node.node.name == "config":
            names.add(node.attr)
    return names


def _core_references() -> set[str]:
    return _referenced_names(read_core_convention("conventions") or "")


def _spec_keys(language: str) -> dict[str, str]:
    """Map each core question's spec key to the question class name."""
    return {
        spec_key_for(question, language): type(question).__name__
        for question in get_core_questions(language)
    }


@pytest.mark.unit
class TestCoreQuestionsReachTemplates:
    @pytest.mark.parametrize("language", _PIPELINE_LANGUAGES)
    def test_every_core_answer_is_rendered(self, language):
        source = read_language_convention(language)
        assert source is not None, f"{language} has a pipeline but no convention"
        referenced = _referenced_names(source) | _core_references()

        dropped = {
            key: question
            for key, question in _spec_keys(language).items()
            if key not in referenced and key not in CONSUMED_ELSEWHERE
        }
        assert not dropped, (
            f"{language}: these answers are stored under spec keys no template reads, "
            f"so the user's choice is silently dropped: {dropped}. Render the key in "
            f"conventions-{language}.md, fix the question's config_key, or add it to "
            "CONSUMED_ELSEWHERE with the reason."
        )

    def test_allowlist_entries_are_still_asked(self):
        """CONSUMED_ELSEWHERE must not keep keys no pipeline question produces."""
        produced = {key for language in _PIPELINE_LANGUAGES for key in _spec_keys(language)}
        stale = sorted(set(CONSUMED_ELSEWHERE) - produced)
        assert not stale, f"CONSUMED_ELSEWHERE names keys no core question stores: {stale}"

    def test_guard_detects_a_dropped_key(self):
        """The AST read sees real references and misses absent ones."""
        names = _referenced_names(
            '{{ runtime or "x" }}{{ linter | join_values }}{% if config.style %}{% endif %}'
        )
        assert {"runtime", "linter", "style"} <= names
        assert "html_version" not in names
