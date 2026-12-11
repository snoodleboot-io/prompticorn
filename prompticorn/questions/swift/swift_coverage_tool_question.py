"""Swift coverage tool question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class SwiftCoverageToolQuestion(ToolChoiceQuestion):
    """Swift coverage tool - core, single-select (PRO-176).

    Backs the ``Coverage tool`` row of the Swift conventions, which used to show a
    value init never asked for.
    """

    question_key = "swift_coverage_tool"
    prompt_text = "Which coverage tool measures the Swift tests?"
    prompt_explanation = "The coverage tool measures which code the tests exercise."
    choices = {
        "Xcode coverage": "Coverage from Xcode or swift test --enable-code-coverage (llvm-cov)",
        "Slather": "Generates Cobertura/HTML reports from Xcode coverage for CI",
    }
