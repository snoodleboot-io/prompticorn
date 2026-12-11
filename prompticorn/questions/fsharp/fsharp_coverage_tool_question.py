"""F# coverage tool question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class FSharpCoverageToolQuestion(ToolChoiceQuestion):
    """F# coverage tool - core, single-select (PRO-176).

    Backs the ``Coverage tool`` row of the F# conventions, which used to show a
    value init never asked for.
    """

    question_key = "fsharp_coverage_tool"
    prompt_text = "Which coverage tool measures the F# tests?"
    prompt_explanation = "The coverage tool measures which code the tests exercise."
    choices = {
        "Coverlet": "Cross-platform coverage collector used by dotnet test",
        "AltCover": "Instrumenting coverage tool with good F# support",
    }
