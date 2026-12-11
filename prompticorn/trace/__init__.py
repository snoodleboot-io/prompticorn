"""Resolution traces — why each unit resolved the way it did (PRO-120).

``.prompticorn/resolution.json`` records, per unit, the winning layer, the layers
it shadowed, every patch applied in order, and every slot fill. It is the
stable machine-readable counterpart to the provenance sidecar.
"""

from prompticorn.trace.layer_digest import LayerDigest
from prompticorn.trace.patch_record import PatchRecord
from prompticorn.trace.resolution_trace import (
    SCHEMA_VERSION,
    TRACE_DIRECTORY,
    TRACE_FILENAME,
    ResolutionTrace,
)
from prompticorn.trace.slot_fill_record import SlotFillRecord
from prompticorn.trace.trace_builder import TraceBuilder
from prompticorn.trace.unit_trace import UnitTrace

__all__ = [
    "SCHEMA_VERSION",
    "TRACE_DIRECTORY",
    "TRACE_FILENAME",
    "LayerDigest",
    "PatchRecord",
    "ResolutionTrace",
    "SlotFillRecord",
    "TraceBuilder",
    "UnitTrace",
]
