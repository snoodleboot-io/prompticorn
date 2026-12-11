"""Tests for dependent option providers via ``present(answers)`` (PRO-77)."""

from collections.abc import Mapping
from typing import Any

from prompticorn.questions.base.presentation import Presentation
from prompticorn.questions.base.question import Question
from prompticorn.questions.runner import ask_question, run_questions

OPTIONS_BY_KIND = {
    "sql": ["postgres", "mysql", "none"],
    "nosql": ["mongodb", "redis"],
}


class _Kind(Question):
    key = "kind"  # type: ignore[assignment]
    question_text = "Kind?"  # type: ignore[assignment]
    explanation = "why"  # type: ignore[assignment]
    options = ["sql", "nosql", "other"]  # type: ignore[assignment]


class _Provider(Question):
    """Test-only provider: options depend on the prior ``kind`` answer."""

    key = "python_store"  # type: ignore[assignment]
    question_text = "Store?"  # type: ignore[assignment]
    explanation = "why"  # type: ignore[assignment]
    options = ["static-unused"]  # type: ignore[assignment]
    default_choice: str | None = "mysql"
    multiple = False

    @property
    def allow_multiple(self) -> bool:
        return self.multiple

    def present(self, answers: Mapping[str, Any]) -> Presentation:
        options = OPTIONS_BY_KIND.get(answers.get("kind", ""), [])
        return self.build_presentation(
            options,
            default=self.default_choice,
            default_values=["redis", "mysql"],
            none_option="none",
            option_explanations={o: f"about {o}" for o in options},
        )

    def get_value(self, answer: Any) -> Any:
        return {"name": answer} if isinstance(answer, str) else None


class _Static(Question):
    key = "python_static"  # type: ignore[assignment]
    question_text = "Static?"  # type: ignore[assignment]
    explanation = "why"  # type: ignore[assignment]
    options = ["a", "b"]  # type: ignore[assignment]
    default = "b"  # type: ignore[assignment]


def _recorder(answer: Any = None):
    calls: list[dict[str, Any]] = []

    def select(**kwargs: Any) -> Any:
        calls.append(kwargs)
        return kwargs["options"][0] if answer is None else answer

    return select, calls


def _presentation(**overrides: Any) -> Presentation:
    fields: dict[str, Any] = {
        "question_text": "q",
        "explanation": "e",
        "options": ["a", "b"],
        "option_explanations": {},
        "default_index": 1,
        "default_indices": {1},
        "allow_multiple": False,
        "none_index": 1,
    }
    fields.update(overrides)
    return Presentation(**fields)


class TestProviderAcceptance:
    def test_runner_passes_computed_options_to_selector(self):
        select, calls = _recorder()
        run_questions([_Provider()], {"kind": "sql"}, "python", select)
        assert calls[0]["options"] == ["postgres", "mysql", "none"]
        assert calls[0]["default_index"] == 1
        assert calls[0]["none_index"] == 2
        assert calls[0]["explanations"] == {o: f"about {o}" for o in OPTIONS_BY_KIND["sql"]}

    def test_different_prior_answers_render_different_options(self):
        shown = {}
        for kind in ("sql", "nosql"):
            select, calls = _recorder()
            run_questions([_Provider()], {"kind": kind}, "python", select)
            shown[kind] = calls[0]["options"]
        assert shown["sql"] != shown["nosql"]
        assert shown["nosql"] == ["mongodb", "redis"]

    def test_chain_uses_answer_collected_in_same_run(self):
        calls: list[dict[str, Any]] = []
        answers = iter(["nosql", "redis"])

        def pick(**kwargs: Any) -> Any:
            calls.append(kwargs)
            return next(answers)

        spec: dict[str, Any] = {}
        run_questions([_Kind(), _Provider()], spec, "python", pick)
        assert calls[1]["options"] == ["mongodb", "redis"]
        assert spec["store"] == {"name": "redis"}

    def test_static_question_unaffected(self):
        select, calls = _recorder()
        run_questions([_Static()], {"kind": "sql"}, "python", select)
        assert calls[0]["options"] == ["a", "b"]
        assert calls[0]["default_index"] == 1


class TestProviderGuarantees:
    def test_missing_default_falls_back_to_first(self):
        provider = _Provider()
        provider.default_choice = "not-there"
        assert provider.present({"kind": "nosql"}).default_index == 0

    def test_default_none_falls_back_to_first(self):
        provider = _Provider()
        provider.default_choice = None
        assert provider.present({"kind": "sql"}).default_index == 0

    def test_default_indices_resolved_against_computed_options(self):
        assert _Provider().present({"kind": "nosql"}).default_indices == {1}

    def test_default_indices_fall_back_when_none_match(self):
        built = _Provider().build_presentation(["x", "y"], default_values=["zzz"])
        assert built.default_indices == {0}

    def test_none_index_recomputed_per_options(self):
        assert _Provider().present({"kind": "sql"}).none_index == 2
        assert _Provider().present({"kind": "nosql"}).none_index is None

    def test_empty_options_yield_safe_presentation(self):
        built = _Provider().present({"kind": "other"})
        assert built.options == []
        assert (built.default_index, built.default_indices, built.none_index) == (0, set(), None)

    def test_empty_options_skip_and_store_nothing(self):
        select, calls = _recorder()
        spec: dict[str, Any] = {"kind": "other", "store": "stale"}
        run_questions([_Provider()], spec, "python", select)
        assert calls == []
        assert "store" not in spec

    def test_resolve_answer_uses_computed_options(self):
        select, _ = _recorder("mysql")
        assert ask_question(_Provider(), {"kind": "sql"}, select) == {"name": "mysql"}

    def test_get_value_receives_computed_option(self):
        select, _ = _recorder("mongodb")
        assert ask_question(_Provider(), {"kind": "nosql"}, select) == {"name": "mongodb"}

    def test_allow_multiple_comes_from_question(self):
        provider = _Provider()
        provider.multiple = True
        assert provider.present({"kind": "sql"}).allow_multiple is True

    def test_text_overrides_and_static_fallbacks(self):
        provider = _Provider()
        built = provider.build_presentation(["a"], question_text="Custom?", explanation="because")
        assert (built.question_text, built.explanation) == ("Custom?", "because")
        assert provider.build_presentation(["a"]).question_text == "Store?"


class TestNormalized:
    def test_valid_presentation_unchanged(self):
        built = _presentation()
        assert built.normalized() == built

    def test_stale_indices_clamped(self):
        built = _presentation(default_index=9, default_indices={7}, none_index=5).normalized()
        assert (built.default_index, built.default_indices, built.none_index) == (0, {0}, None)

    def test_ask_question_normalizes_hand_built_presentation(self):
        class Handbuilt(_Static):
            def present(self, answers: Mapping[str, Any]) -> Presentation:
                return _presentation(default_index=9, none_index=9)

        select, calls = _recorder()
        ask_question(Handbuilt(), {}, select)
        assert calls[0]["default_index"] == 0
        assert calls[0]["none_index"] is None
