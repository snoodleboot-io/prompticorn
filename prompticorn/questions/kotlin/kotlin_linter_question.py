"""Kotlin linter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class KotlinLinterQuestion(ToolChoiceQuestion):
    """Kotlin linter - core, multi-select (PRO-176).

    Backs the ``Linter`` row of the Kotlin conventions, which used to show a
    value init never asked for.
    """

    question_key = "kotlin_linter"
    prompt_text = "Which linter(s) does the Kotlin code use?"
    prompt_explanation = (
        "Linters catch bugs and style problems before review. You can select several."
    )
    choices = {
        "ktlint": "Style linter following the Kotlin coding conventions",
        "detekt": "Static analysis for code smells and complexity",
        "Android Lint": "Android-specific checks for Android projects",
    }
    default_choices = ("ktlint", "detekt")
    multiple = True
