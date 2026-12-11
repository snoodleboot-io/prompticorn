"""C++ framework question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class CppTestFrameworkQuestion(ToolChoiceQuestion):
    """C++ framework - core, single-select (PRO-176).

    Backs the ``Framework`` row of the C++ conventions, which used to show a
    value init never asked for.
    """

    question_key = "cpp_test_framework"
    prompt_text = "Which test framework does the C++ code use?"
    prompt_explanation = "The test framework shapes how tests are written, organised and run."
    choices = {
        "GoogleTest": "Google's xUnit-style framework, pairs with Google Mock",
        "Catch2": "Header-friendly framework with BDD-style sections",
        "doctest": "Very fast to compile, Catch2-like syntax",
        "Boost.Test": "Boost's unit test framework",
    }
