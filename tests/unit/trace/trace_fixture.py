"""A small two-layer stack with patches and slots, shared by the trace tests (PRO-120)."""

from __future__ import annotations

import textwrap
from pathlib import Path

from prompticorn.content.content_resolver import ContentResolver
from prompticorn.content.directory_content_source import DirectoryContentSource
from prompticorn.content.slots import SlotDeclaration, SlotSchema, SlotValues
from prompticorn.trace import ResolutionTrace, TraceBuilder

SKILL_BODY = textwrap.dedent("""\
    # Review

    ## Error Handling
    Original.

    Run <<slot:lint_command>> on <<slot:branch>> and <<slot:owner>>.
    """)


def write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_resolver(tmp_path: Path) -> ContentResolver:
    """``project`` over ``org``: both carry the skill."""
    project = tmp_path / "project"
    org = tmp_path / "org"
    write(project, "skills/review/minimal/SKILL.md", SKILL_BODY + "\nproject copy\n")
    write(org, "skills/review/minimal/SKILL.md", SKILL_BODY)
    write(
        org,
        "configurations/patches.yaml",
        textwrap.dedent("""\
            patches:
              - op: append
                units: "skill/*/minimal"
                content: "## ACME requirements"
            """),
    )
    write(
        project,
        "configurations/patches.yaml",
        textwrap.dedent("""\
            patches:
              - op: replace_section
                units: "skill/review/minimal"
                heading: "## Error Handling"
                content: "Handle errors."
            """),
    )
    return ContentResolver(
        sources=(
            DirectoryContentSource(root=project, layer="project"),
            DirectoryContentSource(root=org, layer="org"),
        )
    )


def make_trace(tmp_path: Path) -> ResolutionTrace:
    schema = SlotSchema(
        declarations={
            "skill/review/minimal": {
                "lint_command": SlotDeclaration("lint_command"),
                "branch": SlotDeclaration("branch", default="main"),
                "owner": SlotDeclaration("owner"),
            }
        }
    )
    values = SlotValues(
        values={"skill/review/minimal": {"lint_command": "ruff check ."}}, layer="project"
    )
    return TraceBuilder(make_resolver(tmp_path), "1.2.3", schema, values).build()
