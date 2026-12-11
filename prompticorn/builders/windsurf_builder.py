"""WindsurfBuilder for generating Windsurf / Cascade configuration (PRO-52).

Windsurf has no agent primitive and a hard ~12k-character budget on rules, so
each prompticorn agent is emitted as a **skill** (``.windsurf/skills/<slug>/
SKILL.md``) — skills are progressively disclosed and escape the rules budget.
Conventions go to ``.windsurf/rules/`` with Cascade ``trigger`` frontmatter.
The core is split to fit the cap (PRO-183): ``conventions-core.md`` is the
``always_on`` rule and carries as many leading core sections as fit (the system
instructions); the rest — general conventions, session management — become
``model_decision`` rules (``conventions-core-<section>[-<n>].md``) that Cascade
pulls in by description, and the always-on rule lists them. Nothing is dropped:
a section over the cap is split at headings outside code fences. Per-language
conventions are ``glob`` rules, split the same way. The fat root ``AGENTS.md``
is suppressed to stay within the 12k budget. Workflows become
``.windsurf/workflows/<slug>.md``.

Verified against docs.devin.ai/desktop/cascade/*. See the Windsurf design doc in
Linear.
"""

import warnings
from pathlib import Path

import yaml

from prompticorn.builders.base import Builder, BuildOptions
from prompticorn.builders.convention_generator import (
    CORE_SECTION_SEPARATOR,
    generate_core_sections,
    generate_language_convention,
)
from prompticorn.builders.errors import BuilderValidationError
from prompticorn.builders.junie_builder import slugify
from prompticorn.ir.models import Agent
from prompticorn.text_writer import write_text

# Language -> file extension for glob-scoped convention rules. Languages absent
# here fall back to a description-triggered (model_decision) rule.
_LANG_EXT = {
    "python": "py",
    "typescript": "ts",
    "javascript": "js",
    "go": "go",
    "rust": "rs",
    "java": "java",
    "kotlin": "kt",
    "csharp": "cs",
    "ruby": "rb",
    "php": "php",
    "swift": "swift",
    "scala": "scala",
    "elixir": "ex",
    "fsharp": "fs",
}


# Windsurf caps rule files at ~12,000 characters (per file, and the always-on
# aggregate). Rules over this are silently truncated by Windsurf.
_RULE_CHAR_LIMIT = 12000


class WindsurfRuleBudgetWarning(UserWarning):
    """Raised when an emitted Windsurf rule exceeds the ~12k character cap."""


def _warn_if_over_budget(rel_path: str, content: str) -> None:
    if len(content) > _RULE_CHAR_LIMIT:
        warnings.warn(
            f"{rel_path} is {len(content)} chars, over Windsurf's "
            f"{_RULE_CHAR_LIMIT}-char rule cap; Windsurf will truncate it. "
            "Consider trimming conventions or moving detail into skills.",
            WindsurfRuleBudgetWarning,
            stacklevel=2,
        )


def _rule(frontmatter: dict[str, object], body: str) -> str:
    """Compose a Windsurf rule file (trigger frontmatter + body)."""
    fm = yaml.safe_dump(frontmatter, sort_keys=False, allow_unicode=True).strip()
    return f"---\n{fm}\n---\n\n{body}"


# File-name slug for each core section's on-demand rule.
_CORE_SECTION_SLUGS = {"system": "system", "conventions": "general", "session": "session"}

# Room kept in the always-on rule for the index of on-demand core rules.
_CORE_INDEX_RESERVE = 1000

# Room kept in every rule for the provenance comment the build stamps under
# the frontmatter after this builder has written the file (~150 chars today;
# a release version string makes it a little longer).
_PROVENANCE_RESERVE = 400

_ALWAYS_ON_CORE_FM: dict[str, object] = {
    "trigger": "always_on",
    "description": "Core project conventions",
}


def _body_budget(frontmatter: dict[str, object]) -> int:
    """Characters left for a rule body under ``frontmatter`` within the cap."""
    return _RULE_CHAR_LIMIT - len(_rule(frontmatter, "")) - _PROVENANCE_RESERVE


def _markdown_blocks(text: str) -> list[str]:
    """Split markdown before each ``#``-``###`` heading outside a code fence.

    ``"\n".join(_markdown_blocks(text)) == text``, so a split never loses or
    reorders content.
    """
    blocks: list[str] = []
    current: list[str] = []
    in_fence = False
    for line in text.split("\n"):
        stripped = line.lstrip()
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
        elif not in_fence and current and line.startswith(("# ", "## ", "### ")):
            blocks.append("\n".join(current))
            current = []
        current.append(line)
    blocks.append("\n".join(current))
    return blocks


