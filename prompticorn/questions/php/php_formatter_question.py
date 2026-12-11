"""PHP formatter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class PhpFormatterQuestion(ToolChoiceQuestion):
    """PHP formatter - core, single-select (PRO-176).

    Backs the ``Formatter`` row of the PHP conventions, which used to show a
    value init never asked for.
    """

    question_key = "php_formatter"
    prompt_text = "Which formatter does the PHP code use?"
    prompt_explanation = "The formatter fixes code layout so reviews focus on behaviour."
    choices = {
        "PHP-CS-Fixer": "Fixes code to PSR-12 or a custom rule set",
        "Laravel Pint": "Zero-config formatter built on PHP-CS-Fixer",
        "phpcbf": "PHP_CodeSniffer's automatic fixer",
    }
