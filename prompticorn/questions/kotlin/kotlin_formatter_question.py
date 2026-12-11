"""Kotlin formatter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class KotlinFormatterQuestion(ToolChoiceQuestion):
    """Kotlin formatter - core, single-select (PRO-176).

    Backs the ``Formatter`` row of the Kotlin conventions, which used to show a
    value init never asked for.
    """

    question_key = "kotlin_formatter"
    prompt_text = "Which formatter does the Kotlin code use?"
    prompt_explanation = "The formatter fixes code layout so reviews focus on behaviour."
    choices = {
        "ktlint": "Formats to the Kotlin coding conventions (ktlint --format)",
        "ktfmt": "Facebook's opinionated formatter based on google-java-format",
    }
