# Python coverage targets question

from prompticorn.questions.testing.coverage_targets_question import CoverageTargetsQuestion


class PythonCoverageTargetsQuestion(CoverageTargetsQuestion):
    """Question for Python code coverage targets.

    The shared ``CoverageTargetsQuestion`` (PRO-176), with an explanation that
    names Python's coverage tooling.
    """

    @property
    def explanation(self) -> str:
        return """Coverage targets define the minimum acceptable test coverage for your project.
Higher coverage ensures better code quality but requires more test effort.
These targets are used by pytest-cov and enforced in CI/CD pipelines."""
