"""One patch applied to a unit (PRO-120)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PatchRecord:
    """A patch, as it was applied.

    Attributes:
        order: 1-based position in the order patches were applied.
        layer: The layer whose ``patches.yaml`` declared it. This is the
            patch's source; the patch applies to units that layer may not own.
        index: Position within that layer's document.
        operation: ``append``, ``prepend`` or ``replace_section``.
        units: The glob the patch targets.
        heading: The anchor heading for ``replace_section``, else None.
        content: The text the patch inserts.
    """

    order: int
    layer: str
    index: int
    operation: str
    units: str
    heading: str | None
    content: str

    def to_mapping(self) -> dict[str, Any]:
        return {
            "order": self.order,
            "layer": self.layer,
            "index": self.index,
            "operation": self.operation,
            "units": self.units,
            "heading": self.heading,
            "content": self.content,
        }

    @classmethod
    def from_mapping(cls, mapping: dict[str, Any]) -> PatchRecord:
        return cls(
            order=mapping["order"],
            layer=mapping["layer"],
            index=mapping["index"],
            operation=mapping["operation"],
            units=mapping["units"],
            heading=mapping["heading"],
            content=mapping["content"],
        )
