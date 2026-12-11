"""PHP coverage tool question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class PhpCoverageToolQuestion(ToolChoiceQuestion):
    """PHP coverage tool - core, single-select (PRO-176).

    Backs the ``Coverage tool`` row of the PHP conventions, which used to show a
    value init never asked for.
    """

    question_key = "php_coverage_tool"
    prompt_text = "Which coverage driver measures the PHP tests?"
    prompt_explanation = "The coverage tool measures which code the tests exercise."
    choices = {
        "PCOV": "Lightweight, fast coverage driver",
        "Xdebug": "Coverage plus debugging and profiling (slower)",
    }
