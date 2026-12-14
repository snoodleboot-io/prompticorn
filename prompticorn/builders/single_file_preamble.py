"""Core-conventions preamble for the single-file builders (PRO-172).

Cline, Cursor and Copilot each concatenate every agent into one file
(``.clinerules``, ``.cursorrules``, ``.github/copilot-instructions.md``). Those
builders used to inline the core files (system, conventions, session, language
conventions) into *every* agent block, so one build carried the same ~30k of
core text once per agent — 18 copies, 3.3 MB, for a three-persona verbose
Python build. The core now goes into the file exactly once, ahead of the agent
blocks, written by the builder's ``write_rules_files`` (which the build runs
before any agent is appended).

The same module fixes the monorepo case: language conventions are emitted for
every distinct configured language, each templated against its own spec,
rather than for ``spec[0]`` only.

Workflows had the same problem one level down: every agent block inlined the
full text of each workflow it uses, so ``feature`` appeared once per agent (18
copies) and a verbose build was still ~2.6 MB after the core was shared. The
build now appends a shared workflows section once, right after the core, and
each agent block lists its workflows by name (PRO-192).

Cline's skills had the same shape: every agent block spelled out each skill's
invocation, so a verbose build repeated ~22 KB of skill references (18 copies of
``feature-planning`` alone). The skill references now sit once in a shared
section and each agent block lists its skills by name (PRO-200).
"""

from collections.abc import Callable
from pathlib import Path

from prompticorn.builders.workflow_loader import WorkflowLoader
from prompticorn.ir.loaders import CoreFilesLoader
from prompticorn.text_writer import write_text

#: Core files in emission order.
CORE_KEYS = ("system", "conventions", "session")

#: Heading of the section that carries every workflow's text once (PRO-192).
SHARED_WORKFLOWS_HEADING = "## Shared Workflows"

#: Heading of the section that carries every skill's reference once (PRO-200).
SHARED_SKILLS_HEADING = "## Shared Skills"


def language_specs(config: dict | None) -> list[dict]:
    """The first spec for each distinct configured language, in config order.

    Handles both the single-language ``spec`` dict and the
    multi-language-monorepo ``spec`` list.
    """
    spec_cfg = config.get("spec") if config else None
    if isinstance(spec_cfg, dict):
        specs = [spec_cfg]
    elif isinstance(spec_cfg, list):
        specs = [s for s in spec_cfg if isinstance(s, dict)]
    else:
        specs = []

    seen: set[str] = set()
    distinct: list[dict] = []
    for spec in specs:
        language = spec.get("language")
        if language and language not in seen:
            seen.add(language)
            distinct.append(spec)
    return distinct


def core_sections(loader: CoreFilesLoader, config: dict | None) -> list[tuple[str, str]]:
    """``(heading, body)`` for each core file the preamble carries.

    Empty when no language is configured — the builders never emitted core
    files without one, and that is preserved.
    """
    specs = language_specs(config)
    if not config or not specs:
        return []

    sections: list[tuple[str, str]] = []
    core_files = loader.get_core_files(None, config)
    for key in CORE_KEYS:
        if key in core_files:
            sections.append((f"## {key.capitalize()}", core_files[key]))
    return sections


def language_sections(loader: CoreFilesLoader, config: dict | None) -> list[tuple[str, str, str]]:
    """``(language, heading, body)`` for every distinct configured language.

    Each language's conventions are templated against that language's own spec,
    so a monorepo's TypeScript conventions see the TypeScript runtime, not the
    Python one.
    """
    if not config:
        return []
    sections: list[tuple[str, str, str]] = []
    for spec in language_specs(config):
        language = spec["language"]
        files = loader.get_core_files(language, {**config, "spec": spec})
        body = files.get(f"conventions_{language}")
        if body is not None:
            sections.append((language, f"## {language.capitalize()} Conventions", body))
    return sections


def render_section(heading: str, body: str) -> str:
    """One ``## Heading`` block, in the shape the builders always used."""
    return f"{heading}\n\n{body}".strip()


