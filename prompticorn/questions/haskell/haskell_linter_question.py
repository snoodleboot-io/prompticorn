"""Haskell linter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class HaskellLinterQuestion(ToolChoiceQuestion):
    """Haskell linter - core, multi-select (PRO-176).

    Backs the ``Linter`` row of the Haskell conventions, which used to show a
    value init never asked for.
    """

    question_key = "haskell_linter"
    prompt_text = "Which linter(s) does the Haskell code use?"
    prompt_explanation = (
        "Linters catch bugs and style problems before review. You can select several."
    )
    choices = {
        "HLint": "Suggests simpler, more idiomatic code",
        "Stan": "Static analyzer for bugs and performance issues",
        "Weeder": "Finds dead code and unused exports",
    }
    default_choices = ("HLint",)
    multiple = True