def _hard_split(text: str, limit: int) -> list[str]:
    """Split one oversize block by lines (and over-long lines by characters)."""
    pieces: list[str] = []
    current: str | None = None
    for line in text.split("\n"):
        while len(line) > limit:
            if current is not None:
                pieces.append(current)
                current = None
            pieces.append(line[:limit])
            line = line[limit:]
        if current is None:
            current = line
        elif len(current) + 1 + len(line) <= limit:
            current = f"{current}\n{line}"
        else:
            pieces.append(current)
            current = line
    if current is not None:
        pieces.append(current)
    return pieces


def _split_markdown(text: str, limit: int) -> list[str]:
    """Pack ``text`` into chunks of at most ``limit`` chars, cutting at headings.

    Rejoining the chunks with ``"\n"`` reproduces ``text`` exactly, unless a
    single line is itself longer than ``limit`` (that line is cut into pieces).
    """
    chunks: list[str] = []
    current: str | None = None
    for block in _markdown_blocks(text):
        for piece in _hard_split(block, limit) if len(block) > limit else [block]:
            if current is None:
                current = piece
            elif len(current) + 1 + len(piece) <= limit:
                current = f"{current}\n{piece}"
            else:
                chunks.append(current)
                current = piece
    if current is not None:
        chunks.append(current)
    return chunks


def _part_names(stem: str, count: int) -> list[str]:
    """``stem.md``, ``stem-2.md``, ... for a rule split into ``count`` parts."""
    return [f"{stem}.md" if i == 1 else f"{stem}-{i}.md" for i in range(1, count + 1)]


def _part_description(base: str, index: int, count: int) -> str:
    return base if count == 1 else f"{base} (part {index} of {count})"


