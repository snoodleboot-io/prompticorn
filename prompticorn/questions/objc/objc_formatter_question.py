"""Objective-C formatter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class ObjcFormatterQuestion(ToolChoiceQuestion):
    """Objective-C formatter - core, single-select (PRO-176).

    Backs the ``Formatter`` row of the Objective-C conventions, which used to show a
    value init never asked for.
    """

    question_key = "objc_formatter"
    prompt_text = "Which formatter does the Objective-C code use?"
    prompt_explanation = "The formatter fixes code layout so reviews focus on behaviour."
    choices = {
        "clang-format": "Clang's formatter, configured with a .clang-format file",
        "Uncrustify": "Highly configurable formatter for C-family languages",
    }
