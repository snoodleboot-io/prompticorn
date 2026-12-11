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
"""

from pathlib import Path

from prompticorn.ir.loaders import CoreFilesLoader
from prompticorn.text_writer import write_text

#: Core files in emission order.
CORE_KEYS = ("system", "conventions", "session")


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
