"""C# mocking library question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class CSharpMockingLibraryQuestion(ToolChoiceQuestion):
    """C# mocking library - core, multi-select (PRO-176).

    Backs the ``Mocking library`` row of the C# conventions, which used to show a
    value init never asked for.
    """

    question_key = "csharp_mocking_library"
    prompt_text = "Which mocking library(ies) do the C# tests use?"
    prompt_explanation = (
        "Mocking libraries replace collaborators in unit tests. You can select several."
    )
    choices = {
        "Moq": "The most widely used .NET mocking library",
        "NSubstitute": "Concise, readable substitute syntax",
        "FakeItEasy": "Fakes with a fluent, discoverable API",
    }
    default_choices = ("Moq",)
    multiple = True
