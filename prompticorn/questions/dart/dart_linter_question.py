"""Dart linter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class DartLinterQuestion(ToolChoiceQuestion):
    """Dart linter - core, multi-select (PRO-176).

    Backs the ``Linter`` row of the Dart conventions, which used to show a
    value init never asked for.
    """

    question_key = "dart_linter"
    prompt_text = "Which lint rule set(s) does dart analyze apply?"
    prompt_explanation = (
        "Linters catch bugs and style problems before review. You can select several."
    )
    choices = {
        "lints": "The Dart team's recommended rules (package:lints)",
        "flutter_lints": "The Flutter team's recommended rules",
        "very_good_analysis": "Stricter rule set from Very Good Ventures",
        "DCM": "Dart Code Metrics - extra rules and metrics",
    }
    default_choices = ("lints",)
    multiple = True
