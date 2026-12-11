"""Haskell formatter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class HaskellFormatterQuestion(ToolChoiceQuestion):
    """Haskell formatter - core, single-select (PRO-176).

    Backs the ``Formatter`` row of the Haskell conventions, which used to show a
    value init never asked for.
    """

    question_key = "haskell_formatter"
    prompt_text = "Which formatter does the Haskell code use?"
    prompt_explanation = "The formatter fixes code layout so reviews focus on behaviour."
    choices = {
        "Ormolu": "Opinionated formatter with a single style",
        "Fourmolu": "Ormolu fork with configurable style",
        "stylish-haskell": "Formats imports, pragmas and alignment",
    }
