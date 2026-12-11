"""Ruby formatter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class RubyFormatterQuestion(ToolChoiceQuestion):
    """Ruby formatter - core, single-select (PRO-176).

    Backs the ``Formatter`` row of the Ruby conventions, which used to show a
    value init never asked for.
    """

    question_key = "ruby_formatter"
    prompt_text = "Which formatter does the Ruby code use?"
    prompt_explanation = "The formatter fixes code layout so reviews focus on behaviour."
    choices = {
        "RuboCop": "RuboCop's autocorrect (rubocop -a)",
        "Standard": "Zero-config style built on RuboCop",
        "Syntax Tree": "Prettier-style formatter for Ruby",
        "Rufo": "Fast, opinionated formatter",
    }
