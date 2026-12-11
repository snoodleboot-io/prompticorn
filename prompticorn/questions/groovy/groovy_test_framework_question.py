"""Groovy framework question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class GroovyTestFrameworkQuestion(ToolChoiceQuestion):
    """Groovy framework - core, single-select (PRO-176).

    Backs the ``Framework`` row of the Groovy conventions, which used to show a
    value init never asked for.
    """

    question_key = "groovy_test_framework"
    prompt_text = "Which test framework does the Groovy code use?"
    prompt_explanation = "The test framework shapes how tests are written, organised and run."
    choices = {
        "Spock": "Specification framework with data tables and built-in mocking",
        "JUnit 5": "The JVM standard test framework",
    }
