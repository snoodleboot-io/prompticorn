"""Convention file generator for Claude artifacts."""

from pathlib import Path
from typing import Any

import jinja2

from prompticorn.content.content_resolver import (
    available_convention_languages,
    read_core_convention,
    read_language_convention,
)
from prompticorn.coverage_presets import resolve_coverage_targets
from prompticorn.language_areas import area_languages, language_areas
from prompticorn.source_layouts import get_source_layout
from prompticorn.spec_values import effective_linters, register_spec_filters
from prompticorn.text_utils import strip_source_header_comments

# Project-level (language-agnostic) keys exposed to the core convention template.
# Data-system (database/orm), error_handling and layout_style are now per-folder
# spec values and are derived from the primary spec, not from project settings.
_PROJECT_TEMPLATE_KEYS = (
    "commit_style",
    "pr_size",
    "deploy_target",
)

# Keys that may appear in a folder/language spec and should be exposed as
# top-level template variables when rendering a convention file.
_SPEC_TEMPLATE_KEYS = (
    "language",
    "runtime",
    "engine",
    "package_manager",
    "test_framework",
    "linter",
    "linters",
    "formatter",
    "abstract_class_style",
    # Testing-tool selections (PRO-69) — previously collected but read by no
    # template. Exposed so conventions can render the user's actual choices.
    "test_runner",
    "mocking_library",
    "coverage_tool",
    "mutation_tool",
    "framework",
    # Language-specific identity/build selections (PRO-83) — collected via
    # config_key but previously rendered nowhere (or the convention read the
    # wrong var, e.g. shell reading runtime instead of shell_type).
    "compiler",
    "build_tool",
    "sql_dialect",
    "shell_type",
)


def _get_convention_environment() -> jinja2.Environment:
    """Build a Jinja2 environment for rendering convention templates.

    The loader is rooted at ``prompticorn/prompts`` so that convention files can
    resolve macro imports like ``{% import 'macros/coverage_targets.jinja2' %}``.

    Returns:
        Configured Jinja2 environment.
    """
    # A package path, and correctly so (PRO-166). This is the Jinja *loader
    # root*, used only to resolve `{% import 'macros/...' %}` from inside a
    # convention. The convention sources themselves are resolved through the
    # layer stack by `read_core_convention`; the macro library is template
    # machinery with no UnitKind, and Jinja needs a directory rather than a
    # resolver. Matches CoreFilesLoader, deliberately — two roots would let the
    # same import resolve differently in two places.
    prompts_dir = Path(__file__).parent.parent / "prompts"
    environment = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(prompts_dir)),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    # Conventions render multi-select answers through ``join_values`` (PRO-170).
    register_spec_filters(environment)
    return environment


def _build_template_context(spec: dict[str, Any] | None) -> dict[str, Any]:
    """Build the Jinja2 render context for a language convention from a spec.

    Spec values are exposed both as top-level variables (e.g. ``{{ language }}``)
    and via a ``config`` object (e.g. ``{{ config.abstract_class_style }}``), since
    convention templates reference both forms.

    Args:
        spec: Folder/language spec dict, or None for an empty context.

    Returns:
        Dictionary of template variables.
    """
    spec = spec or {}
    context: dict[str, Any] = {key: spec.get(key, "") for key in _SPEC_TEMPLATE_KEYS}
    # ``linters`` is seeded by init and never asked for; follow the linter
    # answer unless it was set explicitly (PRO-170).
    context["linters"] = effective_linters(spec)
    # Default abstract_class_style so the convention's conditional blocks render
    # consistently even for older specs that omit it.
    context["abstract_class_style"] = spec.get("abstract_class_style") or "interface"
    # Expose the full spec as ``config`` for templates using ``config.<field>``.
    context["config"] = {**spec, "abstract_class_style": context["abstract_class_style"]}
    # ``coverage_targets`` is the documented name for the coverage dict passed to
    # the testing/coverage macros (the templates alias the coverage *macro module*
    # as ``coverage``, so the data must use a distinct name to avoid shadowing).
    # Must be a dict. A spec may carry a coverage preset *name* (``standard``),
    # which resolves to its targets rather than silently dropping the section
    # (PRO-181); an unknown name or bad shape warns and renders no targets.
    context["coverage_targets"] = resolve_coverage_targets(spec.get("coverage"))
    # Data-system values, comma-joined like the core convention context. A
    # language convention (e.g. conventions-sql.md) references these directly, so
    # they must be present here too — the Kilo/CoreFilesLoader path already
    # injects them, and this keeps the Claude/AGENTS.md path consistent (PRO-70).
    databases = spec.get("databases") or []
    data_access = spec.get("data_access") or []
    context["databases"] = ", ".join(databases) if isinstance(databases, list) else databases
    context["data_access"] = (
        ", ".join(data_access) if isinstance(data_access, list) else data_access
    )
    # Parity with the CoreFilesLoader context (kilo/cline/cursor/copilot) so a
    # convention referencing any of these renders consistently rather than
    # StrictUndefined-crashing on one path and rendering on the other (PRO-87).
    # source_layout/error_handling derive from the spec; the project/repository
    # keys aren't available when rendering a language convention here, so they
    # default empty (generate_language_convention takes no project argument).
    context["source_layout"] = get_source_layout(
        spec.get("language", ""), spec.get("layout_style", "flat")
    )
    context["error_handling"] = spec.get("error_handling", "")
    for key in ("repository_type", "commit_style", "pr_size", "deploy_target"):
        context.setdefault(key, "")
    areas = language_areas(spec)
    context["language_areas"] = areas
    context["languages"] = area_languages(areas)
    return context


