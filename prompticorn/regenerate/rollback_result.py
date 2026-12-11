"""What a rollback did (PRO-123)."""

from __future__ import annotations

from dataclasses import dataclass

from prompticorn.regenerate.regeneration_report import RegenerationReport


@dataclass(frozen=True)
class RollbackResult:
    """The outcome of a rollback attempt.

    Attributes:
        report: The regeneration that was run from the previous lock.
        rolled_back: Whether the previous lock is now the current one. False
            means nothing changed.
    """

    report: RegenerationReport
    rolled_back: bool
