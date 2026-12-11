"""C# coverage tool question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class CSharpCoverageToolQuestion(ToolChoiceQuestion):
    """C# coverage tool - core, single-select (PRO-176).

    Backs the ``Coverage tool`` row of the C# conventions, which used to show a
    value init never asked for.
    """

    question_key = "csharp_coverage_tool"
    prompt_text = "Which coverage tool measures the C# tests?"
    prompt_explanation = "The coverage tool measures which code the tests exercise."
    choices = {
        "Coverlet": "Cross-platform coverage collector used by dotnet test",
        "dotnet-coverage": "Microsoft's coverage tool for .NET",
        "AltCover": "Instrumenting coverage tool with OpenCover/LCov output",
    }
