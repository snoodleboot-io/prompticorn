"""shell framework question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class ShellTestFrameworkQuestion(ToolChoiceQuestion):
    """shell framework - core, single-select (PRO-176).

    Backs the ``Framework`` row of the shell conventions, which used to show a
    value init never asked for.
    """

    question_key = "shell_test_framework"
    prompt_text = "Which test framework do the shell scripts use?"
    prompt_explanation = "The test framework shapes how tests are written, organised and run."
    choices = {
        "bats-core": "Bash Automated Testing System, TAP-compliant",
        "ShellSpec": "BDD-style framework for POSIX shells",
        "shUnit2": "xUnit-style framework for Bourne-compatible shells",
    }
