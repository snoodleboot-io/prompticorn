"""Objective-C mocking question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class ObjcMockingLibraryQuestion(ToolChoiceQuestion):
    """Objective-C mocking - core, multi-select (PRO-176).

    Backs the ``Mocking`` row of the Objective-C conventions, which used to show a
    value init never asked for.
    """

    question_key = "objc_mocking_library"
    prompt_text = "Which mocking library(ies) do the Objective-C tests use?"
    prompt_explanation = (
        "Mocking libraries replace collaborators in unit tests. You can select several."
    )
    choices = {
        "OCMock": "The standard Objective-C mocking library",
        "OCMockito": "Mockito-style mocking for Objective-C",
    }
    default_choices = ("OCMock",)
    multiple = True
