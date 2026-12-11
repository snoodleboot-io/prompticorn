"""R mocking question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class RMockingLibraryQuestion(ToolChoiceQuestion):
    """R mocking - core, multi-select (PRO-176).

    Backs the ``Mocking`` row of the R conventions, which used to show a
    value init never asked for.
    """

    question_key = "r_mocking_library"
    prompt_text = "Which mocking approach(es) do the R tests use?"
    prompt_explanation = (
        "Mocking libraries replace collaborators in unit tests. You can select several."
    )
    choices = {
        "testthat mocking": "testthat's local_mocked_bindings() / with_mocked_bindings()",
        "mockery": "Stubs and mock objects for any test framework",
        "mockr": "Scoped function mocking",
    }
    default_choices = ("testthat mocking",)
    multiple = True
