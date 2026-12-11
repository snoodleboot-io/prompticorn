"""How serious a validation finding is."""

from __future__ import annotations

from enum import Enum


class Severity(Enum):
    """``ERROR`` blocks publishing; ``WARNING`` is reported only."""

    ERROR = "error"
    WARNING = "warning"
