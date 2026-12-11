"""How one unit was resolved (PRO-120)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from prompticorn.trace.layer_digest import LayerDigest
from prompticorn.trace.patch_record import PatchRecord
from prompticorn.trace.slot_fill_record import SlotFillRecord


@dataclass(frozen=True)
class UnitTrace:
    """The full account of one unit's resolution.

    Attributes:
        unit: Rendered unit id, e.g. ``agent/code``.
        kind: The unit's kind, e.g. ``agent``.
        version: The version stamped for it; matches provenance.
        winner: The layer that supplied the unit, and its digest.
        shadowed: Layers that carry the unit but lost, in precedence order.
        patches: Every patch applied, in application order.
        slots: Every slot fill, sorted by slot name.
    """

    unit: str
    kind: str
    version: str
    winner: LayerDigest
    shadowed: tuple[LayerDigest, ...]
    patches: tuple[PatchRecord, ...]
    slots: tuple[SlotFillRecord, ...]

    def to_mapping(self) -> dict[str, Any]:
        return {
            "unit": self.unit,
            "kind": self.kind,
            "version": self.version,
            "winner": self.winner.to_mapping(),
            "shadowed": [item.to_mapping() for item in self.shadowed],
            "patches": [item.to_mapping() for item in self.patches],
            "slots": [item.to_mapping() for item in self.slots],
        }

    @classmethod
    def from_mapping(cls, mapping: dict[str, Any]) -> UnitTrace:
        return cls(
            unit=mapping["unit"],
            kind=mapping["kind"],
            version=mapping["version"],
            winner=LayerDigest.from_mapping(mapping["winner"]),
            shadowed=tuple(LayerDigest.from_mapping(item) for item in mapping["shadowed"]),
            patches=tuple(PatchRecord.from_mapping(item) for item in mapping["patches"]),
            slots=tuple(SlotFillRecord.from_mapping(item) for item in mapping["slots"]),
        )
