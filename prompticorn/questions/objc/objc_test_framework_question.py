"""Objective-C framework question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class ObjcTestFrameworkQuestion(ToolChoiceQuestion):
    """Objective-C framework - core, single-select (PRO-176).

    Backs the ``Framework`` row of the Objective-C conventions, which used to show a
    value init never asked for.
    """

    question_key = "objc_test_framework"
    prompt_text = "Which test framework does the Objective-C code use?"
    prompt_explanation = "The test framework shapes how tests are written, organised and run."
    choices = {
        "XCTest": "Apple's built-in test framework",
        "Kiwi": "BDD-style framework with built-in mocking",
        "Specta + Expecta": "BDD-style specs with a matcher library",
    }
