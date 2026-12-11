"""C++ linter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class CppLinterQuestion(ToolChoiceQuestion):
    """C++ linter - core, multi-select (PRO-176).

    Backs the ``Linter`` row of the C++ conventions, which used to show a
    value init never asked for.
    """

    question_key = "cpp_linter"
    prompt_text = "Which static analysis tool(s) does the C++ code use?"
    prompt_explanation = (
        "Linters catch bugs and style problems before review. You can select several."
    )
    choices = {
        "clang-tidy": "Clang-based linter with modernize, bugprone and core-guidelines checks",
        "cppcheck": "Standalone static analyzer focused on real bugs, few false positives",
        "cpplint": "Google C++ style checker",
    }
    default_choices = ("clang-tidy",)
    multiple = True
