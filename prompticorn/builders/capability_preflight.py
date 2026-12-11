"""Predict, before a switch, which features the target tool will lose (PRO-114)."""

from typing import Any

from prompticorn.agent_registry import Registry
from prompticorn.builders.capabilities import degradations
from prompticorn.builders.capability_usage import project_features
from prompticorn.builders.degradation import Degradation
from prompticorn.personas import PersonaFilter, PersonaRegistry
from prompticorn.personas.registry import config_file_naming
from prompticorn.tools import TOOLS


def _agents_in_scope(config: dict[str, Any] | None) -> list[Any]:
    """Agents a build for ``config`` would emit, mirroring PromptBuilder's persona filter.

    A selection that names an unknown persona falls back to every agent, which
    over-reports rather than hides a loss (the build itself does the same).
    """
    agents = Registry.from_resolver().get_all_agents()
    active = config.get("active_personas", []) if config else []
    if active is None:
        return list(agents.values())
    try:
        enabled = PersonaFilter(
            PersonaRegistry.from_resolver(), active, source=config_file_naming(active)
        ).get_enabled_agents()
    except KeyError:
        return list(agents.values())
    return [a for key, a in agents.items() if key.split("/")[0] in enabled]


def lost_on_switch(target_tool: str, config: dict[str, Any] | None) -> list[Degradation]:
    """Return what switching to ``target_tool`` would drop for this project.

    Args:
        target_tool: Canonical tool id (e.g. ``"claude"``, ``"kilo-cli"``).
        config: The project's ``.prompticorn.yaml`` contents.
    """
    builder_name = TOOLS[target_tool].builder_name
    return degradations(builder_name, project_features(_agents_in_scope(config)))
