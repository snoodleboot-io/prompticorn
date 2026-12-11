"""Objective-C linter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class ObjcLinterQuestion(ToolChoiceQuestion):
    """Objective-C linter - core, multi-select (PRO-176).

    Backs the ``Linter`` row of the Objective-C conventions, which used to show a
    value init never asked for.
    """

    question_key = "objc_linter"
    prompt_text = "Which static analysis tool(s) does the Objective-C code use?"
    prompt_explanation = (
        "Linters catch bugs and style problems before review. You can select several."
    )
    choices = {
        "clang-tidy": "Clang-based linter with configurable checks",
        "OCLint": "Static analyzer for code smells in C, C++ and Objective-C",
    }
    default_choices = ("clang-tidy",)
    multiple = True
