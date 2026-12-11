"""Haskell framework question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class HaskellTestFrameworkQuestion(ToolChoiceQuestion):
    """Haskell framework - core, single-select (PRO-176).

    Backs the ``Framework`` row of the Haskell conventions, which used to show a
    value init never asked for.
    """

    question_key = "haskell_test_framework"
    prompt_text = "Which test framework does the Haskell code use?"
    prompt_explanation = "The test framework shapes how tests are written, organised and run."
    choices = {
        "Hspec": "BDD-style specs with automatic discovery",
        "Tasty": "Composable test tree that mixes HUnit, QuickCheck and more",
        "HUnit": "Classic xUnit-style unit tests",
    }
