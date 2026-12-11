"""shell coverage tool question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class ShellCoverageToolQuestion(ToolChoiceQuestion):
    """shell coverage tool - core, single-select (PRO-176).

    Backs the ``Coverage tool`` row of the shell conventions, which used to show a
    value init never asked for.
    """

    question_key = "shell_coverage_tool"
    prompt_text = "Which coverage tool measures the shell tests?"
    prompt_explanation = "The coverage tool measures which code the tests exercise."
    choices = {
        "kcov": "Coverage for Bash (and compiled code) without instrumentation",
        "bashcov": "Ruby-based Bash coverage via SimpleCov",
    }
