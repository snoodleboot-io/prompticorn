"""C++ coverage tool question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class CppCoverageToolQuestion(ToolChoiceQuestion):
    """C++ coverage tool - core, single-select (PRO-176).

    Backs the ``Coverage tool`` row of the C++ conventions, which used to show a
    value init never asked for.
    """

    question_key = "cpp_coverage_tool"
    prompt_text = "Which coverage tool measures the C++ tests?"
    prompt_explanation = "The coverage tool measures which code the tests exercise."
    choices = {
        "gcov + lcov": "GCC's coverage data with lcov HTML reports",
        "gcovr": "Summarises gcov data as text, HTML, Cobertura or JSON",
        "llvm-cov": "Clang source-based coverage",
    }
