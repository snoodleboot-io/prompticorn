"""R framework question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class RTestFrameworkQuestion(ToolChoiceQuestion):
    """R framework - core, single-select (PRO-176).

    Backs the ``Framework`` row of the R conventions, which used to show a
    value init never asked for.
    """

    question_key = "r_test_framework"
    prompt_text = "Which test framework does the R code use?"
    prompt_explanation = "The test framework shapes how tests are written, organised and run."
    choices = {
        "testthat": "The most widely used R test framework",
        "tinytest": "Lightweight, dependency-free test framework",
        "RUnit": "Classic xUnit-style framework",
    }
