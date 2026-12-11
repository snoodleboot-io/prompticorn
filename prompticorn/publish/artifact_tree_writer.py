"""Writes authored units into an artifact tree.

The one place that knows how an agent, skill or workflow is laid out on disk
for an artifact, shared by ``artifact init`` and :mod:`prompticorn.api`. Names
are validated through :class:`UnitId`, so a name cannot contain a path segment,
and the final path is checked to be inside the tree.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import yaml

from prompticorn.content.errors import InvalidUnitIdError
from prompticorn.content.unit_id import UnitId
from prompticorn.publish.errors import UnsafePublishInputError
from prompticorn.publish.publish_input_guard import PublishInputGuard
from prompticorn.sources.artifact_content_source import ArtifactContentSource
from prompticorn.text_writer import write_text


class ArtifactTreeWriter:
    """Adds units to the artifact tree rooted at ``root``."""

    def __init__(self, root: Path) -> None:
        self._root = Path(root)

    def add_agent(
        self,
        name: str,
        description: str,
        prompt: str,
        mode: str = "all",
        tools: Sequence[str] = (),
        skills: Sequence[str] = (),
        workflows: Sequence[str] = (),
    ) -> Path:
        unit = self._unit(f"agent/{name}")
        front: dict[str, Any] = {"name": name, "description": description, "mode": mode}
        for key, values in (("tools", tools), ("skills", skills), ("workflows", workflows)):
            if values:
                front[key] = list(values)
        return self._write(unit, self._document(front, prompt))

    def add_skill(
        self, name: str, description: str, instructions: str, variant: str = "minimal"
    ) -> Path:
        unit = self._unit(f"skill/{name}/{variant}")
        # Skills are frontmatter-free in source; the description leads the body.
        body = f"# {name}\n\n{description}\n\n{instructions.strip()}\n"
        return self._write(unit, body)

    def add_workflow(
        self, name: str, description: str, steps: Sequence[str], variant: str = "minimal"
    ) -> Path:
        unit = self._unit(f"workflow/{name}/{variant}")
        if not steps:
            raise UnsafePublishInputError("a workflow needs at least one step")
        numbered = "\n".join(f"{i}. {step}" for i, step in enumerate(steps, start=1))
        front = {"name": name, "description": description}
        return self._write(unit, self._document(front, f"# {name}\n\n{numbered}"))

    # -- internals -----------------------------------------------------------

    @staticmethod
    def _unit(raw: str) -> UnitId:
        try:
            return UnitId.parse(raw)
        except InvalidUnitIdError as error:
            raise UnsafePublishInputError(str(error)) from error

    @staticmethod
    def _document(front: dict[str, Any], body: str) -> str:
        header = yaml.safe_dump(front, sort_keys=False, allow_unicode=True).strip()
        return f"---\n{header}\n---\n\n{body.strip()}\n"

    def _write(self, unit: UnitId, text: str) -> Path:
        self._root.mkdir(parents=True, exist_ok=True)
        path = ArtifactContentSource(root=self._root, layer="writer").path_for(unit)
        if path is None:
            raise UnsafePublishInputError(f"{unit} has no place in an artifact tree")
        target = PublishInputGuard.contained(self._root, path)
        target.parent.mkdir(parents=True, exist_ok=True)
        write_text(target, text)
        return target
