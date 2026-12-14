"""Tests for the shared question runner and conditional questions (PRO-75)."""

from typing import Any

import pytest

from prompticorn.questions.base.item_question import ItemQuestion
from prompticorn.questions.base.question import Question
from prompticorn.questions.base.repeat_group_question import RepeatGroupQuestion
from prompticorn.questions.handlers.handle_single_language_questions import (
    HandleSingleLanguageQuestions,
)
from prompticorn.questions.language import (
    LANGUAGE_KEYS,
    QuestionPipelineError,
    _load_pipelines,
    get_fungible_questions,
    get_language_questions,
    get_single_language_questions,
)
from prompticorn.questions.runner import ask_question, run_questions, spec_key_for

DB_QUESTION = "Which database(s) does this folder use?"
SEEDED_KEYS = {"language", "type", "subtype", "folder"}


class _Plain(Question):
    key = "python_plain"  # type: ignore[assignment]
    question_text = "Plain?"  # type: ignore[assignment]
    explanation = "why"  # type: ignore[assignment]
    options = ["a", "b", "c"]  # type: ignore[assignment]
    default = "b"  # type: ignore[assignment]


class _Dependent(_Plain):
    key = "python_dep"  # type: ignore[assignment]
    question_text = "Dependent?"  # type: ignore[assignment]
    depends_on = ("flag",)


class _NoOptions(_Plain):
    key = "python_empty"  # type: ignore[assignment]
    question_text = "Empty?"  # type: ignore[assignment]
    options = []  # type: ignore[assignment]


def _recorder(answer: Any = "a"):
    calls: list[dict[str, Any]] = []

    def select(**kwargs: Any) -> Any:
        calls.append(kwargs)
        return answer

    return select, calls


class TestQuestionDefaults:
    def test_unconditional_question_always_applies(self):
        assert _Plain().applies({})

    def test_applies_requires_all_dependencies_truthy(self):
        q = _Dependent()
        assert not q.applies({})
        assert not q.applies({"flag": []})
        assert q.applies({"flag": ["x"]})

    def test_default_present_matches_static_properties(self):
        p = _Plain().present({})
        assert p.options == ["a", "b", "c"]
        assert p.default_index == 1
        assert p.default_indices == {0}
        assert p.allow_multiple is False
        assert p.none_index is None

    def test_default_index_falls_back_to_zero(self):
        class Missing(_Plain):
            default = "zzz"  # type: ignore[assignment]

        assert Missing().present({}).default_index == 0


class TestRunQuestions:
    def test_unconditional_question_is_asked_and_stored(self):
        select, calls = _recorder("c")
        spec: dict[str, Any] = {}
        run_questions([_Plain()], spec, "python", select)
        assert spec == {"plain": "c"}
        assert calls[0]["default_index"] == 1
        assert set(calls[0]) == {
            "question",
            "options",
            "explanations",
            "question_explanation",
            "default_index",
            "default_indices",
            "allow_multiple",
            "none_index",
        }

    def test_false_predicate_is_not_asked_and_seeded_key_removed(self):
        select, calls = _recorder()
        spec: dict[str, Any] = {"dep": ["stale"]}
        run_questions([_Dependent()], spec, "python", select)
        assert calls == []
        assert "dep" not in spec

    def test_true_predicate_is_asked(self):
        select, calls = _recorder("a")
        spec: dict[str, Any] = {"flag": ["x"]}
        run_questions([_Dependent()], spec, "python", select)
        assert spec["dep"] == "a"
        assert len(calls) == 1

    def test_later_question_sees_earlier_answer(self):
        class Flag(_Plain):
            key = "python_flag"  # type: ignore[assignment]

        select, calls = _recorder("a")
        spec: dict[str, Any] = {}
        run_questions([Flag(), _Dependent()], spec, "python", select)
        assert len(calls) == 2

    def test_empty_options_skips_and_pops(self):
        select, calls = _recorder()
        spec: dict[str, Any] = {"empty": "stale"}
        run_questions([_NoOptions()], spec, "python", select)
        assert calls == []
        assert "empty" not in spec

    def test_ask_question_resolves_value(self):
        class Resolving(_Plain):
            def get_value(self, answer: Any) -> Any:
                return {"picked": answer}

        select, _ = _recorder("a")
        assert ask_question(Resolving(), {}, select) == {"picked": "a"}


