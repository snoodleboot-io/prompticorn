"""Acceptance and unit tests for repeat-group questions (PRO-76)."""

from dataclasses import replace
from typing import Any

import pytest

from prompticorn.questions.base.item_question import ItemQuestion
from prompticorn.questions.base.question import Question
from prompticorn.questions.base.repeat_group_question import RepeatGroupQuestion
from prompticorn.questions.handlers.handle_single_language_questions import (
    HandleSingleLanguageQuestions,
)
from prompticorn.questions.runner import run_group, run_questions

PICK = "Pick fruits?"
COLOR = "Color of {}?"
LANGUAGE_PROMPT = "What is your primary language?"


class _Picker(Question):
    key = "python_pick"  # type: ignore[assignment]
    question_text = PICK  # type: ignore[assignment]
    explanation = "why"  # type: ignore[assignment]
    options = ["apple", "banana", "cherry", "None"]  # type: ignore[assignment]
    allow_multiple = True  # type: ignore[assignment]
    none_index = 3  # type: ignore[assignment]


class _Color(ItemQuestion):
    key = "python_color"  # type: ignore[assignment]
    item_field = "color"
    question_text = "Color?"  # type: ignore[assignment]
    explanation = "why"  # type: ignore[assignment]
    options = ["red", "green"]  # type: ignore[assignment]

    def present(self, answers):
        presentation = super().present(answers)
        return replace(presentation, question_text=COLOR.format(answers["fruit"]))


class _Shade(ItemQuestion):
    """Depends on an earlier field of the same item; skipped for banana."""

    key = "python_shade"  # type: ignore[assignment]
    item_field = "shade"
    question_text = "Shade?"  # type: ignore[assignment]
    explanation = "why"  # type: ignore[assignment]
    options = ["light", "dark"]  # type: ignore[assignment]
    depends_on = ("color",)

    def applies(self, answers):
        return super().applies(answers) and answers["fruit"] != "banana"


class FruitGroup(RepeatGroupQuestion):
    config_key = "fruits"
    selector = _Picker()
    item_key = "fruit"
    item_questions = (_Color, _Shade)


def _select(picked: list[str]):
    asked: list[str] = []

    def select(question, options, default_index=0, allow_multiple=False, **_kw):
        asked.append(question)
        if question == LANGUAGE_PROMPT:
            return "go"
        if question == PICK:
            return picked
        return options[0]

    return select, asked


CARDINALITIES = [
    ([], []),
    (["None"], []),
    (["apple"], [{"fruit": "apple", "color": "red", "shade": "light"}]),
    (
        ["apple", "banana", "cherry"],
        [
            {"fruit": "apple", "color": "red", "shade": "light"},
            {"fruit": "banana", "color": "red"},
            {"fruit": "cherry", "color": "red", "shade": "light"},
        ],
    ),
]


class TestRunGroup:
    @pytest.mark.parametrize(("picked", "expected"), CARDINALITIES)
    def test_cardinality(self, picked, expected):
        select, asked = _select(picked)
        spec: dict[str, Any] = {}
        run_questions([FruitGroup()], spec, "python", select)
        assert spec == {"fruits": expected}
        follow_ups = [q for q in asked if q != PICK]
        # Two follow-ups per item, minus the shade skipped for banana.
        assert len(follow_ups) == 2 * len(expected) - sum("shade" not in i for i in expected)

    def test_zero_asks_no_follow_ups(self):
        select, asked = _select([])
        run_group(FruitGroup(), {}, "python", select)
        assert asked == [PICK]

    def test_item_question_sees_item_and_spec(self):
        select, asked = _select(["cherry"])
        run_group(FruitGroup(), {"language": "go"}, "python", select)
        assert COLOR.format("cherry") in asked

    def test_follow_ups_in_selection_order(self):
        select, asked = _select(["cherry", "apple"])
        run_group(FruitGroup(), {}, "python", select)
        assert [q for q in asked if q.startswith("Color")] == [
            COLOR.format("cherry"),
            COLOR.format("apple"),
        ]

    def test_duplicate_selection_yields_one_item(self):
        select, _ = _select(["apple", "apple"])
        spec: dict[str, Any] = {}
        run_group(FruitGroup(), spec, "python", select)
        assert [i["fruit"] for i in spec["fruits"]] == ["apple"]

    def test_skipped_group_leaves_key_absent_and_pops_seed(self):
        class Gated(FruitGroup):
            depends_on = ("flag",)

        select, asked = _select(["apple"])
        spec: dict[str, Any] = {"fruits": ["stale"]}
        run_questions([Gated()], spec, "python", select)
        assert asked == []
        assert "fruits" not in spec

    def test_group_with_no_selector_options_is_skipped(self):
        class EmptyPicker(_Picker):
            options = []  # type: ignore[assignment]

        class Empty(FruitGroup):
            selector = EmptyPicker()

        select, asked = _select(["apple"])
        spec: dict[str, Any] = {"fruits": []}
        run_questions([Empty()], spec, "python", select)
        assert asked == []
        assert "fruits" not in spec

    def test_new_item_can_seed_derived_fields(self):
        class Derived(FruitGroup):
            derived_fields = ("initial",)

            def new_item(self, selected, answers):
                return {**super().new_item(selected, answers), "initial": selected[0]}

        select, _ = _select(["apple"])
        spec: dict[str, Any] = {}
        run_group(Derived(), spec, "python", select)
        assert spec["fruits"][0]["initial"] == "a"

    def test_later_question_sees_group_answer(self):
        class After(Question):
            key = "python_after"  # type: ignore[assignment]
            question_text = "After?"  # type: ignore[assignment]
            explanation = "why"  # type: ignore[assignment]
            options = ["x"]  # type: ignore[assignment]
            depends_on = ("fruits",)

        select, asked = _select(["apple"])
        run_questions([FruitGroup(), After()], {}, "python", select)
        assert "After?" in asked
        select, asked = _select([])
        run_questions([FruitGroup(), After()], {}, "python", select)
        assert "After?" not in asked


@pytest.fixture
def fixture_group(monkeypatch):
    """Append FruitGroup to the questions both flows ask."""
    monkeypatch.setattr("click.echo", lambda *_a, **_k: None)

    def with_group(questions, spec, language, select_option):
        run_questions([*questions, FruitGroup()], spec, language, select_option)

    monkeypatch.setattr(
        "prompticorn.questions.handlers.handle_single_language_questions.run_questions",
        with_group,
    )
    monkeypatch.setattr("prompticorn.cli.run_questions", with_group)


@pytest.mark.parametrize(("picked", "expected"), CARDINALITIES)
class TestFlows:
    def test_single_language_flow(self, fixture_group, picked, expected):
        select, _ = _select(picked)
        spec = HandleSingleLanguageQuestions(select).handle("single-language")["spec"]
        assert spec["fruits"] == expected

    def test_monorepo_folder_flow(self, fixture_group, monkeypatch, picked, expected):
        from prompticorn.cli import _ask_language_questions_for_folder

        select, _ = _select(picked)

        def kw_select(**kwargs: Any) -> Any:
            return select(
                kwargs["question"],
                kwargs["options"],
                kwargs["default_index"],
                kwargs["allow_multiple"],
            )

        monkeypatch.setattr("prompticorn.ui._selector.select_option_with_explain", kw_select)
        folder = {"folder": "api", "type": "backend", "subtype": "api", "language": "go"}
        assert _ask_language_questions_for_folder(folder)["fruits"] == expected
