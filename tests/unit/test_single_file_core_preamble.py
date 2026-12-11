"""Single-file builders emit the core conventions once per file (PRO-172).

Cline, Cursor and Copilot concatenate every agent into one file. They used to
inline the core files into every agent block, so a three-persona verbose build
carried 18 copies of the core (3.3 MB). These tests build through the real
pipeline and pin that each core section appears exactly once, ahead of the agent
blocks, and that a monorepo gets conventions for every configured language.

PRO-192 extends this to workflows: each workflow's text appears once, in a shared
section after the core, and agent blocks list workflows by name. The duplicate
check runs over every heading-delimited section of the aggregate, not just the
core headings.
"""

import re
from collections import Counter
from pathlib import Path

import pytest
import yaml

from prompticorn.builders.single_file_preamble import SHARED_WORKFLOWS_HEADING
from prompticorn.builders.workflow_loader import WorkflowLoader
from prompticorn.ir.loaders import CoreFilesLoader
from prompticorn.prompt_builder import get_prompt_builder

SINGLE_FILE_OUTPUTS = {
    "cline": ".clinerules",
    "cursor": ".cursorrules",
    "copilot": ".github/copilot-instructions.md",
}

_PYTHON = {
    "repository": {"type": "single-language"},
    "spec": {"language": "python"},
    "variant": "minimal",
    "active_personas": ["backend_software_engineer", "qa_tester"],
}

_MONOREPO = {
    "repository": {"type": "multi-language-monorepo"},
    "spec": [
        {"folder": "backend/api", "language": "python", "runtime": "3.14"},
        {"folder": "frontend/ui", "language": "typescript", "runtime": "node-22"},
        {"folder": "backend/worker", "language": "python", "runtime": "3.14"},
    ],
    "variant": "minimal",
    "active_personas": ["backend_software_engineer", "qa_tester"],
}


# The agent-block header each builder writes (``_format_header``).
_AGENT_HEADER = {
    "cline": re.compile(r"^# \S+ Rules$", re.M),
    "cursor": re.compile(r"^# \S+ Rules$", re.M),
    "copilot": re.compile(r"^# Copilot \S+ Agent Instructions$", re.M),
}


def _build(tool: str, config: dict, root: Path) -> str:
    get_prompt_builder(tool).build(root, config, dry_run=False)
    return (root / SINGLE_FILE_OUTPUTS[tool]).read_text(encoding="utf-8")


def _lines_equal(text: str, line: str) -> int:
    return sum(1 for candidate in text.splitlines() if candidate == line)


def _first_line(body: str) -> str:
    return next(line for line in body.splitlines() if line.strip())


@pytest.mark.parametrize("tool", sorted(SINGLE_FILE_OUTPUTS))
def test_each_core_section_appears_exactly_once(tool: str, tmp_path: Path) -> None:
    text = _build(tool, _PYTHON, tmp_path)

    # The builder-owned section headings.
    for heading in ("## System", "## Conventions", "## Session", "## Python Conventions"):
        assert _lines_equal(text, heading) == 1, f"{heading!r} in {tool}"

    # The core files' own first lines (e.g. "# Core System") — derived from the
    # source rather than hard-coded, so a content edit cannot hide a duplicate.
    core = CoreFilesLoader().get_core_files("python", _PYTHON)
    for key, body in core.items():
        first = _first_line(body)
        assert _lines_equal(text, first) == 1, f"{key} first line {first!r} repeated in {tool}"


@pytest.mark.parametrize("tool", sorted(SINGLE_FILE_OUTPUTS))
def test_core_precedes_every_agent_block(tool: str, tmp_path: Path) -> None:
    text = _build(tool, _PYTHON, tmp_path)
    headers = list(_AGENT_HEADER[tool].finditer(text))
    # More than one agent was built, so the single core copy is shared.
    assert len(headers) >= 2
    first_agent = headers[0].start()
    assert 0 <= text.find("\n## Session\n") < first_agent
    assert 0 <= text.find("\n## Python Conventions\n") < first_agent


@pytest.mark.parametrize("tool", sorted(SINGLE_FILE_OUTPUTS))
def test_monorepo_includes_every_language_once(tool: str, tmp_path: Path) -> None:
    text = _build(tool, _MONOREPO, tmp_path)
    assert _lines_equal(text, "## Python Conventions") == 1
    assert _lines_equal(text, "## Typescript Conventions") == 1
    assert _lines_equal(text, "## System") == 1


@pytest.mark.parametrize("tool", sorted(SINGLE_FILE_OUTPUTS))
def test_rebuild_replaces_rather_than_appends(tool: str, tmp_path: Path) -> None:
    first = _build(tool, _PYTHON, tmp_path)
    second = _build(tool, _PYTHON, tmp_path)
    assert _lines_equal(second, "## System") == 1
    assert len(second) == len(first)


# PRO-182: every applyTo in copilot-instructions.md is a glob string.
_FRONTMATTER = re.compile(r"^---\n(applyTo:[^\n]*)\n---$", re.M)


