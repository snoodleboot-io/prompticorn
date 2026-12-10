"""Canonical Agent Skills ``SKILL.md`` emitter (PRO-32 / E2).

The ``<base>/skills/<name>/SKILL.md`` folder shape is identical across every tool
that supports the Agent Skills spec (Codex, Zed, Roo, Junie) and is already what
prompticorn emits for Claude/Kilo/Cline/Cursor — only the base directory differs.
This module is the single, tool-agnostic writer for that shape so each generator
supplies just its base directory.

Every emitted file is guaranteed to carry YAML frontmatter with a ``name`` and a
``description`` (PRO-7 follow-up). Frontmatter is optional to the Claude Code
Agent Skills spec — a bare markdown file still loads — but the ``description`` is
what lets the model decide *when* to auto-invoke a skill. Skills authored in the
house format carry no frontmatter, so without this synthesis they would emit
without a description and silently become manual-only (``/skill-name``). The
writer restores the trigger uniformly rather than pushing frontmatter back into
every source file.
"""

import re
from collections.abc import Sequence
from pathlib import Path
from typing import Final

from prompticorn.content.content_resolver import read_variant_unit
from prompticorn.content.unit_kind import UnitKind
from prompticorn.text_writer import write_text

# Canonical Agent Skills base directory (used by Codex/Zed/Roo/Junie).
AGENTS_SKILLS_BASE: Final[str] = ".agents"

# Description is combined with when_to_use and capped at 1,536 chars by the spec;
# a Purpose sentence is far shorter, but bound it defensively.
_DESCRIPTION_MAX: Final[int] = 500


def skill_relative_path(base_dir: str, skill_name: str) -> str:
    """Return the SKILL.md path for a skill under ``base_dir``.

    Args:
        base_dir: Tool base directory, e.g. ``".claude"`` or ``".agents"``.
        skill_name: Skill identifier.

    Returns:
        Relative path, e.g. ``".claude/skills/feature-planning/SKILL.md"``.
    """
    return f"{base_dir}/skills/{skill_name}/SKILL.md"


def _title_from_name(skill_name: str) -> str:
    """A human display label derived from the skill's directory name."""
    return skill_name.replace("-", " ").replace("_", " ").strip().title()


#: Punctuation that closes a sentence. A description that does not end in one
#: of these was cut off mid-thought. (PRO-171)
_TERMINAL_PUNCTUATION: Final[tuple[str, ...]] = (".", "!", "?")

#: A paragraph that opens with a bold label — ``**Pattern:**``,
#: ``**SLO (Service Level Objective):** What we promise`` — is a caption for the
#: block below it, not a statement of what the skill is for. (PRO-171)
_BOLD_LABEL: Final[re.Pattern[str]] = re.compile(r"^\*\*[^*]+?(?::\*\*|\*\*:)")

#: Bullet and numbered list items: fragments, never a skill's summary.
_LIST_ITEM: Final[re.Pattern[str]] = re.compile(r"^(?:[-*+]|\d+[.)])(?:\s|$)")


def _first_sentence(text: str) -> str:
    """The first sentence of ``text`` with whitespace collapsed."""
    collapsed = re.sub(r"\s+", " ", text).strip()
    return re.split(r"(?<=[.!?])\s", collapsed, maxsplit=1)[0]


def is_complete_description(text: str) -> bool:
    """Whether ``text`` reads as a finished sentence fit to trigger a skill.

    It must end in terminal punctuation, must not be a bold label, and must fit
    under the description cap without truncation. (PRO-171)
    """
    return (
        bool(text)
        and text.endswith(_TERMINAL_PUNCTUATION)
        and not _BOLD_LABEL.match(text)
        and len(text) <= _DESCRIPTION_MAX
    )


def _purpose_text(lines: list[str]) -> str:
    """The first paragraph of the ``## Purpose`` section, joined, or ``""``."""
    purpose: list[str] = []
    in_purpose = False
    for line in lines:
        stripped = line.strip()
        if stripped.lower().startswith("## purpose"):
            in_purpose = True
            continue
        if in_purpose:
            if stripped.startswith("#"):  # next section — Purpose block ended
                break
            if stripped:
                purpose.append(stripped)
            elif purpose:  # blank line after collecting text ends the block
                break
    return " ".join(purpose).strip()