def _core_rules(sections: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Lay the core sections out as Windsurf rules that each fit the cap.

    Returns ``(file_name, rule_text)`` pairs, the always-on
    ``conventions-core.md`` first. Leading sections go always-on while they fit
    (keeping room for the index of on-demand rules); everything after the
    first section that does not fit becomes ``model_decision`` rules, split at
    headings where a section alone exceeds the cap.
    """
    always_budget = _body_budget(_ALWAYS_ON_CORE_FM) - _CORE_INDEX_RESERVE
    always_on: list[str] = []
    overflow: list[tuple[str, str]] = []
    for unit, text in sections:
        candidate = CORE_SECTION_SEPARATOR.join([*always_on, text])
        if not overflow and len(candidate) <= always_budget:
            always_on.append(text)
        else:
            overflow.append((unit, text))
    if not always_on and overflow:
        # Even the first section is too big: its head stays always-on and the
        # remainder continues in an on-demand rule.
        unit, text = overflow[0]
        head, *rest = _split_markdown(text, always_budget)
        always_on.append(head)
        overflow[0] = (unit, "\n".join(rest))
        if not rest:
            overflow.pop(0)

    on_demand: list[tuple[str, str, str]] = []  # (file name, description, body)
    for unit, text in overflow:
        title = text.split("\n", 1)[0].lstrip("# ").strip() or unit
        base = f"Core project conventions: {title}"
        longest_fm: dict[str, object] = {
            "trigger": "model_decision",
            "description": f"{base} (part 99 of 99)",
        }
        parts = _split_markdown(text, _body_budget(longest_fm))
        stem = f"conventions-core-{_CORE_SECTION_SLUGS.get(unit, unit)}"
        for i, (name, part) in enumerate(zip(_part_names(stem, len(parts)), parts, strict=True), 1):
            on_demand.append((name, _part_description(base, i, len(parts)), part))

    body = CORE_SECTION_SEPARATOR.join(always_on)
    if on_demand:
        index = "\n".join(f"- `{name}` — {description}" for name, description, _ in on_demand)
        body += (
            f"{CORE_SECTION_SEPARATOR}# More Core Conventions\n\n"
            "The rest of the core conventions are on-demand rules in "
            "`.windsurf/rules/`; apply them whenever the task touches their area:\n\n"
            f"{index}"
        )
    rules = [("conventions-core.md", _rule(_ALWAYS_ON_CORE_FM, body))]
    rules += [
        (name, _rule({"trigger": "model_decision", "description": description}, part))
        for name, description, part in on_demand
    ]
    return rules


def _specs_from_config(config: dict | None) -> list[dict]:
    spec_cfg = config.get("spec") if config else None
    if isinstance(spec_cfg, list):
        return [s for s in spec_cfg if isinstance(s, dict)]
    if isinstance(spec_cfg, dict):
        return [spec_cfg]
    return []


class WindsurfBuilder(Builder):
    """Builder for Windsurf: agents-as-skills + Cascade rule conventions."""

    def build(self, agent: Agent, options: BuildOptions, config: dict | None = None) -> str:
        """Build one ``.windsurf/skills/<slug>/SKILL.md`` body for an agent."""
        self.enforce_capabilities(agent)
        errors = self.validate(agent)
        if errors:
            raise BuilderValidationError(
                errors=errors, message=f"Invalid agent '{agent.name}': {'; '.join(errors)}"
            )
        description = " ".join(agent.description.split())
        frontmatter = yaml.safe_dump(
            {"name": slugify(agent.name), "description": description},
            sort_keys=False,
            allow_unicode=True,
        ).strip()
        return f"---\n{frontmatter}\n---\n\n{agent.system_prompt}\n"

    def write_rules_files(self, output_dir: Path, config: dict | None = None) -> list[str]:
        """Write core + per-language conventions to ``.windsurf/rules/``.

        The core is laid out by :func:`_core_rules` so every rule — and the
        always-on ``conventions-core.md`` in particular — fits Windsurf's ~12k
        cap (PRO-183). Each language is a ``glob`` rule scoped to its file
        extension (``model_decision`` when the extension is unknown), split into
        parts sharing that trigger when it is over the cap. Any rule still over
        the cap raises a build warning.

        The core sources have a single variant, so minimal and verbose builds
        emit the same core rules.
        """
        rules_dir = output_dir / ".windsurf" / "rules"
        rules_dir.mkdir(parents=True, exist_ok=True)
        written: list[str] = []

        def _emit(name: str, rule_text: str) -> None:
            rel = f".windsurf/rules/{name}"
            write_text(rules_dir / name, rule_text)
            _warn_if_over_budget(rel, rule_text)
            written.append(rel)

        specs = _specs_from_config(config)
        primary_spec = specs[0] if specs else {}
        repository_type = (config.get("repository") or {}).get("type", "") if config else ""
        project = config.get("project") if config else None

        sections = generate_core_sections(
            repository_type=repository_type,
            project=project,
            primary_language=primary_spec.get("language", ""),
            primary_spec=primary_spec,
            # Every configured folder, not just the primary one (PRO-194).
            specs=specs,
        )
        for name, rule_text in _core_rules(sections):
            _emit(name, rule_text)

        seen: set[str] = set()
        for spec in specs:
            language = spec.get("language")
            if not language or language in seen:
                continue
            seen.add(language)
            lang_content = generate_language_convention(language, spec)
            if not lang_content:
                continue
            ext = _LANG_EXT.get(language)
            base = f"{language} conventions"
            fm: dict[str, object] = (
                {"trigger": "glob", "globs": f"**/*.{ext}"}
                if ext
                else {"trigger": "model_decision"}
            )
            longest = {**fm, "description": f"{base} (part 99 of 99)"}
            parts = _split_markdown(lang_content, _body_budget(longest))
            names = _part_names(f"conventions-{language}", len(parts))
            for i, (name, part) in enumerate(zip(names, parts, strict=True), 1):
                part_fm = {**fm, "description": _part_description(base, i, len(parts))}
                _emit(name, _rule(part_fm, part))

        return written

    def validate(self, agent: Agent) -> list[str]:
        """Validate an Agent for Windsurf (name, description, system prompt required)."""
        errors = []
        if not agent.name:
            errors.append("Agent name is required and must not be empty")
        if not agent.description:
            errors.append("Agent description is required and must not be empty")
        if not agent.system_prompt:
            errors.append("System prompt is required and must not be empty")
        return errors

    def get_output_format(self) -> str:
        """Return a description of the Windsurf output format."""
        return "Windsurf agent-as-skill + .windsurf/rules conventions"

    def get_tool_name(self) -> str:
        """Return the internal tool name."""
        return "windsurf"


def workflow_to_windsurf(workflow_name: str, content: str) -> str:
    """Wrap a workflow's Markdown body into a Windsurf workflow file.

    Emits only the ``description`` frontmatter (the safe, documented field);
    ``auto_execution_mode`` is intentionally omitted (under-documented).
    """
    return _rule({"description": f"{workflow_name} workflow"}, content)
