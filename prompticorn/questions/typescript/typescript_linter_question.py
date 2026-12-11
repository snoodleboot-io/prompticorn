"""TypeScript/JavaScript linter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class TypeScriptLinterQuestion(ToolChoiceQuestion):
    """TypeScript/JavaScript linter - core, multi-select (PRO-176).

    Backs the ``Linter`` row of the TypeScript/JavaScript conventions, which used to show a
    value init never asked for.
    """

    question_key = "typescript_linter"
    # Explicit: the JavaScript pipeline reuses this question, and the
    # ``typescript_`` prefix would not be stripped for it (see spec_key_for).
    config_key = "linter"
    prompt_text = "Which linter(s) does the code use?"
    prompt_explanation = (
        "Linters catch bugs and style problems before review. You can select several."
    )
    choices = {
        "ESLint": "The standard pluggable linter",
        "Biome": "Fast Rust-based linter and formatter",
        "oxlint": "Very fast Rust-based linter, ESLint-compatible rules",
    }
    default_choices = ("ESLint",)
    multiple = True
