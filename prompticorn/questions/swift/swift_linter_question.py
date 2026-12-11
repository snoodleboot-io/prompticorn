"""Swift linter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class SwiftLinterQuestion(ToolChoiceQuestion):
    """Swift linter - core, multi-select (PRO-176).

    Backs the ``Linter`` row of the Swift conventions, which used to show a
    value init never asked for.
    """

    question_key = "swift_linter"
    prompt_text = "Which linter(s) does the Swift code use?"
    prompt_explanation = (
        "Linters catch bugs and style problems before review. You can select several."
    )
    choices = {
        "SwiftLint": "The common Swift style and convention linter",
        "swift-format": "Apple's swift-format in lint mode",
    }
    default_choices = ("SwiftLint",)
    multiple = True
