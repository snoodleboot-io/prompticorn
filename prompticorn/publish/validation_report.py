"""The result of validating an artifact."""

from __future__ import annotations

from dataclasses import dataclass

from prompticorn.publish.severity import Severity
from prompticorn.publish.validation_issue import ValidationIssue


@dataclass(frozen=True)
class ValidationReport:
    """Every finding, in the order found."""

    issues: tuple[ValidationIssue, ...] = ()

    @property
    def errors(self) -> tuple[ValidationIssue, ...]:
        return tuple(i for i in self.issues if i.severity is Severity.ERROR)

    @property
    def warnings(self) -> tuple[ValidationIssue, ...]:
        return tuple(i for i in self.issues if i.severity is Severity.WARNING)

    @property
    def ok(self) -> bool:
        return not self.errors

    def codes(self) -> set[str]:
        return {i.code for i in self.issues}

    def render(self) -> str:
        return "\n".join(i.render() for i in self.issues)
