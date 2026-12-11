# Resolution Trace

`.prompticorn/resolution.json` is written by every build, next to
`.prompticorn/provenance.json` and `prompticorn.lock`. It records, for every unit,
how the layer stack resolved it. It is meant for tooling that aggregates
overrides across projects, so the format is versioned and stable.

## Guarantees

- **Deterministic.** `json.dumps(indent=2, sort_keys=True)`, trailing newline,
  units sorted by `unit`. Identical inputs give identical bytes, and an
  unchanged file is not rewritten.
- **No timestamps.** The lock's `resolved_at` is the only time a project records.
- **Versioned.** `schema_version` is bumped on any breaking change (a field
  removed, renamed or re-typed). Adding a field is not breaking. A reader must
  refuse a `schema_version` it does not know.

## Shape (`schema_version: 1`)

```json
{
  "schema_version": 1,
  "units": [ { "...": "one UnitTrace per unit, sorted by unit" } ]
}
```

### Unit

| Field | Type | Meaning |
|-------|------|---------|
| `unit` | string | Rendered unit id, e.g. `skill/review/minimal` |
| `kind` | string | The unit's kind, e.g. `skill`, `agent`, `configuration` |
| `version` | string | Version stamped for the unit; same as provenance (`unversioned` for directory layers) |
| `winner` | LayerDigest | The layer that supplied the unit |
| `shadowed` | LayerDigest[] | Layers that carry the unit but lost, highest precedence first |
| `patches` | Patch[] | Every patch applied, in application order |
| `slots` | SlotFill[] | Every slot the patched body references, sorted by `name` |

### LayerDigest

| Field | Type | Meaning |
|-------|------|---------|
| `layer` | string | Layer name |
| `digest` | string | sha256 of that layer's authored copy, before patches and slots (same digest the lock records) |

### Patch

| Field | Type | Meaning |
|-------|------|---------|
| `order` | integer | 1-based position in application order |
| `layer` | string | The layer whose `patches.yaml` declared it (its source) |
| `index` | integer | Position in that layer's document |
| `operation` | string | `append`, `prepend` or `replace_section` |
| `units` | string | The glob the patch targets |
| `heading` | string or null | Anchor heading for `replace_section`, else null |
| `content` | string | The inserted text |

Patches apply in ascending layer precedence, then document order, so a later
patch wins a conflict.

### SlotFill

| Field | Type | Meaning |
|-------|------|---------|
| `name` | string | Slot name |
| `value` | string or null | Raw value before markdown escaping; null when unfilled |
| `source` | string | The supplying layer, `default` for the declared default, or `unfilled` |

Configuration units are exempt from patches and slots, so their `patches` and
`slots` are always empty.

## Reading it

`prompticorn why <unit>` renders one unit's trace. Programmatic readers can use
`prompticorn.trace.ResolutionTrace.read(path)`.

## Golden file

`tests/golden/resolution_trace.golden.json` pins this shape.
`tests/unit/trace/test_resolution_trace.py::test_ac5_the_golden_file_pins_the_schema_shape`
fails if the shape changes without it being updated.