def write_preamble(output_dir: Path, rel_path: str, preamble: str) -> list[str]:
    """Start the single output file with ``preamble``, replacing any old file.

    Writing (not appending) also means a rebuild starts from a clean file
    rather than appending a second copy of every agent to the previous one.
    When there is no preamble, any stale file is removed so the agent blocks
    the build appends next start a fresh file.
    """
    path = output_dir / rel_path
    if not preamble:
        path.unlink(missing_ok=True)
        return []
    path.parent.mkdir(parents=True, exist_ok=True)
    write_text(path, preamble)
    return [rel_path]


def workflow_heading(name: str) -> str:
    """The heading a workflow's text sits under in the shared section."""
    return f"### Workflow: {name}"


def shared_workflows_section(workflow_names: list[str], variant: str) -> str:
    """Every named workflow's full text, once, under one shared heading (PRO-192).

    Agent blocks reference these by name (:func:`workflow_references`) instead
    of inlining them. A workflow no content layer carries is left out here; the
    agent blocks still list it by name, as they always did.

    Args:
        workflow_names: Distinct workflow names, in emission order.
        variant: Variant to load (minimal/verbose).

    Returns:
        The section's markdown, or ``""`` when no workflow has content.
    """
    blocks: list[str] = []
    for name in workflow_names:
        content = WorkflowLoader.load_workflow(name, variant)
        if content:
            body = WorkflowLoader.format_workflow_content(content, include_frontmatter=False)
            blocks.append(render_section(workflow_heading(name), body))
    if not blocks:
        return ""
    intro = (
        "Agents below name the workflows they follow; each workflow's steps are defined once here."
    )
    return "\n\n".join([SHARED_WORKFLOWS_HEADING, intro, *blocks])


def workflow_references(workflow_names: list[str]) -> str:
    """An agent block's ``## Workflows`` section: names only (PRO-192).

    The workflow text lives once in the shared section ahead of the agent
    blocks, so each agent block only points at it.
    """
    lines = [
        "## Workflows",
        "",
        "Follow these workflows, defined under Shared Workflows earlier in this file:",
        "",
    ]
    lines += [f"- `{name}`" for name in workflow_names]
    return "\n".join(lines)


def skill_heading(name: str) -> str:
    """The heading a skill's reference sits under in the shared section."""
    return f"### Skill: {name}"


def shared_skills_section(skill_names: list[str], invocation: Callable[[str], str]) -> str:
    """Every named skill's reference, once, under one shared heading (PRO-200).

    Agent blocks list their skills by name (:func:`skill_references`) instead of
    repeating each reference per agent.

    Args:
        skill_names: Distinct skill names, in emission order.
        invocation: Maps a skill name to the tool's invocation line.

    Returns:
        The section's markdown, or ``""`` when there are no skills.
    """
    if not skill_names:
        return ""
    intro = "Agents below name the skills they use; how to invoke each skill is defined once here."
    blocks = [render_section(skill_heading(name), invocation(name)) for name in skill_names]
    return "\n\n".join([SHARED_SKILLS_HEADING, intro, *blocks])


def skill_references(skill_names: list[str], hint: str = "") -> str:
    """An agent block's ``## Skills`` section: names only (PRO-200).

    ``hint`` is one short line on how to invoke a skill, so the block stays
    readable on its own; the per-skill references live in the shared section.
    """
    lines = [
        "## Skills",
        "",
        "Use these skills, defined under Shared Skills earlier in this file:",
        "",
    ]
    if hint:
        lines += [hint, ""]
    lines += [f"- `{name}`" for name in skill_names]
    return "\n".join(lines)


def append_section(output_dir: Path, rel_path: str, section: str) -> list[str]:
    """Append ``section`` to the single output file, creating it if needed.

    Runs after :func:`write_preamble` and before any agent block is appended,
    so the section lands between the core preamble and the agents (PRO-192).

    Returns:
        ``[rel_path]`` when something was written, else ``[]``.
    """
    if not section:
        return []
    path = output_dir / rel_path
    if path.exists():
        existing = path.read_text(encoding="utf-8")
        write_text(path, f"{existing}\n\n{section}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        write_text(path, section)
    return [rel_path]
