"""R formatter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class RFormatterQuestion(ToolChoiceQuestion):
    """R formatter - core, single-select (PRO-176).

    Backs the ``Formatter`` row of the R conventions, which used to show a
    value init never asked for.
    """

    question_key = "r_formatter"
    prompt_text = "Which formatter does the R code use?"
    prompt_explanation = "The formatter fixes code layout so reviews focus on behaviour."
    choices = {
        "styler": "Formats to the tidyverse style guide",
        "formatR": "Older formatter that tidies R source",
    }
