"""Language-agnostic coverage-targets question (PRO-176).

Every language convention that renders a Coverage Targets block asks this, so
the targets shown are ones the user picked rather than a silent seed. Python
subclasses it only to name its own coverage tooling in the explanation.
"""

from prompticorn.coverage_presets import COVERAGE_PRESETS, coverage_preset
from prompticorn.questions.base.question import Question


class CoverageTargetsQuestion(Question):
    """Coverage targets, chosen as a preset and stored as a targets dict.

    The answer is a preset name (``standard`` / ``strict`` / ``minimal``) that
    ``get_value`` resolves to the targets dict the conventions render. The
    preset table is shared with the render context (PRO-181), which resolves a
    preset name left in a hand-written config the same way.
    """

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
The conventions list these targets so agents and CI hold tests to them."""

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

    def get_value(self, option: str) -> dict[str, int] | None:
        """Resolve a preset name to its coverage targets.

        Args:
            option: The selected preset name.

        Returns:
            The targets dict, or None when ``option`` is not a known preset.
        """
        return coverage_preset(option) if isinstance(option, str) else None
