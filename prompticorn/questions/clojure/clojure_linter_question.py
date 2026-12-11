"""Clojure linter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class ClojureLinterQuestion(ToolChoiceQuestion):
    """Clojure linter - core, multi-select (PRO-176).

    Backs the ``Linter`` row of the Clojure conventions, which used to show a
    value init never asked for.
    """

    question_key = "clojure_linter"
    prompt_text = "Which linter(s) does the Clojure code use?"
    prompt_explanation = (
        "Linters catch bugs and style problems before review. You can select several."
    )
    choices = {
        "clj-kondo": "Fast static analyzer and linter, the common default",
        "eastwood": "JVM-based lint tool that loads the code it checks",
        "kibit": "Suggests more idiomatic Clojure",
    }
    default_choices = ("clj-kondo",)
    multiple = True