def test_copilot_apply_to_values_are_glob_strings(tmp_path: Path) -> None:
    text = _build("copilot", _MONOREPO, tmp_path)
    blocks = [yaml.safe_load(m.group(1)) for m in _FRONTMATTER.finditer(text)]
    assert blocks, "no applyTo frontmatter emitted"
    for block in blocks:
        assert set(block) == {"applyTo"}
        assert isinstance(block["applyTo"], str)
        assert block["applyTo"].startswith("**")
    globs = [block["applyTo"] for block in blocks]
    # Core first and everywhere; each language scoped to its extension; then
    # one block per agent.
    assert globs[0] == "**"
    assert "**/*.py" in globs
    assert "**/*.ts" in globs
    # Core, two languages, the shared workflows (PRO-192, back to '**' so the
    # language glob before it does not scope it), then one block per agent.
    assert globs[3] == "**"
    assert len(blocks) == 4 + len(_AGENT_HEADER["copilot"].findall(text))
    # No multi-line applyTo list of agent metadata survives anywhere.
    assert re.search(r"^applyTo:\s*$", text, re.M) is None
    assert "parentAgents" not in text


# PRO-192: every workflow once per file; agent blocks reference them by name.
_HEADING = re.compile(r"^#{1,6} \S")
_WORKFLOW_HEADING = re.compile(r"^### Workflow: (\S+)$", re.M)

# Per-agent sections the builders emit by design in every agent block: short,
# agent-specific name lists (or Cursor's fixed constraints), not shared text.
_AGENT_SECTIONS = frozenset(
    {
        "## Core Constraints",
        "## Workflows",
        "## Skills",
        "## Subagents",
        "## Subagents Available",
        "## Tools",
        "## Available Tools",
    }
)


def _sections(text: str) -> list[tuple[str, str]]:
    """``(heading, body)`` for every heading outside fenced code.

    A section runs to the next heading of any level. Per-agent sections (and
    anything nested in them) are skipped.
    """
    found: list[tuple[str, list[str]]] = []
    fenced = False
    skip_level: int | None = None
    current: tuple[str, list[str]] | None = None
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        if fenced or not _HEADING.match(line):
            if current is not None:
                current[1].append(line)
            continue
        level = len(line) - len(line.lstrip("#"))
        if skip_level is not None and level <= skip_level:
            skip_level = None
        current = None
        if skip_level is not None:
            continue
        if line in _AGENT_SECTIONS:
            skip_level = level
            continue
        current = (line, [])
        found.append(current)
    return [(heading, "\n".join(body).strip()) for heading, body in found]


def _workflow_names(text: str) -> list[str]:
    return _WORKFLOW_HEADING.findall(text)


@pytest.mark.parametrize("tool", sorted(SINGLE_FILE_OUTPUTS))
def test_no_section_is_repeated_across_the_aggregate(tool: str, tmp_path: Path) -> None:
    text = _build(tool, _PYTHON, tmp_path)

    # Some authored workflows share boilerplate sections with each other. That
    # is content, not emission, so a section may recur as often as it does
    # across the distinct sources (core + each workflow once) and no more.
    core = CoreFilesLoader().get_core_files("python", _PYTHON)
    sources = list(core.values())
    for name in _workflow_names(text):
        content = WorkflowLoader.load_workflow(name, _PYTHON["variant"])
        assert content is not None
        sources.append(WorkflowLoader.format_workflow_content(content))
    allowed = Counter(_sections("\n\n".join(sources)))

    counts = Counter(_sections(text))
    repeated = {
        heading: count
        for (heading, body), count in counts.items()
        if count > max(1, allowed[(heading, body)])
    }
    assert not repeated, f"sections repeated in {tool}: {repeated}"


@pytest.mark.parametrize("tool", sorted(SINGLE_FILE_OUTPUTS))
def test_each_workflow_appears_once_before_the_agents(tool: str, tmp_path: Path) -> None:
    text = _build(tool, _PYTHON, tmp_path)
    names = _workflow_names(text)
    assert names, f"no shared workflows in {tool}"
    assert len(names) == len(set(names))
    assert _lines_equal(text, SHARED_WORKFLOWS_HEADING) == 1

    first_agent = _AGENT_HEADER[tool].search(text)
    assert first_agent is not None
    assert text.find(f"\n{SHARED_WORKFLOWS_HEADING}\n") < first_agent.start()
    assert text.rfind("\n### Workflow: ") < first_agent.start()

    # Each workflow's text is in the file exactly once.
    for name in names:
        content = WorkflowLoader.load_workflow(name, _PYTHON["variant"])
        assert content is not None
        body = WorkflowLoader.format_workflow_content(content)
        assert text.count(body) == 1, f"{name} text repeated in {tool}"


@pytest.mark.parametrize("tool", sorted(SINGLE_FILE_OUTPUTS))
def test_agent_blocks_reference_shared_workflows_by_name(tool: str, tmp_path: Path) -> None:
    text = _build(tool, _PYTHON, tmp_path)
    shared = set(_workflow_names(text))
    first_agent = _AGENT_HEADER[tool].search(text)
    assert first_agent is not None
    agents = text[first_agent.start() :]
    referenced = set(re.findall(r"^- `([^`]+)`$", agents, re.M))
    assert referenced, f"no workflow references in {tool} agent blocks"
    # No dangling reference, and no workflow nobody uses.
    assert referenced == shared
