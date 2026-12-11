"""Clojure formatter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class ClojureFormatterQuestion(ToolChoiceQuestion):
    """Clojure formatter - core, single-select (PRO-176).

    Backs the ``Formatter`` row of the Clojure conventions, which used to show a
    value init never asked for.
    """

    question_key = "clojure_formatter"
    prompt_text = "Which formatter does the Clojure code use?"
    prompt_explanation = "The formatter fixes code layout so reviews focus on behaviour."
    choices = {
        "cljfmt": "Formatter following the Clojure style guide",
        "zprint": "Highly configurable pretty-printer and formatter",
        "cljstyle": "cljfmt fork with namespace-form formatting",
    }
