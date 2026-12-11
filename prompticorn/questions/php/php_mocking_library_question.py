"""PHP mocking question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class PhpMockingLibraryQuestion(ToolChoiceQuestion):
    """PHP mocking - core, multi-select (PRO-176).

    Backs the ``Mocking`` row of the PHP conventions, which used to show a
    value init never asked for.
    """

    question_key = "php_mocking_library"
    prompt_text = "Which mocking library(ies) do the PHP tests use?"
    prompt_explanation = (
        "Mocking libraries replace collaborators in unit tests. You can select several."
    )
    choices = {
        "PHPUnit mocks": "PHPUnit's built-in test doubles",
        "Mockery": "Expressive mock object framework",
        "Prophecy": "Opinionated object-prophecy mocking",
    }
    default_choices = ("PHPUnit mocks",)
    multiple = True
