# Python coverage targets question

from prompticorn.coverage_presets import COVERAGE_PRESETS, coverage_preset
from prompticorn.questions.base.question import Question


class PythonCoverageTargetsQuestion(Question):
    """Question for Python code coverage targets."""

    # The preset table is shared with the render context (PRO-181), which must
    # resolve a preset name left in a hand-written config the same way.
    _coverage_presets = COVERAGE_PRESETS

    @property
    def key(self) -> str:
        return "coverage"

    @property
    def question_text(self) -> str:
        return "What code coverage targets do you want to enforce?"

    @property
    def explanation(self) -> str:
        return """Coverage targets define the minimum acceptable test coverage for your project.
Higher coverage ensures better code quality but requires more test effort.
These targets are used by pytest-cov and enforced in CI/CD pipelines."""

    @property
    def options(self) -> list[str]:
        return list(self._coverage_presets.keys())

    @property
    def option_explanations(self) -> dict[str, str]:
        return {
            "standard": "General projects: 80% line, 70% branch, 90% function, 85% statement, 80% mutation, 60% path (recommended)",
            "strict": "Production libraries: 90% line, 80% branch, 95% function, 90% statement, 85% mutation, 70% path",
            "minimal": "Prototypes/legacy: 70% line, 60% branch, 80% function, 75% statement, 70% mutation, 50% path",
        }

    @property
    def default(self) -> str:
        return "standard"

    def explain_option(self, option: str) -> str:
        """Get explanation for a specific option."""
        return self.option_explanations.get(option, "")

    def get_value(self, option: str) -> dict[str, int] | None:
        """
        Get the coverage targets for a given option.
        Returns a dict with coverage targets.
        """
        return coverage_preset(option) if isinstance(option, str) else None
