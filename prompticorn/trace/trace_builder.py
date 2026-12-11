"""Derive a :class:`ResolutionTrace` from a resolver (PRO-120).

Built from the resolver's own answers (winner, patch set, slot schema) rather
than by instrumenting ``read``. That keeps the trace a pure function of the
stack, so it cannot disagree with the lock or provenance, and it adds nothing
to the resolution hot path.
"""

from __future__ import annotations

from dataclasses import dataclass

from prompticorn.content import slots
from prompticorn.content.content_resolver import ContentResolver
from prompticorn.content.content_unit import ContentUnit
from prompticorn.content.unit_id import UnitId
from prompticorn.content.unit_kind import UnitKind
from prompticorn.provenance.unit_origins import UnitOrigins
from prompticorn.trace.layer_digest import LayerDigest
from prompticorn.trace.patch_record import PatchRecord
from prompticorn.trace.resolution_trace import ResolutionTrace
from prompticorn.trace.slot_fill_record import DEFAULT_SOURCE, UNFILLED_SOURCE, SlotFillRecord
from prompticorn.trace.unit_trace import UnitTrace


@dataclass(frozen=True)
class TraceBuilder:
    """Builds traces for every unit a resolver can serve.

    Attributes:
        resolver: The stack to trace.
        bundled_version: Version to report for bundled units.
        schema: Declared slots. Loaded from the installed stack when omitted.
        values: Slot values. Loaded from the installed stack when omitted.
    """

    resolver: ContentResolver
    bundled_version: str
    schema: slots.SlotSchema | None = None
    values: slots.SlotValues | None = None

    def build(self) -> ResolutionTrace:
        """A trace for every unit, keyed by rendered id."""
        schema = self.schema if self.schema is not None else slots.SlotSchema.load()
        values = self.values if self.values is not None else slots.SlotValues.load()
        origins = UnitOrigins.from_resolver(self.resolver, self.bundled_version)
        traces = {
            unit.id.render(): self._trace_unit(unit, origins, schema, values)
            for unit in self.resolver.units()
        }
        return ResolutionTrace(units=traces)

    def trace_unit(self, unit_id: UnitId) -> UnitTrace | None:
        """The trace for one unit, or None when no layer carries it.

        Answers a single question without tracing the whole stack, so
        ``prompticorn why`` costs one unit's reads rather than every unit's.
        """
        unit = next((item for item in self.resolver.units() if item.id == unit_id), None)
        if unit is None:
            return None
        schema = self.schema if self.schema is not None else slots.SlotSchema.load()
        values = self.values if self.values is not None else slots.SlotValues.load()
        origins = UnitOrigins.from_resolver(self.resolver, self.bundled_version)
        return self._trace_unit(unit, origins, schema, values)

    def _trace_unit(
        self,
        unit: ContentUnit,
        origins: UnitOrigins,
        schema: slots.SlotSchema,
        values: slots.SlotValues,
    ) -> UnitTrace:
        rendered = unit.id.render()
        carriers = [source for source in self.resolver.sources if source.has(unit.id)]
        winner, *losers = carriers
        # Configuration units are exempt from patches and slots in the resolver.
        exempt = unit.kind is UnitKind.CONFIGURATION

        applicable = [] if exempt else self.resolver.patches.for_unit(unit.id)
        patches = tuple(
            PatchRecord(
                order=position,
                layer=patch.layer,
                index=patch.index,
                operation=patch.operation,
                units=patch.units,
                heading=getattr(patch, "heading", None),
                content=patch.content,
            )
            for position, patch in enumerate(applicable, start=1)
        )

        fills: tuple[SlotFillRecord, ...] = ()
        if not exempt:
            # Slots are filled after patches, so a patch's own placeholders count.
            body = "\n".join([winner.read(unit.id), *(patch.content for patch in applicable)])
            fills = _slot_fills(unit, body, schema, values)

        return UnitTrace(
            unit=rendered,
            kind=unit.kind.value,
            version=origins.version_of(rendered),
            winner=LayerDigest(layer=winner.name, digest=winner.digest(unit.id)),
            shadowed=tuple(LayerDigest(loser.name, loser.digest(unit.id)) for loser in losers),
            patches=patches,
            slots=fills,
        )


def _slot_fills(
    unit: ContentUnit, body: str, schema: slots.SlotSchema, values: slots.SlotValues
) -> tuple[SlotFillRecord, ...]:
    """The fill for each slot the patched body references, sorted by name."""
    if "<<slot:" not in body:
        return ()
    declared = schema.for_unit(unit.id)
    supplied = values.for_unit(unit.id)
    fills: list[SlotFillRecord] = []
    for name in sorted(set(slots.PLACEHOLDER.findall(body))):
        declaration = declared.get(name)
        if name in supplied:
            fills.append(SlotFillRecord(name, supplied[name], values.layer))
        elif declaration is not None and declaration.default is not None:
            fills.append(SlotFillRecord(name, declaration.default, DEFAULT_SOURCE))
        else:
            fills.append(SlotFillRecord(name, None, UNFILLED_SOURCE))
    return tuple(fills)
