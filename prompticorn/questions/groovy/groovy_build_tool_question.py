"""Groovy build tool question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class GroovyBuildToolQuestion(ToolChoiceQuestion):
    """Groovy build tool - core, single-select (PRO-176).

    Backs the ``Build tool`` row of the Groovy conventions, which used to show a
    value init never asked for.
    """

    question_key = "groovy_build_tool"
    prompt_text = "Which build tool does the Groovy project use?"
    prompt_explanation = "The build tool resolves dependencies, compiles and runs the tests."
    choices = {
        "Gradle": "The common choice for Groovy, with a Groovy build DSL",
        "Maven": "XML-configured build with the GMavenPlus plugin",
    }
