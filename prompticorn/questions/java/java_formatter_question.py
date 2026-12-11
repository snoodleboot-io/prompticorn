"""Java formatter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class JavaFormatterQuestion(ToolChoiceQuestion):
    """Java formatter - core, single-select (PRO-176).

    Backs the ``Formatter`` row of the Java conventions, which used to show a
    value init never asked for.
    """

    question_key = "java_formatter"
    prompt_text = "Which formatter does the Java code use?"
    prompt_explanation = "The formatter fixes code layout so reviews focus on behaviour."
    choices = {
        "google-java-format": "Google's formatter, no configuration",
        "palantir-java-format": "google-java-format variant with 120-column lines",
        "Spotless": "Build plugin that applies a chosen formatter (e.g. Eclipse JDT)",
    }
