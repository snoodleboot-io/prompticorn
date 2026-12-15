"""Declared per-builder capability matrix and degradation policy (PRO-114).

The single source of truth for *what each builder can express* and *what happens
when content asks for something a target cannot*. Everything here is data:
:data:`MATRIX` (feature x builder), :data:`DEFAULT_POLICY` (per feature) and
:data:`POLICY_OVERRIDES` (per builder and feature). The functions below only
query it. ``prompticorn list --capabilities`` and
``docs/reference/CAPABILITY_MATRIX.reference.md`` are rendered from it, and
``tests/unit/builders/test_capability_audit.py`` checks it against what every
builder really emits.

The matrix is keyed by *internal builder name* (the same keys as ``layouts``),
so it needs nothing from ``prompticorn.tools`` beyond the id -> builder-name
mapping. A builder row lists only the features it emits; any feature absent from
a row is :attr:`SupportLevel.UNSUPPORTED`.
"""

import warnings
from collections.abc import Iterable
from typing import Final

from prompticorn.builders.capability import Capability
from prompticorn.builders.degradation import Degradation
from prompticorn.builders.degradation_policy import DegradationPolicy
from prompticorn.builders.errors import UnsupportedFeatureError, UnsupportedFeatureWarning
from prompticorn.builders.feature import Feature
from prompticorn.builders.support_level import SupportLevel

_S = SupportLevel.SUPPORTED
_P = SupportLevel.PARTIAL
_U = SupportLevel.UNSUPPORTED

#: Human-facing label for each feature, in column order.
FEATURE_LABELS: Final[dict[Feature, str]] = {
    Feature.AGENTS: "Agents",
    Feature.SUBAGENTS: "Subagents",
    Feature.SKILLS: "Skills",
    Feature.WORKFLOWS: "Workflows / slash commands",
    Feature.RULES: "Rule files",
    Feature.GLOB_SCOPED_RULES: "Glob-scoped rules",
    Feature.ROOT_INSTRUCTIONS: "Root AGENTS.md / CLAUDE.md",
    Feature.TOOL_RESTRICTIONS: "Tool restrictions",
    Feature.PERMISSIONS: "Permissions",
}

