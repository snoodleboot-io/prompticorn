"""C formatter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class CFormatterQuestion(ToolChoiceQuestion):
    """C formatter - core, single-select (PRO-176).

    Backs the ``Formatter`` row of the C conventions, which used to show a
    value init never asked for.
    """

    question_key = "c_formatter"
    prompt_text = "Which formatter does the C code use?"
    prompt_explanation = "The formatter fixes code layout so reviews focus on behaviour."
    choices = {
        "clang-format": "Clang's formatter, configured with a .clang-format file",
        "astyle": "Artistic Style - long-standing formatter for C-family languages",
        "GNU indent": "Classic GNU formatter for C sources",
    }
