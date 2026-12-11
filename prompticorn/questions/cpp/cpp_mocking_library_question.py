"""C++ mocking question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class CppMockingLibraryQuestion(ToolChoiceQuestion):
    """C++ mocking - core, multi-select (PRO-176).

    Backs the ``Mocking`` row of the C++ conventions, which used to show a
    value init never asked for.
    """

    question_key = "cpp_mocking_library"
    prompt_text = "Which mocking library(ies) do the C++ tests use?"
    prompt_explanation = (
        "Mocking libraries replace collaborators in unit tests. You can select several."
    )
    choices = {
        "Google Mock": "Mocking framework bundled with GoogleTest",
        "Trompeloeil": "Header-only mocking for modern C++ (any test framework)",
        "FakeIt": "Header-only mocking for interfaces, no macros per method",
    }
    default_choices = ("Google Mock",)
    multiple = True
