"""C linter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class CLinterQuestion(ToolChoiceQuestion):
    """C linter - core, multi-select (PRO-176).

    Backs the ``Linter`` row of the C conventions, which used to show a
    value init never asked for.
    """

    question_key = "c_linter"
    prompt_text = "Which static analysis tool(s) does the C code use?"
    prompt_explanation = (
        "Linters catch bugs and style problems before review. You can select several."
    )
    choices = {
        "clang-tidy": "Clang-based linter with a large, configurable check set",
        "cppcheck": "Standalone static analyzer focused on real bugs, few false positives",
        "Clang Static Analyzer": "Path-sensitive analysis via scan-build",
    }
    default_choices = ("clang-tidy",)
    multiple = True
