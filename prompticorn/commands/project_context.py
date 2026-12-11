"""What every lock-aware command needs before it can act on a project (PRO-122).

The manifest, the selected tool and its builder, loaded once with the standard
refusals. `cli.py` does this inline per command; new commands share it here.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import click

from prompticorn.commands.project_unavailable import ProjectUnavailable
from prompticorn.config_handler import ConfigHandler


@dataclass(frozen=True)
class ProjectContext:
    """A project ready to be built, locked or upgraded.

    Attributes:
        root: Project root.
        config: The loaded manifest.
        tool: The selected tool.
        builder: The prompt builder for that tool.
        output_paths: The roots the tool emits.
    """

    root: Path
    config: dict
    tool: str
    builder: Any
    output_paths: tuple[str, ...]

    @classmethod
    def load(cls, root: Path) -> ProjectContext:
        """Load the project at ``root``.

        Raises:
            click.Abort: With a message printed, when there is no manifest, no
                selected tool, or the tool is unknown.
        """
        # Imported here: cli.py registers the commands that import this module.
        from prompticorn.cli import (
            _get_builder,
            _output_paths_for,
            _require_config,
            _selected_tool,
        )

        config = _require_config()
        tool = _selected_tool(config)
        if tool is None:
            click.secho("Error: No tool selected. Run 'prompticorn switch <tool>' first.", fg="red")
            raise click.Abort()
        builder = _get_builder(tool)
        if builder is None:
            click.secho(f"Error: Unknown tool: {tool}", fg="red")
            raise click.Abort()
        return cls(root, config, tool, builder, _output_paths_for(tool))

    @classmethod
    def load_quietly(cls, root: Path) -> ProjectContext:
        """Load the project at ``root`` without printing or aborting (PRO-129).

        For callers that handle many projects and report each one's problem.
        Like :meth:`load`, it reads the manifest relative to the working
        directory's conventions, so ``root`` should be the current directory.

        Raises:
            ProjectUnavailable: When there is no manifest, no selected tool, or
                the tool is unknown. An unreadable manifest is not caught: it is
                a fault in that project, not an absence.
        """
        from prompticorn.cli import _get_builder, _output_paths_for, _selected_tool

        manifest = ConfigHandler.get_config_path(root / ConfigHandler.DEFAULT_CONFIG_DIR)
        if not manifest.is_file():
            raise ProjectUnavailable("no manifest")
        config = ConfigHandler.load_config(manifest)
        tool = _selected_tool(config)
        if tool is None:
            raise ProjectUnavailable("no tool selected")
        try:
            builder = _get_builder(tool)
        except click.Abort as error:
            raise ProjectUnavailable(f"cannot build for {tool}") from error
        if builder is None:
            raise ProjectUnavailable(f"unknown tool: {tool}")
        return cls(root, config, tool, builder, _output_paths_for(tool))
