"""What an applied upgrade did (PRO-122)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class UpgradeResult:
    """The outcome of applying an upgrade.

    Attributes:
        actions: What the builder reported writing.
        lock_changed: Whether the lock's bytes changed.
    """

    actions: tuple[str, ...] = ()
    lock_changed: bool = False
