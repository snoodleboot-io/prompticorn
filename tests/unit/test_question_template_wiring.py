"""Guard: init answers and convention rows stay wired to each other (PRO-170 family).

Two directions are checked, both read from the Jinja2 AST rather than by regex:

* **Every answer is rendered.** A question's answer is stored under
  ``spec_key_for(question, language)``. If no template reads that key, the
  user's choice is silently dropped. That is exactly how JavaScript's package
  manager/test framework (PRO-173), the HTML version (PRO-174) and the
  C/C++/Terraform/R/Julia versions (PRO-178) went missing.
* **Every rendered row is askable** (PRO-176, PRO-177). A value a convention
  renders must be backed by a question in that language's pipeline, or be
  rendered only inside an ``{% if <value> %}`` guard, or be in a small
  allowlist with the reason. Otherwise the row shows a seeded default or an
  ``e.g.`` placeholder the user had no way to set - as linter, formatter,
  package manager, test framework, mocking library, coverage tool and coverage
  targets did for most languages outside Python.
"""

import importlib
import inspect
import pkgutil

import jinja2
import pytest
from jinja2 import meta, nodes

import prompticorn.questions as questions_package
from prompticorn.content.content_resolver import read_core_convention, read_language_convention
from prompticorn.questions.base.question import Question
from prompticorn.questions.base.repeat_group_question import RepeatGroupQuestion
from prompticorn.questions.handlers.handle_single_language_questions import spec_key_for
from prompticorn.questions.language import (
    _load_pipelines,
    get_core_questions,
    get_single_language_questions,
)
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
    # The context derives the comma-joined ``databases`` / ``data_access`` the
    # templates read from data_stores (PRO-78); PRO-79 renders it per store.
    "data_stores": "rendered as databases / data_access by the convention context",
}

# Template variables the render context derives from a differently named spec
# key: the template variable is askable when that spec key is.
DERIVED_FROM: dict[str, str] = {
    "coverage_targets": "coverage",  # resolve_coverage_targets(spec.coverage)
    "linters": "linter",  # effective_linters() follows the linter answer
    "databases": "data_stores",  # legacy_data_system_context() joins the store names
    "data_access": "data_stores",  # ... and the stores' access layers
}

# Language-template variables that no pipeline question sets and that are not
# guarded, with the reason each is still always a real value (PRO-176).
NOT_ASKED_BUT_SET: dict[str, str] = {
    "language": "chosen by init's language selection before any pipeline question",
    "config": "the spec mapping itself, read as config.<field>",
}