#: The core convention sources, in emission order: (heading, unit name).
CORE_CONVENTION_SECTIONS: tuple[tuple[str, str], ...] = (
    ("# System Instructions", "system"),
    ("# General Conventions", "conventions"),
    ("# Session Management", "session"),
)

#: Separator between core sections in the combined general.md.
CORE_SECTION_SEPARATOR = "\n\n---\n\n"


def generate_core_sections(
    repository_type: str = "",
    project: dict[str, Any] | None = None,
    primary_language: str = "",
    primary_spec: dict[str, Any] | None = None,
    specs: list[dict[str, Any]] | None = None,
) -> list[tuple[str, str]]:
    """Render each core convention source on its own.

    Same rendering as :func:`generate_core_convention`, but kept apart so a
    builder with a per-file size budget (Windsurf's ~12k rule cap) can place
    the sections in separate files instead of one oversize file (PRO-183).

    Args:
        repository_type: Repository type from config (e.g. 'single-language',
            'multi-language-monorepo') used to populate the core conventions.
        project: Project-level settings (commit_style, pr_size, deploy_target)
            used to populate the core conventions.
        primary_language: Primary project language, used to render the standard
            source-tree layout for that language.
        primary_spec: Primary folder/language spec. The database/orm,
            error_handling and layout_style template vars are derived from this
            spec's per-folder values (databases / data_access lists are
            comma-joined into the scalar template vars).
        specs: Every configured folder/language spec. The Repository Structure
            section lists these (folder, type/subtype, language convention) so
            a monorepo shows its real folders (PRO-180). Defaults to
            ``[primary_spec]`` for callers that only know the primary spec.

    Returns:
        ``(unit_name, text)`` per present source, where ``text`` starts with
        the section's ``# Heading``.
    """
    environment = _get_convention_environment()
    project = project or {}
    primary_spec = primary_spec or {}

    # Data-system and layout/error-handling settings are per-folder spec values.
    databases = primary_spec.get("databases") or []
    data_access = primary_spec.get("data_access") or []
    areas = language_areas(specs if specs is not None else primary_spec)

    context = {
        "repository_type": repository_type,
        "source_layout": get_source_layout(
            primary_language, primary_spec.get("layout_style", "flat")
        ),
        "databases": ", ".join(databases),
        "data_access": ", ".join(data_access),
        "error_handling": primary_spec.get("error_handling", ""),
        "language_areas": areas,
        "languages": area_languages(areas),
    }
    context.update({key: project.get(key, "") for key in _PROJECT_TEMPLATE_KEYS})

    def _render_section(text: str) -> str:
        """Render a core convention source (resolves macro imports)."""
        source = strip_source_header_comments(text)
        return environment.from_string(source).render(**context)

    sections: list[tuple[str, str]] = []
    for heading, unit_name in CORE_CONVENTION_SECTIONS:
        text = read_core_convention(unit_name)
        if text is not None:
            sections.append((unit_name, f"{heading}\n\n" + _render_section(text)))
    return sections


def generate_core_convention(
    repository_type: str = "",
    project: dict[str, Any] | None = None,
    primary_language: str = "",
    primary_spec: dict[str, Any] | None = None,
    specs: list[dict[str, Any]] | None = None,
) -> str:
    """Generate core general.md convention file.

    Combines system.md, conventions.md, and session.md into one file.

    Args:
        repository_type: Repository type from config (e.g. 'single-language',
            'multi-language-monorepo') used to populate the core conventions.
        project: Project-level settings (commit_style, pr_size, deploy_target)
            used to populate the core conventions.
        primary_language: Primary project language, used to render the standard
            source-tree layout for that language.
        primary_spec: Primary folder/language spec. The database/orm,
            error_handling and layout_style template vars are derived from this
            spec's per-folder values (databases / data_access lists are
            comma-joined into the scalar template vars).
        specs: See :func:`generate_core_sections`.

    Returns:
        Content for .claude/conventions/core/general.md
    """
    sections = generate_core_sections(
        repository_type=repository_type,
        project=project,
        primary_language=primary_language,
        primary_spec=primary_spec,
        specs=specs,
    )
    return CORE_SECTION_SEPARATOR.join(text for _, text in sections)