def _scripted(answers: dict[str, Any]):
    asked: list[str] = []

    def select(question, options, default_index=0, allow_multiple=False, **_kw):
        if question == "What is your primary language?":
            return answers[question]
        asked.append(question)
        if question in answers:
            return answers[question]
        default = options[default_index] if options else ""
        return [default] if allow_multiple else default

    return select, asked


class TestSingleLanguageFlow:
    @pytest.fixture(autouse=True)
    def _quiet(self, monkeypatch):
        monkeypatch.setattr("click.echo", lambda *_a, **_k: None)

    def test_no_database_omits_data_access_key(self):
        select, asked = _scripted({"What is your primary language?": "go", DB_QUESTION: ["None"]})
        spec = HandleSingleLanguageQuestions(select).handle("single-language")["spec"]
        assert spec["data_stores"] == []
        assert not any("access layer" in question for question in asked)

    def test_database_asks_data_access(self):
        select, asked = _scripted(
            {"What is your primary language?": "go", DB_QUESTION: ["PostgreSQL"]}
        )
        spec = HandleSingleLanguageQuestions(select).handle("single-language")["spec"]
        assert spec["data_stores"][0]["access_layers"]
        assert "Which access layer(s) does PostgreSQL use?" in asked


class TestMonorepoFolderFlow:
    @pytest.fixture
    def folder_flow(self, monkeypatch):
        calls: list[dict[str, Any]] = []
        answers: dict[str, Any] = {}

        def select(**kwargs: Any) -> Any:
            calls.append(kwargs)
            if kwargs["question"] in answers:
                return answers[kwargs["question"]]
            opts = kwargs["options"]
            default = opts[kwargs["default_index"]] if opts else ""
            return [default] if kwargs["allow_multiple"] else default

        monkeypatch.setattr("prompticorn.ui._selector.select_option_with_explain", select)
        return calls, answers

    def _backend(self) -> dict[str, Any]:
        return {"folder": "api", "type": "backend", "subtype": "api", "language": "python"}

    def test_no_database_skips_data_access(self, folder_flow):
        from prompticorn.cli import _ask_language_questions_for_folder

        calls, answers = folder_flow
        answers[DB_QUESTION] = ["None"]
        spec = _ask_language_questions_for_folder(self._backend())
        assert spec["data_stores"] == []
        assert not any("access layer" in c["question"] for c in calls)

    def test_database_asks_data_access(self, folder_flow):
        from prompticorn.cli import _ask_language_questions_for_folder

        calls, answers = folder_flow
        answers[DB_QUESTION] = ["PostgreSQL"]
        spec = _ask_language_questions_for_folder(self._backend())
        assert spec["data_stores"][0]["access_layers"]
        assert "Which access layer(s) does PostgreSQL use?" in [c["question"] for c in calls]

    def test_stale_data_stores_are_replaced_by_the_answer(self, folder_flow):
        from prompticorn.cli import _ask_language_questions_for_folder

        _, answers = folder_flow
        answers[DB_QUESTION] = ["None"]
        folder = self._backend()
        folder["data_stores"] = [{"store": "Redis", "category": "cache", "access_layers": []}]
        assert _ask_language_questions_for_folder(folder)["data_stores"] == []

    def test_monorepo_honours_defaults_and_none_index(self, folder_flow):
        from prompticorn.cli import _ask_language_questions_for_folder

        calls, _ = folder_flow
        _ask_language_questions_for_folder(self._backend())
        expected = {q.question_text: q.present({}) for q in get_language_questions("python")}
        checked = 0
        for call in calls:
            p = expected.get(call["question"])
            if p is None:
                continue
            assert call["default_index"] == p.default_index
            assert call["default_indices"] == p.default_indices
            assert call["none_index"] == p.none_index
            checked += 1
        assert checked
        assert any(c["none_index"] is not None for c in calls)

    def test_frontend_folder_has_no_data_stores_key(self, folder_flow):
        """Design 7.4 item 5: a frontend folder is never asked about data stores."""
        from prompticorn.cli import _ask_language_questions_for_folder

        calls, _ = folder_flow
        frontend = {"folder": "web", "type": "frontend", "subtype": "ui", "language": "typescript"}
        spec = _ask_language_questions_for_folder(frontend)
        assert "data_stores" not in spec
        assert not any(c["question"] == DB_QUESTION for c in calls)

    def test_unknown_class_in_pipeline_fails_monorepo_init(self, folder_flow, monkeypatch):
        """PRO-209: a broken pipeline must not silently drop a folder's questions."""
        from prompticorn.cli import _ask_language_questions_for_folder

        monkeypatch.setattr(
            "prompticorn.questions.language._load_pipelines",
            lambda: {"python": {"core": ["NoSuchQuestion"]}},
        )
        with pytest.raises(QuestionPipelineError, match="NoSuchQuestion"):
            _ask_language_questions_for_folder(self._backend())

    def test_unknown_class_in_fungible_pipeline_fails_monorepo_init(self, folder_flow, monkeypatch):
        from prompticorn.cli import _ask_language_questions_for_folder

        monkeypatch.setattr(
            "prompticorn.questions.language._load_pipelines",
            lambda: {"python": {"core": [], "fungible": {"backend/api": ["NoSuchQuestion"]}}},
        )
        with pytest.raises(QuestionPipelineError, match="NoSuchQuestion"):
            _ask_language_questions_for_folder(self._backend())

    def test_language_without_a_pipeline_is_not_an_error(self, folder_flow, monkeypatch):
        from prompticorn.cli import _ask_language_questions_for_folder

        calls, _ = folder_flow
        monkeypatch.setattr("prompticorn.questions.language._load_pipelines", lambda: {})
        folder = self._backend()
        assert _ask_language_questions_for_folder(folder) == folder
        assert calls == []

    def test_folder_type_without_a_fungible_entry_is_not_an_error(self, folder_flow, monkeypatch):
        from prompticorn.cli import _ask_language_questions_for_folder

        calls, _ = folder_flow
        monkeypatch.setattr(
            "prompticorn.questions.language._load_pipelines",
            lambda: {"python": {"core": [], "fungible": {"frontend/ui": []}}},
        )
        folder = self._backend()
        assert _ask_language_questions_for_folder(folder) == folder
        assert calls == []


