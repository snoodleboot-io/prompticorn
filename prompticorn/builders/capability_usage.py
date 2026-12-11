"""Which capability-matrix features a piece of content actually uses (PRO-114)."""

from collections.abc import Iterable
from typing import Any

from prompticorn.builders.feature import Feature

#: Features every build emits regardless of any one agent's fields: agents,
#: skills, workflows and conventions ship with the library itself.
SHIPPED_FEATURES: frozenset[Feature] = frozenset(
    {
        Feature.AGENTS,
        Feature.SKILLS,
        Feature.WORKFLOWS,
        Feature.RULES,
        Feature.GLOB_SCOPED_RULES,
        Feature.ROOT_INSTRUCTIONS,
    }
)


def agent_features(agent: Any) -> set[Feature]:
    """Return the IR-level features declared on one ``Agent``.

    Skills and workflows are intentionally not read from the agent: they come
    from the mapping registries, not the IR model (see ``PromptBuilder``).
    """
    used: set[Feature] = set()
    # getattr: build() runs this before validation, so a malformed agent that is
    # about to be rejected must not fail here with an AttributeError instead.
    if getattr(agent, "subagents", None):
        used.add(Feature.SUBAGENTS)
    if getattr(agent, "tools", None):
        used.add(Feature.TOOL_RESTRICTIONS)
    if getattr(agent, "permissions", None):
        used.add(Feature.PERMISSIONS)
    return used


def project_features(agents: Iterable[Any]) -> set[Feature]:
    """Return every feature a build of ``agents`` would use."""
    used = set(SHIPPED_FEATURES)
    for agent in agents:
        used |= agent_features(agent)
    return used
