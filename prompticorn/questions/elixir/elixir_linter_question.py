"""Elixir linter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class ElixirLinterQuestion(ToolChoiceQuestion):
    """Elixir linter - core, multi-select (PRO-176).

    Backs the ``Linter`` row of the Elixir conventions, which used to show a
    value init never asked for.
    """

    question_key = "elixir_linter"
    prompt_text = "Which static analysis tool(s) does the Elixir code use?"
    prompt_explanation = (
        "Linters catch bugs and style problems before review. You can select several."
    )
    choices = {
        "Credo": "Code consistency and readability checks",
        "Dialyxir": "Dialyzer success typing via mix",
        "Sobelow": "Security-focused analysis for Phoenix",
    }
    default_choices = ("Credo",)
    multiple = True