#: Builder -> feature -> declared capability. Absent feature means UNSUPPORTED.
MATRIX: Final[dict[str, dict[Feature, Capability]]] = {
    "kilo": {
        Feature.AGENTS: Capability(_S, ".kilo/agents/"),
        Feature.SUBAGENTS: Capability(_S, ".kilo/agents/<agent>/"),
        Feature.SKILLS: Capability(_S, ".kilo/skills/"),
        Feature.WORKFLOWS: Capability(_S, ".kilo/commands/"),
        Feature.RULES: Capability(_S, ".kilo/rules/"),
        Feature.ROOT_INSTRUCTIONS: Capability(_S, "AGENTS.md"),
        Feature.TOOL_RESTRICTIONS: Capability(_S, "agent frontmatter"),
        Feature.PERMISSIONS: Capability(_S, "agent frontmatter"),
    },
    "opencode": {
        Feature.AGENTS: Capability(_S, ".opencode/agents/"),
        Feature.ROOT_INSTRUCTIONS: Capability(_S, "AGENTS.md"),
    },
    "claude": {
        Feature.AGENTS: Capability(_S, ".claude/agents/"),
        Feature.SUBAGENTS: Capability(_S, ".claude/subagents/"),
        Feature.SKILLS: Capability(_S, ".claude/skills/"),
        Feature.WORKFLOWS: Capability(
            _P, "written to .claude/workflows/, not the .claude/commands/ slash-command dir"
        ),
        Feature.RULES: Capability(_S, ".claude/conventions/"),
        Feature.ROOT_INSTRUCTIONS: Capability(_S, "CLAUDE.md"),
    },
    "cline": {
        Feature.AGENTS: Capability(_P, "concatenated into .clinerules"),
        Feature.SKILLS: Capability(_S, ".cline/skills/"),
        Feature.RULES: Capability(_P, "single .clinerules file"),
        Feature.WORKFLOWS: Capability(_P, "inlined once into .clinerules under Shared Workflows"),
        Feature.ROOT_INSTRUCTIONS: Capability(_S, "AGENTS.md"),
        Feature.TOOL_RESTRICTIONS: Capability(_P, "listed in prose, not enforced"),
    },
    "cursor": {
        Feature.AGENTS: Capability(_P, "concatenated into .cursorrules"),
        Feature.SKILLS: Capability(_S, ".cursor/skills/"),
        Feature.RULES: Capability(_P, "single .cursorrules file"),
        Feature.WORKFLOWS: Capability(_P, "inlined once into .cursorrules under Shared Workflows"),
        Feature.ROOT_INSTRUCTIONS: Capability(_S, "AGENTS.md"),
        Feature.TOOL_RESTRICTIONS: Capability(_P, "listed in prose, not enforced"),
    },
    "copilot": {
        Feature.AGENTS: Capability(_P, "concatenated into copilot-instructions.md"),
        Feature.SKILLS: Capability(_S, ".github/skills/"),
        Feature.RULES: Capability(_P, "single copilot-instructions.md file"),
        Feature.WORKFLOWS: Capability(
            _P, "inlined once into copilot-instructions.md under Shared Workflows"
        ),
        Feature.GLOB_SCOPED_RULES: Capability(_S, "applyTo frontmatter"),
        Feature.ROOT_INSTRUCTIONS: Capability(_S, "AGENTS.md"),
        Feature.TOOL_RESTRICTIONS: Capability(_P, "listed in prose, not enforced"),
    },
    "copilot_chat": {
        Feature.AGENTS: Capability(_S, ".github/agents/"),
        Feature.WORKFLOWS: Capability(_S, ".github/prompts/"),
        Feature.RULES: Capability(_S, ".github/instructions/"),
        Feature.GLOB_SCOPED_RULES: Capability(_S, "applyTo frontmatter"),
    },
    "roo": {
        Feature.AGENTS: Capability(_S, ".roomodes + .roo/rules-<mode>/"),
        Feature.SKILLS: Capability(_S, ".roo/skills/"),
        Feature.WORKFLOWS: Capability(_S, ".roo/commands/"),
        Feature.ROOT_INSTRUCTIONS: Capability(_S, "AGENTS.md"),
        Feature.TOOL_RESTRICTIONS: Capability(_P, "mapped to coarse mode groups"),
    },
    "junie": {
        Feature.AGENTS: Capability(_S, ".junie/agents/"),
        Feature.SKILLS: Capability(_S, ".junie/skills/"),
        Feature.WORKFLOWS: Capability(_S, ".junie/commands/"),
        Feature.ROOT_INSTRUCTIONS: Capability(_S, "AGENTS.md"),
        Feature.TOOL_RESTRICTIONS: Capability(_P, "mapped to coarse tool groups"),
    },
    "zed": {
        Feature.AGENTS: Capability(_P, "emitted as skills in .agents/skills/"),
        Feature.SKILLS: Capability(_S, ".agents/skills/"),
        Feature.ROOT_INSTRUCTIONS: Capability(_S, "AGENTS.md"),
    },
    "gemini": {
        Feature.AGENTS: Capability(_S, ".gemini/agents/"),
        Feature.SKILLS: Capability(_S, ".gemini/skills/"),
        Feature.WORKFLOWS: Capability(_S, ".gemini/commands/*.toml"),
        Feature.ROOT_INSTRUCTIONS: Capability(_S, "AGENTS.md"),
    },
    "amazonq": {
        Feature.AGENTS: Capability(_S, ".amazonq/cli-agents/*.json"),
        Feature.WORKFLOWS: Capability(_S, ".amazonq/prompts/"),
        Feature.RULES: Capability(_S, ".amazonq/rules/"),
    },
    "windsurf": {
        Feature.AGENTS: Capability(_P, "emitted as skills in .windsurf/skills/"),
        Feature.SKILLS: Capability(_S, ".windsurf/skills/"),
        Feature.WORKFLOWS: Capability(_S, ".windsurf/workflows/"),
        Feature.RULES: Capability(_S, ".windsurf/rules/"),
        Feature.GLOB_SCOPED_RULES: Capability(_S, "glob trigger"),
    },
    "continue": {
        Feature.AGENTS: Capability(_P, "emitted as rules in .continue/rules/"),
        Feature.WORKFLOWS: Capability(_S, ".continue/prompts/"),
        Feature.RULES: Capability(_S, ".continue/rules/"),
        Feature.GLOB_SCOPED_RULES: Capability(_S, "globs frontmatter"),
    },
    "aider": {
        Feature.RULES: Capability(_S, "CONVENTIONS.md + .aider.conf.yml"),
    },
    "codex": {
        Feature.AGENTS: Capability(_P, "emitted as skills in .agents/skills/"),
        Feature.SKILLS: Capability(_S, ".agents/skills/"),
        Feature.ROOT_INSTRUCTIONS: Capability(_S, "AGENTS.md"),
    },
    "bedrock": {
        Feature.AGENTS: Capability(_P, "system prompts in bedrock/prompts/"),
    },
}

