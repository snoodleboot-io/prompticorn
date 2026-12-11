"""PHP linter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class PhpLinterQuestion(ToolChoiceQuestion):
    """PHP linter - core, multi-select (PRO-176).

    Backs the ``Linter`` row of the PHP conventions, which used to show a
    value init never asked for.
    """

    question_key = "php_linter"
    prompt_text = "Which static analysis tool(s) does the PHP code use?"
    prompt_explanation = (
        "Linters catch bugs and style problems before review. You can select several."
    )
    choices = {
        "PHPStan": "Static analyzer with strictness levels",
        "Psalm": "Static analyzer with type inference and taint analysis",
        "PHP_CodeSniffer": "Coding-standard checks (PSR-12 and others)",
        "PHPMD": "PHP Mess Detector - complexity and design smells",
    }
    default_choices = ("PHPStan",)
    multiple = True
