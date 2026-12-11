"""What every lock-aware command needs before it can act on a project (PRO-122).

The manifest, the selected tool and its builder, loaded once with the standard
refusals. `cli.py` does this inline per command; new commands share it here.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import click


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
