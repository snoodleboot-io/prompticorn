"""Scala mocking question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class ScalaMockingLibraryQuestion(ToolChoiceQuestion):
    """Scala mocking - core, multi-select (PRO-176).

    Backs the ``Mocking`` row of the Scala conventions, which used to show a
    value init never asked for.
    """

    question_key = "scala_mocking_library"
    prompt_text = "Which mocking library(ies) do the Scala tests use?"
    prompt_explanation = (
        "Mocking libraries replace collaborators in unit tests. You can select several."
    )
    choices = {
        "ScalaMock": "Native Scala mocking",
        "Mockito Scala": "Mockito with Scala-friendly syntax",
    }
    default_choices = ("ScalaMock",)
    multiple = True