def _tier_lists(language: str) -> list[list[Question]]:
    pipeline = _load_pipelines().get(language, {})
    core = get_language_questions(language)
    lists = [core + get_single_language_questions(language)]
    fungible = pipeline.get("fungible", {}) if isinstance(pipeline, dict) else {}
    for folder_type in fungible:
        lists.append(core + get_fungible_questions(language, folder_type))
    return lists


@pytest.mark.parametrize("language", LANGUAGE_KEYS)
def test_depends_on_keys_are_produced_earlier(language):
    """D8: every depends_on key is seeded or produced by an earlier question."""
    for questions in _tier_lists(language):
        produced = set(SEEDED_KEYS)
        for question in questions:
            missing = set(question.depends_on) - produced
            assert not missing, f"{type(question).__name__} depends on {missing} not yet asked"
            if isinstance(question, RepeatGroupQuestion):
                _assert_item_dependencies(question, produced)
            produced.add(spec_key_for(question, language))


def _assert_item_dependencies(group: RepeatGroupQuestion, produced: set[str]) -> None:
    """Item questions may depend on spec keys or earlier fields of the same item."""
    item_fields = {group.item_key, *group.derived_fields}
    for item_cls in group.item_questions:
        missing = set(item_cls.depends_on) - produced - item_fields
        assert not missing, f"{item_cls.__name__} depends on {missing} not yet produced"
        item_fields.add(item_cls.item_field)


def test_item_dependencies_may_use_earlier_item_fields():
    class First(ItemQuestion):
        item_field = "first"

    class Second(ItemQuestion):
        item_field = "second"
        depends_on = ("first", "language")

    class Bad(ItemQuestion):
        item_field = "bad"
        depends_on = ("nope",)

    class Group(RepeatGroupQuestion):
        config_key = "g"
        item_key = "k"
        item_questions = (First, Second)

    _assert_item_dependencies(Group(), {"language"})
    Group.item_questions = (First, Bad)
    with pytest.raises(AssertionError):
        _assert_item_dependencies(Group(), {"language"})
