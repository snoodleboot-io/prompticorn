"""Swift formatter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class SwiftFormatterQuestion(ToolChoiceQuestion):
    """Swift formatter - core, single-select (PRO-176).

    Backs the ``Formatter`` row of the Swift conventions, which used to show a
    value init never asked for.
    """

    question_key = "swift_formatter"
    prompt_text = "Which formatter does the Swift code use?"
    prompt_explanation = "The formatter fixes code layout so reviews focus on behaviour."
    choices = {
        "SwiftFormat": "Nick Lockwood's configurable formatter",
        "swift-format": "Apple's formatter, bundled with recent toolchains",
    }
