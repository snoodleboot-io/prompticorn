"""Internal signal that a rollback must be abandoned (PRO-123)."""

from __future__ import annotations

from prompticorn.regenerate.regeneration_report import RegenerationReport


class RollbackRefused(Exception):  # noqa: N818 - a signal, not an error condition
    """Raised inside the atomic block so the tracked paths are restored.

    Attributes:
        report: Why the regeneration did not land.
    """

    def __init__(self, report: RegenerationReport) -> None:
        self.report = report
        super().__init__("rollback refused")
