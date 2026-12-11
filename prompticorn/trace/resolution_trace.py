"""`.prompticorn/resolution.json` — the machine-readable override record (PRO-120).

Same conventions as the provenance sidecar: sorted keys, two-space indent,
trailing newline, and a write that is skipped when the text is unchanged, so an
identical rebuild produces no diff. There is deliberately no timestamp; the lock
owns ``resolved_at``.

The format is consumed across projects, so it is versioned. See
``docs/reference/RESOLUTION_TRACE.reference.md`` for the contract.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from prompticorn.text_writer import write_text
from prompticorn.trace.unit_trace import UnitTrace

TRACE_FILENAME = "resolution.json"
TRACE_DIRECTORY = ".prompticorn"

#: Bump on any breaking change to the document shape. Additive fields do not
#: require a bump; removing, renaming or re-typing one does.
SCHEMA_VERSION = 1

_INDENT = 2


@dataclass(frozen=True)
class ResolutionTrace:
    """A trace per unit.

    Attributes:
        units: Rendered unit id to its trace.
    """

    units: dict[str, UnitTrace]

    def render(self) -> str:
        """The canonical text. Units are sorted by id."""
        payload = {
            "schema_version": SCHEMA_VERSION,
            "units": [self.units[key].to_mapping() for key in sorted(self.units)],
        }
        return json.dumps(payload, indent=_INDENT, sort_keys=True) + "\n"

    def write(self, path: Path) -> bool:
        """Write the trace. Returns whether the contents changed."""
        rendered = self.render()
        if path.exists() and path.read_text(encoding="utf-8") == rendered:
            return False
        path.parent.mkdir(parents=True, exist_ok=True)
        write_text(path, rendered)
        return True

    @classmethod
    def parse(cls, raw_text: str) -> ResolutionTrace:
        """Read a trace back.

        Raises:
            ValueError: If it is not a trace, or its schema version is unknown.
        """
        data = json.loads(raw_text)
        if not isinstance(data, dict) or "units" not in data:
            raise ValueError("resolution trace must be a mapping with a 'units' list")
        version = data.get("schema_version")
        if version != SCHEMA_VERSION:
            raise ValueError(
                f"resolution trace has schema_version {version!r}; this build reads {SCHEMA_VERSION}"
            )
        traces = [UnitTrace.from_mapping(item) for item in data["units"]]
        return cls(units={trace.unit: trace for trace in traces})

    @classmethod
    def read(cls, path: Path) -> ResolutionTrace | None:
        """Read a trace from disk, or None when absent."""
        if not path.is_file():
            return None
        return cls.parse(path.read_text(encoding="utf-8"))

    def for_unit(self, unit: str) -> UnitTrace | None:
        return self.units.get(unit)
