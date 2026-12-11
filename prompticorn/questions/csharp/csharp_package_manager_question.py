"""C# package manager question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class CSharpPackageManagerQuestion(ToolChoiceQuestion):
    """C# package manager - core, single-select (PRO-176).

    Backs the ``Package Manager`` row of the C# conventions, which used to show a
    value init never asked for.
    """

    question_key = "csharp_package_manager"
    prompt_text = "Which package manager provides the C# dependencies?"
    prompt_explanation = "The package manager installs and locks the project's dependencies."
    choices = {
        "NuGet": "The standard .NET package manager (dotnet add package)",
        "Paket": "Alternative manager with a lock file and transitive control",
    }