# Core-convention variables that are not pipeline questions and not guarded.
CORE_NOT_ASKED_BUT_SET: dict[str, str] = {
    "repository_type": "chosen by init's repository-type question",
    "source_layout": "derived from the language (and layout_style) by the context",
    "language_areas": "derived from the configured folders by the context",
    "languages": "derived from the configured folders by the context",
    "commit_style": "asked by the project questions, for every language",
    "pr_size": "asked by the project questions, for every language",
    "deploy_target": "asked by the project questions, for every language",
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


def _names_in(node: nodes.Node) -> set[str]:
    """Variable names (and ``config.<field>`` fields) read by an expression."""
    found = {name.name for name in node.find_all(nodes.Name)}
    if isinstance(node, nodes.Name):
        found.add(node.name)
    for getattr_node in [node, *node.find_all(nodes.Getattr)]:
        if (
            isinstance(getattr_node, nodes.Getattr)
            and isinstance(getattr_node.node, nodes.Name)
            and getattr_node.node.name == "config"
        ):
            found.add(getattr_node.attr)
    return found


def _unguarded_names(source: str) -> set[str]:
    """Variables read at least once outside an ``{% if %}`` that tests them.

    A read inside ``{% if x %}...{% endif %}`` (or ``a if x else b``) is guarded
    for ``x``: it renders only when ``x`` is set. ``elif``/``else`` branches are
    not guarded by the ``if`` test.
    """
    unguarded: set[str] = set()

    def visit(node: nodes.Node, guards: frozenset[str]) -> None:
        if isinstance(node, nodes.If):
            # The test itself is how a value is guarded, not a rendered row.
            visit_all(node.body, guards | _names_in(node.test))
            for branch in node.elif_:
                visit(branch, guards)
            visit_all(node.else_, guards)
            return
        if isinstance(node, nodes.CondExpr):
            visit(node.expr1, guards | _names_in(node.test))
            if node.expr2 is not None:
                visit(node.expr2, guards)
            return
        if isinstance(node, nodes.Name) and node.ctx == "load":
            if node.name not in guards:
                unguarded.add(node.name)
            return
        if (
            isinstance(node, nodes.Getattr)
            and isinstance(node.node, nodes.Name)
            and node.node.name == "config"
        ):
            if node.attr not in guards:
                unguarded.add(node.attr)
            return
        for child in node.iter_child_nodes():
            visit(child, guards)

    def visit_all(children: list[nodes.Node], guards: frozenset[str]) -> None:
        for child in children:
            visit(child, guards)

    ast = _environment().parse(source)
    visit(ast, frozenset())
    # Only variables the template does not define itself ({% set %}, loops).
    return unguarded & _referenced_names(source)


def _core_references() -> set[str]:
    return _referenced_names(read_core_convention("conventions") or "")


def _pipeline_questions(language: str) -> list[Question]:
    """The questions single-language init asks: core, then single-only."""
    return get_core_questions(language) + get_single_language_questions(language)


def _spec_keys(language: str) -> dict[str, str]:
    """Map each asked question's spec key to the question class name."""
    return {
        spec_key_for(question, language): type(question).__name__
        for question in _pipeline_questions(language)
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


@pytest.mark.unit
class TestTemplateRowsAreAskable:
    """PRO-176: a row never shows a value the user had no way to set."""

    @pytest.mark.parametrize("language", _PIPELINE_LANGUAGES)
    def test_every_rendered_value_is_asked_or_guarded(self, language):
        source = read_language_convention(language)
        assert source is not None
        asked = set(_spec_keys(language))
        unaskable = {
            name
            for name in _unguarded_names(source)
            if DERIVED_FROM.get(name, name) not in asked and name not in NOT_ASKED_BUT_SET
        }
        assert not unaskable, (
            f"conventions-{language}.md renders {sorted(unaskable)} unconditionally, but "
            f"no question in the {language} pipeline sets them, so the row shows a seed or "
            "an e.g. placeholder the user never chose. Add a question to the pipeline, "
            "render the row only inside {% if <value> %}, or add it to NOT_ASKED_BUT_SET "
            "with the reason."
        )

    def test_core_convention_values_are_asked_or_guarded(self):
        """databases, data_access and error_handling are not asked for every language."""
        source = read_core_convention("conventions") or ""
        unaskable = _unguarded_names(source) - set(CORE_NOT_ASKED_BUT_SET)
        assert not unaskable, (
            f"conventions.md renders {sorted(unaskable)} unconditionally, but not every "
            "language's pipeline asks for them. Guard the row with {% if <value> %}."
        )

    def test_allowlists_name_real_template_variables(self):
        language_names = set().union(
            *(
                _referenced_names(read_language_convention(lang) or "")
                for lang in _PIPELINE_LANGUAGES
            )
        )
        assert not set(NOT_ASKED_BUT_SET) - language_names
        assert not set(CORE_NOT_ASKED_BUT_SET) - _core_references()

    def test_guard_analysis(self):
        """Reads inside a matching {% if %} or conditional expression are guarded."""
        source = (
            "{% if a %}{{ a }}{{ b }}{% elif c %}{{ c }}{% else %}{{ a }}{% endif %}"
            '{{ d if d else "" }}{% if config.e %}{{ config.e }}{% endif %}{{ config.f }}'
        )
        # b: no guard; a: read in the else branch; f: never tested. c is read
        # only inside its own elif, d inside its conditional expression, e
        # inside {% if config.e %}.
        assert _unguarded_names(source) == {"a", "b", "f"}


def _pipeline_question_classes() -> set[str]:
    names: set[str] = set()
    for config in _load_pipelines().values():
        if not isinstance(config, dict):
            continue
        names.update(config.get("core") or [])
        names.update(config.get("single") or [])
        for folder_questions in (config.get("fungible") or {}).values():
            names.update(folder_questions or [])
    return names | _group_member_classes(names)


def _group_member_classes(names: set[str]) -> set[str]:
    """Selector and item question classes reached through listed repeat groups."""
    members: set[str] = set()
    for group in _all_subclasses(RepeatGroupQuestion):
        if group.__name__ in names:
            members.add(type(group.selector).__name__)
            members.update(item.__name__ for item in group.item_questions)
    return members


def _all_subclasses(cls: type[RepeatGroupQuestion]) -> list[type[RepeatGroupQuestion]]:
    found: list[type[RepeatGroupQuestion]] = []
    for sub in cls.__subclasses__():
        found.append(sub)
        found.extend(_all_subclasses(sub))
    return found


def _language_question_classes() -> dict[str, str]:
    """Question classes defined in the per-language/data/testing packages."""
    found: dict[str, str] = {}
    for module_info in pkgutil.walk_packages(
        questions_package.__path__, questions_package.__name__ + "."
    ):
        # base/ and project/ hold the flow's own questions (repository type,
        # project settings), which init asks outside the language pipelines.
        if module_info.name.split(".")[2] in {"base", "project", "handlers"}:
            continue
        module = importlib.import_module(module_info.name)
        for name, cls in inspect.getmembers(module, inspect.isclass):
            if cls.__module__ == module.__name__ and issubclass(cls, Question):
                found[name] = module.__name__
    return found


@pytest.mark.unit
class TestEveryQuestionIsReachable:
    """PRO-177: a question class no pipeline names is never asked."""

    def test_every_question_class_is_in_a_pipeline(self):
        in_pipelines = _pipeline_question_classes()
        unreachable = {
            name: module
            for name, module in _language_question_classes().items()
            if name not in in_pipelines
        }
        assert not unreachable, (
            f"These question classes are wired into no pipeline, so init never asks "
            f"them: {unreachable}. Add them to question_pipelines.yaml or delete them."
        )

    def test_discovery_finds_known_classes(self):
        classes = _language_question_classes()
        assert "PythonLinterQuestion" in classes
        assert "CoverageTargetsQuestion" in classes
        assert "DatabasesQuestion" in classes
