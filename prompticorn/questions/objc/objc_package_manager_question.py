"""Objective-C package manager question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class ObjcPackageManagerQuestion(ToolChoiceQuestion):
    """Objective-C package manager - core, single-select (PRO-176).

    Backs the ``Package Manager`` row of the Objective-C conventions, which used to show a
    value init never asked for.
    """

    question_key = "objc_package_manager"
    prompt_text = "Which package manager provides the Objective-C dependencies?"
    prompt_explanation = "The package manager installs and locks the project's dependencies."
    choices = {
        "CocoaPods": "Long-standing dependency manager driven by a Podfile",
        "Swift Package Manager": "Apple's built-in package manager, integrated in Xcode",
        "Carthage": "Decentralised manager that builds frameworks without changing the project",
    }
