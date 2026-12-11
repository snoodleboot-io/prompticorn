"""C# formatter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class CSharpFormatterQuestion(ToolChoiceQuestion):
    """C# formatter - core, single-select (PRO-176).

    Backs the ``Formatter`` row of the C# conventions, which used to show a
    value init never asked for.
    """

    question_key = "csharp_formatter"
    prompt_text = "Which formatter does the C# code use?"
    prompt_explanation = "The formatter fixes code layout so reviews focus on behaviour."
    choices = {
        "dotnet format": "The .NET SDK formatter, driven by .editorconfig",
        "CSharpier": "Opinionated formatter in the style of Prettier",
        "ReSharper CLI": "JetBrains' command-line cleanup tool",
    }
