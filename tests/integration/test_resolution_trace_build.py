"""A real build writes `.prompticorn/resolution.json` (PRO-120).

The unit tests drive TraceBuilder on a fixture stack. This drives the builder the
CLI runs, because the criterion is that the file exists next to the lock after a
build, covers the real stack, and does not churn between identical runs.
"""

from __future__ import annotations

import json
from pathlib import Path

from prompticorn.config_handler import create_default_config
from prompticorn.content.builtin_content_source import BuiltinContentSource
from prompticorn.content.content_resolver import (
    ContentResolver,
    install_resolver,
    reset_default_resolver,
)
from prompticorn.content.directory_content_source import DirectoryContentSource
from prompticorn.prompt_builder import get_prompt_builder
from prompticorn.trace import ResolutionTrace

TRACE = Path(".prompticorn/resolution.json")


def build(output: Path, resolver: ContentResolver | None = None) -> None:
    if resolver is not None:
        install_resolver(resolver)
    try:
        config = create_default_config("python")
        config["variant"] = "minimal"
        config["active_personas"] = ["fullstack_software_engineer"]
        get_prompt_builder("claude").build(output, config=config, dry_run=False)
    finally:
        reset_default_resolver()


def test_a_build_writes_the_trace_beside_the_provenance_sidecar(tmp_path: Path) -> None:
    build(tmp_path / "out")

    assert (tmp_path / "out" / TRACE).is_file()
    assert (tmp_path / "out/.prompticorn/provenance.json").is_file()


def test_two_identical_builds_produce_identical_bytes(tmp_path: Path) -> None:
    build(tmp_path / "a")
    build(tmp_path / "b")

    assert (tmp_path / "a" / TRACE).read_bytes() == (tmp_path / "b" / TRACE).read_bytes()


def test_a_rebuild_over_an_existing_trace_leaves_it_untouched(tmp_path: Path) -> None:
    out = tmp_path / "out"
    build(out)
    before = (out / TRACE).stat().st_mtime_ns

    build(out)

    assert (out / TRACE).stat().st_mtime_ns == before


def test_the_trace_names_the_layer_that_won_and_the_one_it_shadowed(tmp_path: Path) -> None:
    project = tmp_path / "project"
    skill = project / "skills" / "code-review-practices" / "minimal"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("# Mine\n", encoding="utf-8")
    resolver = ContentResolver(
        sources=(DirectoryContentSource(root=project, layer="project"), BuiltinContentSource())
    )

    build(tmp_path / "out", resolver)

    trace = ResolutionTrace.parse((tmp_path / "out" / TRACE).read_text(encoding="utf-8"))
    unit = trace.units["skill/code-review-practices/minimal"]
    assert unit.winner.layer == "project"
    assert [item.layer for item in unit.shadowed] == ["builtin"]


def test_the_written_file_is_the_documented_schema(tmp_path: Path) -> None:
    build(tmp_path / "out")

    data = json.loads((tmp_path / "out" / TRACE).read_text(encoding="utf-8"))
    assert set(data) == {"schema_version", "units"}
    assert set(data["units"][0]) == {
        "unit",
        "kind",
        "version",
        "winner",
        "shadowed",
        "patches",
        "slots",
    }