def generate_language_convention(language: str, spec: dict[str, Any] | None = None) -> str | None:
    """Generate language-specific convention file.

    The convention source files are Jinja2 templates that reference spec values
    (``{{ language }}``, ``{{ test_framework }}``, etc.) and macro imports. This
    renders the template with the provided spec so the generated file contains the
    user's actual choices instead of raw template syntax.

    Args:
        language: Language name (e.g., "python", "typescript", "rust")
        spec: Optional folder/language spec providing values for template
            substitution (runtime, package_manager, test_framework, linter,
            formatter, coverage, abstract_class_style). When None, the template is
            still rendered (with empty values) so no raw Jinja2 is emitted.

    Returns:
        Rendered content for .claude/conventions/languages/{language}.md, or None
        if no convention template exists for the language.
    """
    raw = read_language_convention(language)
    if raw is None:
        return None

    template_source = strip_source_header_comments(raw)
    environment = _get_convention_environment()
    context = _build_template_context(spec)
    return environment.from_string(template_source).render(**context)


def get_all_languages() -> list[str]:
    """Get list of all available language conventions.

    Returns:
        List of language names (e.g., ["python", "typescript", "rust"])
    """
    return sorted(available_convention_languages())


def _normalize_specs(
    specs: list[dict[str, Any]] | dict[str, Any] | list[str] | None,
) -> list[dict[str, Any]]:
    """Normalize the ``specs`` argument into a list of spec dicts.

    Accepts a single spec dict (single-language), a list of spec dicts
    (multi-language-monorepo), a list of bare language names (legacy callers), or
    None (all languages, no spec values).

    Args:
        specs: Spec(s) or language name(s) to generate conventions for.

    Returns:
        List of spec dicts, each containing at least a ``language`` key.
    """
    if specs is None:
        return [{"language": language} for language in get_all_languages()]
    if isinstance(specs, dict):
        return [specs]
    normalized: list[dict[str, Any]] = []
    for entry in specs:
        if isinstance(entry, str):
            normalized.append({"language": entry})
        elif isinstance(entry, dict) and entry.get("language"):
            normalized.append(entry)
    return normalized


def generate_all_conventions(
    specs: list[dict[str, Any]] | dict[str, Any] | list[str] | None = None,
    repository_type: str = "",
    project: dict[str, Any] | None = None,
) -> dict[str, str]:
    """Generate convention files for Claude.

    Args:
        specs: Language/folder spec(s) to generate conventions for. May be a single
            spec dict (single-language), a list of spec dicts
            (multi-language-monorepo), a list of language names (legacy), or None to
            generate conventions for all available languages. Spec values are
            substituted into each language convention template.
        repository_type: Repository type from config, used to populate the core
            convention (e.g. 'single-language', 'multi-language-monorepo').
        project: Project-level settings (commit_style, pr_size, deploy_target)
            used to populate the core convention. Data-system (database/orm),
            error_handling and layout_style are sourced from the primary spec.

    Returns:
        Dictionary mapping file paths to content
        Example:
        {
            ".claude/conventions/core/general.md": "# System Instructions\n...",
            ".claude/conventions/languages/python.md": "# Python Conventions\n...",
        }
    """
    output = {}

    normalized_specs = _normalize_specs(specs)
    primary_spec = normalized_specs[0] if normalized_specs else {}
    primary_language = primary_spec.get("language", "")

    # Generate core general.md
    # ``specs=None`` normalizes to *every* available language (for the
    # per-language files); the core conventions must list only configured ones.
    core_content = generate_core_convention(
        repository_type,
        project,
        primary_language,
        primary_spec,
        specs=normalized_specs if specs is not None else [],
    )
    output[".claude/conventions/core/general.md"] = core_content

    # Generate a convention per language, substituting that folder's spec values.
    # NOTE: if two folders share a language, the later spec wins (keyed by language).
    for spec in normalized_specs:
        language = spec["language"]
        lang_content = generate_language_convention(language, spec)
        if lang_content:
            output[f".claude/conventions/languages/{language}.md"] = lang_content

    return output
