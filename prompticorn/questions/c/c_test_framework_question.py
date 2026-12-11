"""C framework question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class CTestFrameworkQuestion(ToolChoiceQuestion):
    """C framework - core, single-select (PRO-176).

    Backs the ``Framework`` row of the C conventions, which used to show a
    value init never asked for.
    """

    question_key = "c_test_framework"
    prompt_text = "Which test framework does the C code use?"
    prompt_explanation = "The test framework shapes how tests are written, organised and run."
    choices = {
        "Unity": "Small, portable unit test framework popular for embedded C",
        "CMocka": "Unit testing with built-in mock objects",
        "Check": "Unit tests run in separate processes to isolate crashes",
        "Criterion": "Modern framework with automatic test registration",
    }
