"""The stable API for build scripts that generate artifacts (PRO-126).

A build script (or an entry-point provider) calls these to add units to an
artifact tree, then ``prompticorn artifact validate`` / ``publish`` take over::

    from prompticorn import api

    api.add_agent("reviewer", description="Reviews diffs", prompt="You review diffs.")
    api.add_skill("lint-policy", description="House lint rules", instructions="...")
    api.add_workflow("release", description="Cut a release", steps=["Tag", "Push"])

Every function writes under ``root`` (default: the current directory), returns
the path written, and overwrites an existing unit of the same name, so a script
can be re-run. Names are validated as unit ids: lowercase, no path separators.

This module is the compatibility surface: the signatures here follow the
artifact format, not the internals behind them.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from prompticorn.publish.artifact_tree_writer import ArtifactTreeWriter


def add_agent(
    name: str,
    *,
    description: str,
    prompt: str,
    mode: str = "all",
    tools: Sequence[str] = (),
    skills: Sequence[str] = (),
    workflows: Sequence[str] = (),
    root: Path | str | None = None,
) -> Path:
    """Add an agent unit (``agents/<name>/prompt.md``)."""
    return _writer(root).add_agent(
        name, description, prompt, mode=mode, tools=tools, skills=skills, workflows=workflows
    )


def add_skill(
    name: str,
    *,
    description: str,
    instructions: str,
    variant: str = "minimal",
    root: Path | str | None = None,
) -> Path:
    """Add a skill unit (``skills/<name>/<variant>/SKILL.md``)."""
    return _writer(root).add_skill(name, description, instructions, variant)


def add_workflow(
    name: str,
    *,
    description: str,
    steps: Sequence[str],
    variant: str = "minimal",
    root: Path | str | None = None,
) -> Path:
    """Add a workflow unit (``workflows/<name>/<variant>/workflow.md``)."""
    return _writer(root).add_workflow(name, description, steps, variant)


def _writer(root: Path | str | None) -> ArtifactTreeWriter:
    # Imported here, not at module scope: prompticorn's package __init__ imports
    # every top-level module to fill a registry, and the sources/lockfile import
    # cycle only resolves when something other than `sources` is entered first.
    from prompticorn.publish.artifact_tree_writer import ArtifactTreeWriter

    return ArtifactTreeWriter(Path(root) if root is not None else Path.cwd())
