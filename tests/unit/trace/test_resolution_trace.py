"""ResolutionTrace: stable machine-readable override records (PRO-120).

Each acceptance criterion is named in the test that proves it. The golden file
(AC 5) is the schema contract: changing the shape of ``resolution.json`` must be
a deliberate edit to it, with a ``schema_version`` decision.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from prompticorn.trace import SCHEMA_VERSION, ResolutionTrace
from tests.unit.trace.trace_fixture import make_trace

GOLDEN = Path(__file__).parents[2] / "golden" / "resolution_trace.golden.json"
SKILL = "skill/review/minimal"


@pytest.fixture
def trace(tmp_path: Path) -> ResolutionTrace:
    return make_trace(tmp_path)


def test_ac1_winner_shadowed_and_ordered_patches_are_recorded(trace: ResolutionTrace) -> None:
    unit = trace.units[SKILL]

    assert unit.winner.layer == "project"
    assert [item.layer for item in unit.shadowed] == ["org"]
    assert unit.winner.digest != unit.shadowed[0].digest
    # Ascending precedence: the org's append lands before the project's replace.
    assert [(p.order, p.layer, p.operation) for p in unit.patches] == [
        (1, "org", "append"),
        (2, "project", "replace_section"),
    ]
    assert unit.patches[1].heading == "## Error Handling"


def test_ac2_rendering_is_deterministic_and_units_are_sorted(
    trace: ResolutionTrace, tmp_path: Path
) -> None:
    again = make_trace(tmp_path / "second")

    assert trace.render() == again.render()
    ids = [item["unit"] for item in json.loads(trace.render())["units"]]
    assert ids == sorted(ids)
    assert trace.render().endswith("\n")


def test_ac2_an_unchanged_trace_is_not_rewritten(trace: ResolutionTrace, tmp_path: Path) -> None:
    path = tmp_path / ".prompticorn" / "resolution.json"

    assert trace.write(path) is True
    assert trace.write(path) is False


def test_ac2_the_trace_carries_no_timestamp(trace: ResolutionTrace) -> None:
    assert "generated_at" not in trace.render()
    assert "resolved_at" not in trace.render()


def test_ac3_the_schema_is_versioned(trace: ResolutionTrace) -> None:
    assert json.loads(trace.render())["schema_version"] == SCHEMA_VERSION == 1


def test_ac3_an_unknown_schema_version_is_refused() -> None:
    with pytest.raises(ValueError, match="schema_version"):
        ResolutionTrace.parse('{"schema_version": 99, "units": []}')


def test_ac4_slot_fills_cover_supplied_default_and_unfilled(trace: ResolutionTrace) -> None:
    fills = {fill.name: (fill.value, fill.source) for fill in trace.units[SKILL].slots}

    assert fills == {
        "branch": ("main", "default"),
        "lint_command": ("ruff check .", "project"),
        "owner": (None, "unfilled"),
    }


def test_configuration_units_are_exempt_from_patches_and_slots(trace: ResolutionTrace) -> None:
    unit = trace.units["configuration/patches"]

    assert unit.patches == ()
    assert unit.slots == ()


def test_a_trace_round_trips_through_its_text(trace: ResolutionTrace) -> None:
    assert ResolutionTrace.parse(trace.render()).render() == trace.render()


def test_reading_an_absent_trace_is_none(tmp_path: Path) -> None:
    assert ResolutionTrace.read(tmp_path / "absent.json") is None


def test_ac5_the_golden_file_pins_the_schema_shape(trace: ResolutionTrace) -> None:
    assert trace.render() == GOLDEN.read_text(encoding="utf-8"), (
        f"resolution.json shape changed; if deliberate, bump schema_version as needed "
        f"and refresh {GOLDEN.name}"
    )
