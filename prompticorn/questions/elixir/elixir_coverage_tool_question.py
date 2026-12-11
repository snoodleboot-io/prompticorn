"""Elixir coverage tool question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class ElixirCoverageToolQuestion(ToolChoiceQuestion):
    """Elixir coverage tool - core, single-select (PRO-176).

    Backs the ``Coverage tool`` row of the Elixir conventions, which used to show a
    value init never asked for.
    """

    question_key = "elixir_coverage_tool"
    prompt_text = "Which coverage tool measures the Elixir tests?"
    prompt_explanation = "The coverage tool measures which code the tests exercise."
    choices = {
        "mix test --cover": "Built-in coverage via Erlang's cover",
        "ExCoveralls": "Coverage reports for CI services (Coveralls, HTML, JSON)",
    }