def _prose_paragraphs(lines: list[str]) -> list[str]:
    """Prose paragraphs of a markdown body, each joined onto one line.

    Source prose is hard-wrapped, so a paragraph is every consecutive prose line
    up to a blank line — taking one *physical* line cut descriptions off
    mid-sentence (PRO-171). Code fences (and everything inside them), headings,
    tables, block quotes, HTML and list items end a paragraph and are never part
    of one.
    """
    paragraphs: list[str] = []
    current: list[str] = []
    in_fence = False

    def flush() -> None:
        if current:
            paragraphs.append(" ".join(current))
            current.clear()

    for line in lines:
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            flush()
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not stripped or stripped.startswith(("#", "|", ">", "<")) or _LIST_ITEM.match(stripped):
            flush()
            continue
        current.append(stripped)
    flush()
    return paragraphs


def _prose_description(lines: list[str]) -> str:
    """First sentence of the first prose paragraph that makes a description.

    Skips bold labels and paragraphs ending in ``:`` — those introduce the code
    block or list that follows rather than describe the skill. Returns ``""``
    when no paragraph yields a complete sentence.
    """
    for paragraph in _prose_paragraphs(lines):
        if _BOLD_LABEL.match(paragraph) or paragraph.endswith(":"):
            continue
        sentence = _first_sentence(paragraph)
        if is_complete_description(sentence):
            return sentence
    return ""


def _strip_frontmatter(body: str) -> str:
    """``body`` without a leading ``---`` frontmatter block, if it has one."""
    stripped = body.lstrip()
    if stripped.startswith("---"):
        end = stripped.find("\n---", 3)
        if end != -1:
            return stripped[end + 4 :]
    return body


def extract_description(skill_name: str, body: str, alternates: Sequence[str] = ()) -> str:
    """Derive a one-sentence description from a skill body.

    ``alternates`` are other renderings of the same skill — in practice the
    other variant. Verbose skill bodies carry no ``## Purpose`` section, while
    the minimal ones do, so without them a verbose build described each skill
    with whatever its first prose line happened to be: half a hard-wrapped
    sentence, or a bold label like ``**Pattern:**``. (PRO-171)

    Preference, first complete sentence wins:

    1. the ``## Purpose`` sentence of ``body``, then of each alternate;
    2. the first prose paragraph of ``body``, then of each alternate;
    3. any ``## Purpose`` text at all, bounded to the length cap;
    4. a title derived from the skill name.
    """
    sources = [_strip_frontmatter(text).splitlines() for text in (body, *alternates)]

    purposes = [_first_sentence(_purpose_text(lines)) for lines in sources]
    for sentence in purposes:
        if is_complete_description(sentence):
            return sentence

    for lines in sources:
        sentence = _prose_description(lines)
        if sentence:
            return sentence

    for sentence in purposes:
        if sentence:
            if len(sentence) > _DESCRIPTION_MAX:
                sentence = sentence[: _DESCRIPTION_MAX - 1].rstrip() + "…"
            return sentence

    return f"{_title_from_name(skill_name)} skill."


def other_variant_texts(skill_name: str, variant: str) -> list[str]:
    """The skill's other variant, as ``alternates`` for :func:`extract_description`.

    Empty when the skill has no source at all. A skill authored in one variant
    only yields that same text, which is harmless as an alternate.
    """
    other = "verbose" if variant == "minimal" else "minimal"
    text = read_variant_unit(UnitKind.SKILL, skill_name, other)
    return [text] if text else []


def _yaml_double_quote(value: str) -> str:
    """Escape a string for a YAML double-quoted scalar."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def ensure_frontmatter(skill_name: str, content: str, alternates: Sequence[str] = ()) -> str:
    """Return ``content`` guaranteed to open with ``name``/``description`` frontmatter.

    Content that already begins with a ``---`` frontmatter block is returned
    unchanged. Otherwise a synthesized block is prepended, deriving ``name`` from
    the directory and ``description`` from the body's Purpose line — or, failing
    that, from ``alternates`` (see :func:`extract_description`).
    """
    if content.lstrip().startswith("---"):
        return content

    description = extract_description(skill_name, content, alternates)
    frontmatter = (
        f"---\nname: {skill_name}\ndescription: {_yaml_double_quote(description)}\n---\n\n"
    )
    return frontmatter + content.lstrip("\n")


def write_skill(output_root: Path, base_dir: str, skill_name: str, content: str) -> str:
    """Write ``content`` to ``<output_root>/<base_dir>/skills/<skill_name>/SKILL.md``.

    Creates parent directories as needed and guarantees the emitted file carries
    ``name``/``description`` frontmatter.

    Args:
        output_root: Root output directory.
        base_dir: Tool base directory, e.g. ``".claude"`` or ``".agents"``.
        skill_name: Skill identifier.
        content: Full SKILL.md content.

    Returns:
        The written path relative to ``output_root``.
    """
    relative = skill_relative_path(base_dir, skill_name)
    destination = output_root / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    write_text(destination, ensure_frontmatter(skill_name, content))
    return relative
