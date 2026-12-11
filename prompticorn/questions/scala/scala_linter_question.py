"""Scala linter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class ScalaLinterQuestion(ToolChoiceQuestion):
    """Scala linter - core, multi-select (PRO-176).

    Backs the ``Linter`` row of the Scala conventions, which used to show a
    value init never asked for.
    """

    question_key = "scala_linter"
    prompt_text = "Which linter(s) does the Scala code use?"
    prompt_explanation = (
        "Linters catch bugs and style problems before review. You can select several."
    )
    choices = {
        "Scalafix": "Linting and refactoring rules",
        "WartRemover": "Compiler plugin that flags unsafe constructs",
        "Scapegoat": "Static analysis compiler plugin for code smells",
    }
    default_choices = ("Scalafix",)
    multiple = True
