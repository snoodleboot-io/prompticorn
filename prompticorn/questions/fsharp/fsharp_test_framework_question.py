"""F# framework question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class FSharpTestFrameworkQuestion(ToolChoiceQuestion):
    """F# framework - core, single-select (PRO-176).

    Backs the ``Framework`` row of the F# conventions, which used to show a
    value init never asked for.
    """

    question_key = "fsharp_test_framework"
    prompt_text = "Which test framework does the F# code use?"
    prompt_explanation = "The test framework shapes how tests are written, organised and run."
    choices = {
        "Expecto": "F#-first test library where tests are values",
        "xUnit": ".NET xUnit-style framework, works well with FsUnit",
        "NUnit": "Long-standing .NET framework with attributes",
    }