#: Default degradation policy per feature, applied when a target is UNSUPPORTED.
DEFAULT_POLICY: Final[dict[Feature, DegradationPolicy]] = {
    Feature.AGENTS: DegradationPolicy.WARN,
    Feature.SUBAGENTS: DegradationPolicy.WARN,
    Feature.SKILLS: DegradationPolicy.WARN,
    Feature.WORKFLOWS: DegradationPolicy.WARN,
    Feature.RULES: DegradationPolicy.OMIT,
    Feature.GLOB_SCOPED_RULES: DegradationPolicy.OMIT,
    Feature.ROOT_INSTRUCTIONS: DegradationPolicy.OMIT,
    Feature.TOOL_RESTRICTIONS: DegradationPolicy.WARN,
    # A dropped permission rule loosens an agent's guardrails, so it is never
    # omitted. It warns rather than fails only because failing would make every
    # target but Kilo IDE unusable for the shipped agents that declare one.
    Feature.PERMISSIONS: DegradationPolicy.WARN,
}

#: (builder, feature) overrides of :data:`DEFAULT_POLICY`.
POLICY_OVERRIDES: Final[dict[tuple[str, Feature], DegradationPolicy]] = {
    # Aider is conventions-only by design: choosing it is already choosing to
    # lose agents, so a per-feature warning would be noise. Still announced.
    ("aider", Feature.AGENTS): DegradationPolicy.OMIT,
    ("aider", Feature.SUBAGENTS): DegradationPolicy.OMIT,
    ("aider", Feature.SKILLS): DegradationPolicy.OMIT,
    ("aider", Feature.WORKFLOWS): DegradationPolicy.OMIT,
    ("aider", Feature.TOOL_RESTRICTIONS): DegradationPolicy.OMIT,
}

_UNSUPPORTED: Final[Capability] = Capability(_U)

_BUILDER_ALIASES: Final[dict[str, str]] = {key.replace("_", ""): key for key in MATRIX}


def builder_names() -> list[str]:
    """Return every builder key declared in the matrix."""
    return list(MATRIX)


def resolve_builder(name: str) -> str | None:
    """Resolve a builder key, tolerating ``copilotchat``/``copilot-chat`` spellings."""
    key = name.lower().replace("-", "_")
    if key in MATRIX:
        return key
    return _BUILDER_ALIASES.get(key.replace("_", ""))


def capability(builder_name: str, feature: Feature) -> Capability:
    """Return the declared capability of ``builder_name`` for ``feature``.

    Raises:
        KeyError: If ``builder_name`` is not a declared builder.
    """
    return MATRIX[builder_name].get(feature, _UNSUPPORTED)


def supports(builder_name: str, feature: Feature) -> bool:
    """Whether the builder emits ``feature`` at all (fully or partially)."""
    return capability(builder_name, feature).emitted


def policy_for(builder_name: str, feature: Feature) -> DegradationPolicy:
    """Return the degradation policy for ``feature`` on ``builder_name``."""
    return POLICY_OVERRIDES.get((builder_name, feature), DEFAULT_POLICY[feature])


def degradations(builder_name: str, used: Iterable[Feature]) -> list[Degradation]:
    """Return the features in ``used`` that ``builder_name`` cannot represent.

    Results follow :class:`Feature` declaration order so output is stable.
    """
    wanted = set(used)
    lost: list[Degradation] = []
    for feature in Feature:
        if feature not in wanted or supports(builder_name, feature):
            continue
        policy = policy_for(builder_name, feature)
        verb = "omitted" if policy is DegradationPolicy.OMIT else "not supported"
        lost.append(
            Degradation(
                builder_name=builder_name,
                feature=feature,
                policy=policy,
                message=f"{FEATURE_LABELS[feature]} {verb} by {builder_name}",
            )
        )
    return lost


def enforce(builder_name: str, used: Iterable[Feature]) -> list[Degradation]:
    """Apply the degradation policy to ``used`` features and return what was lost.

    ``FAIL`` raises :class:`UnsupportedFeatureError`. ``WARN`` and ``OMIT`` both
    emit an :class:`UnsupportedFeatureWarning`, so nothing is dropped silently at
    default verbosity (Python shows each distinct message once per process).
    """
    lost = degradations(builder_name, used)
    for item in lost:
        if item.policy is DegradationPolicy.FAIL:
            raise UnsupportedFeatureError(builder_name, item.feature.value)
    for item in lost:
        warnings.warn(item.message, UnsupportedFeatureWarning, stacklevel=2)
    return lost
