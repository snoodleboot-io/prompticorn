"""Lua linter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class LuaLinterQuestion(ToolChoiceQuestion):
    """Lua linter - core, multi-select (PRO-176).

    Backs the ``Linter`` row of the Lua conventions, which used to show a
    value init never asked for.
    """

    question_key = "lua_linter"
    prompt_text = "Which linter(s) does the Lua code use?"
    prompt_explanation = (
        "Linters catch bugs and style problems before review. You can select several."
    )
    choices = {
        "luacheck": "The classic Lua linter and static analyzer",
        "selene": "Modern Rust-based linter with standard-library definitions",
    }
    default_choices = ("luacheck",)
    multiple = True
