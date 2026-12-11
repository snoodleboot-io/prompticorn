"""One slot filled in a unit (PRO-120)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

#: ``source`` when the declared default was used.
DEFAULT_SOURCE = "default"
#: ``source`` when nothing filled it and it rendered empty.
UNFILLED_SOURCE = "unfilled"


@dataclass(frozen=True)
class SlotFillRecord:
    """What a slot rendered as, and who decided that.

    Attributes:
        name: The slot's name.
        value: The raw value, before markdown escaping. None when unfilled.
        source: The layer that supplied the value, ``default`` for the slot's
            declared default, or ``unfilled``.
    """

    name: str
    value: str | None
    source: str

    def to_mapping(self) -> dict[str, Any]:
        return {"name": self.name, "value": self.value, "source": self.source}

    @classmethod
    def from_mapping(cls, mapping: dict[str, Any]) -> SlotFillRecord:
        return cls(name=mapping["name"], value=mapping["value"], source=mapping["source"])
