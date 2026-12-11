"""TypeScript/JavaScript formatter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class TypeScriptFormatterQuestion(ToolChoiceQuestion):
    """TypeScript/JavaScript formatter - core, single-select (PRO-176).

    Backs the ``Formatter`` row of the TypeScript/JavaScript conventions, which used to show a
    value init never asked for.
    """

    question_key = "typescript_formatter"
    # Explicit: the JavaScript pipeline reuses this question, and the
    # ``typescript_`` prefix would not be stripped for it (see spec_key_for).
    config_key = "formatter"
    prompt_text = "Which formatter does the code use?"
    prompt_explanation = "The formatter fixes code layout so reviews focus on behaviour."
    choices = {
        "Prettier": "The most widely used opinionated formatter",
        "Biome": "Fast Rust-based formatter, Prettier-compatible",
        "dprint": "Pluggable Rust-based formatter",
    }
