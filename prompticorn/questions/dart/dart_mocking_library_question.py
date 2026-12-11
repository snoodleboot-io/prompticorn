"""Dart mocking question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class DartMockingLibraryQuestion(ToolChoiceQuestion):
    """Dart mocking - core, multi-select (PRO-176).

    Backs the ``Mocking`` row of the Dart conventions, which used to show a
    value init never asked for.
    """

    question_key = "dart_mocking_library"
    prompt_text = "Which mocking library(ies) do the Dart tests use?"
    prompt_explanation = (
        "Mocking libraries replace collaborators in unit tests. You can select several."
    )
    choices = {
        "mockito": "Code-generated mocks via build_runner",
        "mocktail": "Mocks without code generation, null-safety friendly",
    }
    default_choices = ("mocktail",)
    multiple = True
