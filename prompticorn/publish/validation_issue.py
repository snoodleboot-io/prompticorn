"""One finding from ``artifact validate``."""

from __future__ import annotations

from dataclasses import dataclass

from prompticorn.publish.severity import Severity


@dataclass(frozen=True)
class ValidationIssue:
    """A single problem, addressed to the person fixing it.

    Attributes:
        severity: Whether it blocks publishing.
        code: Stable machine-readable category (``bad-schema``,
            ``unknown-unit-kind``, ``unresolved-patch-target``,
            ``incompatible-requires``, ``incompatible-ir``, ``slot-mismatch``,
            ``invalid-unit``).
        message: What is wrong and what to do about it.
        location: The file or unit it concerns.
    """

    severity: Severity
    code: str
    message: str
    location: str

    def render(self) -> str:
        return f"{self.severity.value}: [{self.code}] {self.location}: {self.message}"
