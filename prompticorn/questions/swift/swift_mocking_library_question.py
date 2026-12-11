"""Swift mocking question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class SwiftMockingLibraryQuestion(ToolChoiceQuestion):
    """Swift mocking - core, multi-select (PRO-176).

    Backs the ``Mocking`` row of the Swift conventions, which used to show a
    value init never asked for.
    """

    question_key = "swift_mocking_library"
    prompt_text = "Which mocking approach(es) do the Swift tests use?"
    prompt_explanation = (
        "Mocking libraries replace collaborators in unit tests. You can select several."
    )
    choices = {
        "Protocol fakes": "Hand-written fakes behind protocols, no library",
        "Mockingbird": "Generated mocks for protocols and classes",
        "Cuckoo": "Generated mocks with Mockito-like syntax",
        "Mockolo": "Fast generated mocks for protocols",
    }
    default_choices = ("Protocol fakes",)
    multiple = True
