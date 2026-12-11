"""Single-file builders emit the core conventions once per file (PRO-172).

Cline, Cursor and Copilot concatenate every agent into one file. They used to
inline the core files into every agent block, so a three-persona verbose build
carried 18 copies of the core (3.3 MB). These tests build through the real
pipeline and pin that each core section appears exactly once, ahead of the agent
blocks, and that a monorepo gets conventions for every configured language.
"""

import re
from pathlib import Path

import pytest
import yaml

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
    assert len(blocks) == 3 + len(_AGENT_HEADER["copilot"].findall(text))
    # No multi-line applyTo list of agent metadata survives anywhere.
    assert re.search(r"^applyTo:\s*$", text, re.M) is None
    assert "parentAgents" not in text
