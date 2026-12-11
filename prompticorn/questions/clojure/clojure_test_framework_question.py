"""Clojure framework question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class ClojureTestFrameworkQuestion(ToolChoiceQuestion):
    """Clojure framework - core, single-select (PRO-176).

    Backs the ``Framework`` row of the Clojure conventions, which used to show a
    value init never asked for.
    """

    question_key = "clojure_test_framework"
    prompt_text = "Which test framework does the Clojure code use?"
    prompt_explanation = "The test framework shapes how tests are written, organised and run."
    choices = {
        "clojure.test": "The test library that ships with Clojure",
        "Kaocha": "Full-featured test runner for clojure.test and more",
        "Midje": "Fact-based testing with prerequisites (mocking)",
    }
