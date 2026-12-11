"""Lua formatter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class LuaFormatterQuestion(ToolChoiceQuestion):
    """Lua formatter - core, single-select (PRO-176).

    Backs the ``Formatter`` row of the Lua conventions, which used to show a
    value init never asked for.
    """

    question_key = "lua_formatter"
    prompt_text = "Which formatter does the Lua code use?"
    prompt_explanation = "The formatter fixes code layout so reviews focus on behaviour."
    choices = {
        "StyLua": "Opinionated Rust-based formatter, the common choice",
        "LuaFormatter": "Configurable formatter (lua-format)",
    }
