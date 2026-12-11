"""Declarative base for init questions that pick a language's tooling (PRO-176).

Most tooling questions (linter, formatter, test framework, mocking library,
coverage tool, ...) differ only in their text and their option table. Declaring
those as class attributes keeps each per-language question to its data while
still presenting the full ``Question`` interface the pipelines and UI expect.
"""

from prompticorn.questions.base.question import Question


class ToolChoiceQuestion(Question):
    """A ``Question`` whose text and options are declared as class attributes.

    Subclasses set:

    * ``question_key``: the question key. ``spec_key_for`` strips the
      ``<language>_`` prefix, so ``elixir_linter`` is stored as ``linter``.
    * ``prompt_text`` and ``prompt_explanation``: what is asked and why.
    * ``choices``: option -> explanation, in display order.
    * ``default_choices``: the options preselected (the first is also the
      single-select default). Defaults to the first option.
    * ``multiple``: whether several options may be selected.
    * ``config_key`` (optional): an explicit spec key, for a question shared by
      several languages (see ``spec_key_for``).

    Example:
        class LuaLinterQuestion(ToolChoiceQuestion):
            question_key = "lua_linter"
            prompt_text = "Which linter(s) does the Lua code use?"
            prompt_explanation = "Linters catch bugs and style issues."
            choices = {"luacheck": "Classic linter", "selene": "Modern linter"}
            multiple = True
    """

    question_key: str = ""
    prompt_text: str = ""
    prompt_explanation: str = ""
    choices: dict[str, str] = {}
    default_choices: tuple[str, ...] = ()
    multiple: bool = False

    @property
    def key(self) -> str:
        """The question key, from ``question_key``."""
        return self.question_key

    @property
    def question_text(self) -> str:
        """The question shown to the user, from ``prompt_text``."""
        return self.prompt_text

    @property
    def explanation(self) -> str:
        """Why the question is asked, from ``prompt_explanation``."""
        return self.prompt_explanation

    @property
    def options(self) -> list[str]:
        """The options, in the order ``choices`` declares them."""
        return list(self.choices)

    @property
    def option_explanations(self) -> dict[str, str]:
        """Explanation for each option, from ``choices``."""
        return dict(self.choices)

    @property
    def default(self) -> str:
        """The first of ``default_choices``, else the first option."""
        if self.default_choices:
            return self.default_choices[0]
        return super().default

    @property
    def default_indices(self) -> set[int]:
        """Indices of ``default_choices``, else the first option."""
        if not self.default_choices:
            return super().default_indices
        options = self.options
        return {options.index(choice) for choice in self.default_choices if choice in options}

    @property
    def allow_multiple(self) -> bool:
        """Whether several options may be selected, from ``multiple``."""
        return self.multiple
