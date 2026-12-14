"""Which capability-matrix features a piece of content actually uses (PRO-114)."""

from collections.abc import Callable, Mapping
from typing import Any

from prompticorn.builders.feature import Feature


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


def content_features(
    agents: Mapping[str, Any], resolve: Callable[[str, Any], Any] | None = None
) -> set[Feature]:
    """Return the content-level features a build of ``agents`` actually emits.

    ``agents`` maps registry key to ``Agent``. Skills and workflows live in the
    mapping registries rather than on the IR model, so ``resolve(key, agent)``
    must return the agent as the build sees it (language-filtered); without it
    the agent's own declared lists are read. Rules and the root doc are used
    whenever at least one primary agent is in scope. Glob-scoped rules are
    never used: no shipped content declares one.
    """
    used: set[Feature] = set()
    for key, agent in agents.items():
        seen = resolve(key, agent) if resolve else agent
        if getattr(seen, "skills", None):
            used.add(Feature.SKILLS)
        if getattr(seen, "workflows", None):
            used.add(Feature.WORKFLOWS)
    if any("/" not in key for key in agents):
        used |= {Feature.AGENTS, Feature.RULES, Feature.ROOT_INSTRUCTIONS}
    return used


def project_features(
    agents: Mapping[str, Any], resolve: Callable[[str, Any], Any] | None = None
) -> set[Feature]:
    """Return every feature a build of ``agents`` would use."""
    used = content_features(agents, resolve)
    for agent in agents.values():
        used |= agent_features(agent)
    return used
