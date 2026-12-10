# Shell linter question

from prompticorn.questions.base.question import Question


class ShellLinterQuestion(Question):
    """Question handler for shell linter."""

    @property
    def key(self) -> str:
        return "shell_linter"

    @property
    def question_text(self) -> str:
        return "What linter do you want to use for shell scripts?"

    @property
    def explanation(self) -> str:
        return """Shell linters catch bugs and enforce best practices.

- ShellCheck is the industry standard for shell script analysis
- It catches common mistakes and security issues
- Highly recommended for all shell scripting"""

    @property
    def options(self) -> list[str]:
        """Available options.

        shfmt is a formatter, not a linter, so it is not offered here (PRO-187).
        """
        return ["shellcheck", "bashate"]

    @property
    def default(self) -> str:
        """Default selection."""
        return "shellcheck"

    config_key = "linter"
