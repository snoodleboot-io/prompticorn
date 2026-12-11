"""Objective-C coverage tool question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class ObjcCoverageToolQuestion(ToolChoiceQuestion):
    """Objective-C coverage tool - core, single-select (PRO-176).

    Backs the ``Coverage tool`` row of the Objective-C conventions, which used to show a
    value init never asked for.
    """

    question_key = "objc_coverage_tool"
    prompt_text = "Which coverage tool measures the Objective-C tests?"
    prompt_explanation = "The coverage tool measures which code the tests exercise."
    choices = {
        "Xcode coverage": "Coverage collected by Xcode / xcodebuild (llvm-cov)",
        "Slather": "Generates Cobertura/HTML reports from Xcode coverage for CI",
    }
