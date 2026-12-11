"""`prompticorn why <unit>` (PRO-121).

Driven through click against a fixture layer stack with a shadowed skill, two
patches and slot fills, plus the bundled tree for the every-kind criterion.
"""

from __future__ import annotations

import json
import textwrap
from collections.abc import Iterator
from pathlib import Path

import pytest
from click.testing import CliRunner

from prompticorn.commands.why import why_command
from prompticorn.content.content_resolver import (
    ContentResolver,
    install_resolver,
    reset_default_resolver,
)
from tests.unit.trace.trace_fixture import make_resolver, write

SKILL = "skill/review/minimal"


@pytest.fixture
def fixture_stack(tmp_path: Path) -> Iterator[ContentResolver]:
    resolver = make_resolver(tmp_path)
    write(
        tmp_path / "project",
        "configurations/slots.yaml",
        textwrap.dedent(f"""\
            {SKILL}:
              lint_command: {{}}
              branch:
                default: main
              owner: {{}}
            """),
    )
    write(
        tmp_path / "project",
        "configurations/slot-values.yaml",
        f'{SKILL}:\n  lint_command: "ruff check ."\n',
    )
    install_resolver(resolver)
    yield resolver
    reset_default_resolver()


def test_ac1_text_reports_winner_shadowed_patches_and_slots(fixture_stack) -> None:
    result = CliRunner().invoke(why_command, [SKILL])

    assert result.exit_code == 0, result.output
    lines = result.output.splitlines()
    assert lines[0].startswith("resolved: layer=project")
    assert any(line.startswith("shadowed: layer=org") for line in lines)
    # Ordered: the org's append precedes the project's section replacement.
    patch_lines = [line for line in lines if line.lstrip()[:2] in ("1.", "2.")]
    assert "org" in patch_lines[0] and "append" in patch_lines[0]
    assert "ACME requirements" in patch_lines[0]
    assert "project" in patch_lines[1] and "replace_section" in patch_lines[1]
    assert '"Error Handling"' in patch_lines[1]
    assert 'lint_command = "ruff check ."   (project)' in result.output
    assert 'branch = "main"   (default)' in result.output
    assert "owner = (unfilled)" in result.output


def test_ac2_json_format_is_the_resolution_record(fixture_stack) -> None:
    result = CliRunner().invoke(why_command, [SKILL, "--format", "json"])

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["unit"] == SKILL
    assert data["winner"]["layer"] == "project"
    assert [item["layer"] for item in data["shadowed"]] == ["org"]
    assert [item["order"] for item in data["patches"]] == [1, 2]
    assert {item["name"] for item in data["slots"]} == {"lint_command", "branch", "owner"}


def test_a_unit_with_nothing_to_report_says_so(fixture_stack) -> None:
    result = CliRunner().invoke(why_command, ["configuration/slots"])

    assert result.exit_code == 0, result.output
    assert "shadowed: none" in result.output
    assert "patches applied: none" in result.output
    assert "slots filled: none" in result.output


def test_ac4_an_unknown_unit_suggests_near_misses(fixture_stack) -> None:
    result = CliRunner().invoke(why_command, ["skill/reveiw/minimal"])

    assert result.exit_code != 0
    assert "Unknown unit 'skill/reveiw/minimal'" in result.output
    assert "Did you mean:" in result.output
    assert f"  {SKILL}" in result.output
    assert "Traceback" not in result.output


def test_ac4_a_malformed_unit_id_is_explained_not_raised(fixture_stack) -> None:
    result = CliRunner().invoke(why_command, ["not a unit"])

    assert result.exit_code != 0
    assert "is not a unit id" in result.output
    assert "Traceback" not in result.output


def test_ac4_a_hopeless_unit_points_at_list(fixture_stack) -> None:
    result = CliRunner().invoke(why_command, ["zzzzzzzzzzzz/qqqqqqqq"])

    assert result.exit_code != 0
    assert "prompticorn list" in result.output


def test_ac3_it_works_for_every_unit_kind_in_the_bundled_tree() -> None:
    from prompticorn.content.content_resolver import default_resolver

    reset_default_resolver()
    by_kind: dict[str, str] = {}
    for unit in default_resolver().units():
        by_kind.setdefault(unit.kind.value, unit.id.render())
    assert len(by_kind) > 3

    runner = CliRunner()
    for kind, unit in sorted(by_kind.items()):
        result = runner.invoke(why_command, [unit, "--format", "json"])
        assert result.exit_code == 0, f"{kind}: {unit}: {result.output}"
        assert json.loads(result.output)["kind"] == kind
