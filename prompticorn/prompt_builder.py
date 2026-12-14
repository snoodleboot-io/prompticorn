"""Builder wrapper to generate tool-specific configs from bundled IR agents."""

import json
import warnings
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import yaml

from prompticorn.agent_registry.registry import Registry
from prompticorn.artifact.package_version import bundled_version
from prompticorn.builders.agents_md import generate_agents_md
from prompticorn.builders.base import BuildOptions
from prompticorn.builders.capabilities import enforce, resolve_builder
from prompticorn.builders.capability_usage import content_features
from prompticorn.builders.claude_md import (
    NO_PERSONA_LABEL,
    UNIVERSAL_ONLY_LABEL,
    generate_claude_md,
)
from prompticorn.builders.convention_generator import generate_all_conventions
from prompticorn.builders.factory import BuilderFactory
from prompticorn.builders.layouts import get_layout
from prompticorn.builders.skill_emitter import ensure_frontmatter, other_variant_texts
from prompticorn.builders.template_handlers.primary_agents_handler import PrimaryAgentsHandler
from prompticorn.content.content_resolver import default_resolver, read_variant_unit
from prompticorn.content.errors import (
    AmbiguousPatchTargetError,
    ContentError,
    MalformedConfigurationError,
    PatchMatchedNothingError,
    PatchTargetMissingError,
    RequiredSlotUnfilledError,
    UndeclaredSlotError,
)
from prompticorn.content.unit_kind import UnitKind
from prompticorn.ir.loaders.agent_skill_mapping_loader import AgentSkillMappingLoader
from prompticorn.ir.loaders.language_skill_mapping_loader import LanguageSkillMappingLoader
from prompticorn.ir.models.agent import Agent
from prompticorn.personas import PersonaFilter, PersonaRegistry
from prompticorn.personas.registry import config_file_naming
from prompticorn.provenance.provenance_emitter import GENERATED_UNIT_PREFIX, ProvenanceEmitter
from prompticorn.provenance.unit_origins import UnitOrigins
from prompticorn.text_writer import write_text
from prompticorn.tools import builder_dispatch
from prompticorn.trace import TRACE_DIRECTORY, TRACE_FILENAME, TraceBuilder


class MissingSkillWarning(UserWarning):
    """Raised when an agent maps to a skill that has no SKILL.md on disk."""


def _dedupe_preserve_order(*lists: list[str] | None) -> list[str]:
    """Union the given lists, keeping first-seen order and dropping duplicates."""
    seen: set[str] = set()
    result: list[str] = []
    for lst in lists:
        for item in lst or []:
            if item not in seen:
                seen.add(item)
                result.append(item)
    return result


#: Errors a per-item handler must never turn into a logged line and carry on
#: from. Each means the *configuration* is wrong, not that one agent had a bad
#: moment: a malformed configuration document, a slot contract whose body and
#: declaration disagree, or a patch whose anchor is gone. Swallowing one of
#: these produces a build that exits 0 having silently omitted a file, which is
#: the failure mode PRO-165 narrowed the persona-filtering catch to avoid.
#:
#: Both halves of this list were added because an end-to-end test caught the
#: swallow: PRO-118's required slot and PRO-119's missing anchor each raised
#: correctly and were each logged away. A unit test on the raising code would
#: have passed in both cases. (PRO-118, PRO-119)
_FAIL_LOUD = (
    MalformedConfigurationError,
    UndeclaredSlotError,
    RequiredSlotUnfilledError,
    PatchTargetMissingError,
    AmbiguousPatchTargetError,
    PatchMatchedNothingError,
)


def _never_swallow(error: BaseException) -> None:
    """Re-raise ``error`` if it is one the build must not continue past.

    Called at the top of the broad per-item handlers. They stay broad on
    purpose — one unbuildable agent should not lose the other twenty-six — but
    "broad" must not extend to a wrong configuration, which affects every item
    and will affect the next run too.
    """
    if isinstance(error, _FAIL_LOUD):
        raise error


def _describe_personas(config: dict | None) -> str:
    """Human-readable persona line for the CLAUDE.md header.

    Reads ``active_personas`` — the key the CLI actually writes. The previous
    code read ``config.get("persona")``, singular, which the CLI never sets, so
    the default fired every time and every generated CLAUDE.md claimed
    "Persona: Software Engineer" no matter what was selected. (PRO-160)

    A deprecated alias is named after the persona it resolves to, not after
    itself: stamping "Software Engineer (Fullstack)" into the document would keep
    advertising an id that is on its way out, and would describe the build as
    something other than what was built. (PRO-159)

    The label must describe what :meth:`PromptBuilder.build` actually does with
    the selection, which turns on ``None`` versus empty: an explicit
    ``active_personas: null`` switches filtering off and builds every agent,
    while an empty list — or no key, or no config — filters down to the
    universal agents alone. Both used to read "all agents". (PRO-190)

    Names are de-duplicated after alias resolution, keeping first-seen order:
    an alias selected alongside the persona it resolves to is one persona —
    :class:`PersonaFilter` already builds it once — and listing it twice read
    as two. (PRO-191)

    Falls back to the raw ids if the registry will not load, since a cosmetic
    header must never fail a build.
    """
    if config and "active_personas" in config and config["active_personas"] is None:
        return NO_PERSONA_LABEL
    selected = (config or {}).get("active_personas") or []
    if not selected:
        return UNIVERSAL_ONLY_LABEL

    try:
        registry = PersonaRegistry.from_resolver()
        source = config_file_naming(selected)
        resolved = [registry.resolve_persona(name, source=source) for name in selected]
        names = [registry.get_display_name(name) for name in dict.fromkeys(resolved)]
    except (ContentError, KeyError, OSError, yaml.YAMLError):
        names = list(selected)
    return ", ".join(dict.fromkeys(names))


class PromptBuilder:
    """Builder that uses bundled IR-format agents with Phase 2A builders.

    Supports language-based filtering of skills and workflows via the
    language_skill_mapping.yaml registry. Skills and workflows are filtered
    based on the project's language and the agent/subagent combination.
    """

    def __init__(self, tool_name: str):
        """Initialize builder for a specific tool.

        Args:
            tool_name: Tool name ('kilo', 'cline', 'claude', 'copilot', 'cursor')
        """
        self.tool_name = tool_name
        self.builder = BuilderFactory.get_builder(tool_name)
        self.layout = get_layout(tool_name)

        # Agents come from resolved content, not a directory. (PRO-106)
        self.registry = Registry.from_resolver()

        # Mappings come from the resolver — no consumer needs to know where they
        # live on disk. (PRO-106)
        try:
            self.language_skill_loader = LanguageSkillMappingLoader.from_resolver()
        except (FileNotFoundError, ContentError):
            self.language_skill_loader = None

        try:
            self.agent_skill_loader = AgentSkillMappingLoader.from_resolver()
        except (FileNotFoundError, ContentError):
            self.agent_skill_loader = None

    @staticmethod
    def _extract_language_from_config(config: dict[str, Any] | None) -> str | None:
        """Extract primary language from config.

        Handles both single-language and multi-language-monorepo configurations.

        Args:
            config: Project configuration

        Returns:
            Primary language string, or None if not found
        """
        if not config:
            return None

        spec = config.get("spec")

        if spec is None:
            return None
        elif isinstance(spec, dict):
            # Single-language repo: spec is a dict with 'language' key
            return spec.get("language")
        elif isinstance(spec, list) and len(spec) > 0:
            # Multi-language-monorepo: spec is a list of folder specs
            # Use first folder's language as primary language
            return spec[0].get("language")
        else:
            return None

    @staticmethod
    def _extract_all_languages_from_config(config: dict[str, Any] | None) -> list[str] | None:
        """Extract all selected languages from config.

        Args:
            config: Project configuration

        Returns:
            List of language strings, or None if not found
        """
        if not config:
            return None

        spec = config.get("spec")

        if spec is None:
            return None
        elif isinstance(spec, dict):
            lang = spec.get("language")
            return [lang] if lang else None
        elif isinstance(spec, list) and len(spec) > 0:
            langs = [folder.get("language") for folder in spec if folder.get("language")]
            return langs if langs else None
        else:
            return None

    @staticmethod
    def _extract_all_specs_from_config(
        config: dict[str, Any] | None,
    ) -> list[dict[str, Any]] | None:
        """Extract all language/folder specs from config.

        Unlike :meth:`_extract_all_languages_from_config`, this returns the full
        spec dicts (runtime, package_manager, test_framework, linter, formatter,
        coverage, ...) so convention templates can be populated with the user's
        actual choices.

        Args:
            config: Project configuration

        Returns:
            List of spec dicts, or None if no usable spec is present.
        """
        if not config:
            return None

        spec = config.get("spec")

        if isinstance(spec, dict) and spec.get("language"):
            return [spec]
        elif isinstance(spec, list):
            specs = [
                folder for folder in spec if isinstance(folder, dict) and folder.get("language")
            ]
            return specs if specs else None
        return None

    def build(
        self, output: Path, config: dict[str, Any] | None = None, dry_run: bool = False
    ) -> list[str]:
        """Build tool-specific outputs from bundled IR agents.

        Filters skills and workflows based on the project's language (if specified
        in config) using the language_skill_mapping.yaml registry.

        Args:
            output: Output directory path
            config: Project configuration with optional keys:
                - 'variant': 'minimal' or 'verbose' (default: 'minimal')
                - 'spec': dict with optional 'language' key
            dry_run: If True, don't write files (preview only)

        Returns:
            List of action strings describing what was created
        """
        actions = []

        # Get variant and language from config
        variant = config.get("variant", "minimal") if config else "minimal"
        language = self._extract_language_from_config(config)

        # Get all agents from registry
        all_agents = self.registry.get_all_agents()

        # Persona-based filtering: Only build agents for selected personas
        active_personas = config.get("active_personas", []) if config else []

        if active_personas is not None:
            # Load persona registry and filter agents
            try:
                persona_registry = PersonaRegistry.from_resolver()
                persona_filter = PersonaFilter(
                    persona_registry,
                    active_personas,
                    source=config_file_naming(active_personas),
                )

                # Get enabled agents for selected personas
                enabled_agent_names = persona_filter.get_enabled_agents()

                # Filter all_agents to only include enabled agents
                # Keep only top-level agents that are enabled (subagents inherit parent status)
                filtered_agents = {}
                for agent_key, agent in all_agents.items():
                    if "/" in agent_key:
                        # Subagent - check if parent is enabled
                        parent_name = agent_key.split("/")[0]
                        if parent_name in enabled_agent_names:
                            filtered_agents[agent_key] = agent
                    else:
                        # Top-level agent - check if enabled
                        if agent_key in enabled_agent_names:
                            filtered_agents[agent_key] = agent

                all_agents = filtered_agents

                # Log persona filtering info
                actions.append(f"ℹ Persona filtering: {len(active_personas)} persona(s) selected")
                actions.append(
                    f"ℹ Building {len([k for k in all_agents.keys() if '/' not in k])} primary agents (from {len(enabled_agent_names)} enabled)"
                )
            except KeyError as e:
                # Narrowed from `except Exception` (PRO-165). The broad catch was
                # defensible while the persona data was a bundled file valid by
                # construction: the only thing that could realistically go wrong
                # was a selection naming a persona that does not exist, and
                # carrying on unfiltered is the long-standing answer to that.
                #
                # Since PRO-117 a project layer can supply personas.yaml, so
                # "persona filtering failed" also covered a malformed override —
                # and the fallback for that is to emit every agent and every
                # skill, exit 0, with one ⚠ line buried in an action list of
                # ninety. A build that quietly produced 26 agents and 88 skills
                # where 15 and 51 were asked for reported success for output
                # nobody requested.
                #
                # So only KeyError — a selection that does not match otherwise
                # valid data — is tolerated here. A document that is present and
                # wrong raises MalformedConfigurationError from
                # PersonaRegistry.from_resolver, which is not caught anywhere and
                # names the offending file and the layer it came from.
                actions.append(f"⚠ Persona filtering failed ({e}), building all agents")

        self._enforce_content_capabilities(all_agents, language)

        # Collect all unique skills from all agents (including subagents)
        all_skills_written = set()
        all_files_written = set()  # Track unique files for Claude deduplication

        # Every path this build emits, relative to ``output``. The
        # {{PRIMARY_AGENTS_LIST}} pass is confined to these files — it must never
        # walk the output root, which for `prompticorn switch` is the user's whole
        # repository. (PRO-137)
        emitted: set[str] = set()

        # Each emitted path mapped to the unit it was generated from, for the
        # provenance pass at the end of the build. Recorded here rather than
        # derived later because the write sites are the only place that knows
        # it: by the time a path is in ``emitted`` it is just a string. (PRO-112)
        attribution: dict[str, str] = {}

        # Track primary agents being built (for AGENTS.md)
        primary_agents_built = []

        # Per-agent build outputs, for layouts that emit an aggregate file (Roo).
        built_agent_outputs: list[Any] = []

        # For Kilo, write core convention files to .kilo/rules/ before building agents
        rules_files_written = []
        if self.layout.writes_rules and not dry_run:
            try:
                rules_files_written = self.builder.write_rules_files(output, config)
                emitted.update(rules_files_written)
                attribution.update(
                    dict.fromkeys(rules_files_written, f"{GENERATED_UNIT_PREFIX}/rules")
                )
                actions.extend([f"✓ {f}" for f in rules_files_written])
            except Exception as e:
                _never_swallow(e)
                actions.append(f"✗ Failed to write rules files: {e}")

        # Single-file layouts (Cline, Cursor, Copilot): each workflow's text goes
        # into the file once, after the core and before any agent block, and the
        # agent blocks list workflows by name. Inlining them per agent put 18
        # copies of ``feature`` in one verbose .cursorrules (PRO-192).
        if self.layout.shares_workflows and not dry_run:
            try:
                shared_files = self.builder.write_shared_workflows(
                    output, self._shared_workflow_names(all_agents, language), variant
                )
                emitted.update(shared_files)
                actions.extend([f"✓ {f}" for f in shared_files if f not in rules_files_written])
            except Exception as e:
                _never_swallow(e)
                actions.append(f"✗ Failed to write shared workflows: {e}")

        # Cline: each skill's reference goes into the file once, after the
        # shared workflows, and agent blocks list skills by name (PRO-200).
        if self.layout.shares_skills and not dry_run:
            try:
                shared_files = self.builder.write_shared_skills(
                    output, self._shared_skill_names(all_agents, language)
                )
                emitted.update(shared_files)
                actions.extend([f"✓ {f}" for f in shared_files if f not in rules_files_written])
            except Exception as e:
                _never_swallow(e)
                actions.append(f"✗ Failed to write shared skills: {e}")

        # Build each top-level agent (skip subagents, they're included in parent)
        for agent_name, agent in all_agents.items():
            if "/" in agent_name:  # Skip subagents for agent file generation
                continue

            # Track this primary agent for AGENTS.md
            primary_agents_built.append(
                {"name": agent_name, "description": agent.description or f"Agent: {agent_name}"}
            )

            try:
                # Filter agent for language before building
                filtered_agent = self._filter_agent_for_language(agent, language)

                # Build with specified variant
                options = BuildOptions(
                    variant=variant,
                    agent_name=agent_name,
                )

                output_content = self.builder.build(filtered_agent, options, config)
                built_agent_outputs.append(output_content)

                # Write output
                if not dry_run:
                    written = self._write_output(output, agent_name, output_content)
                    emitted.update(written)
                    attribution.update(
                        dict.fromkeys(written, f"{UnitKind.AGENT.value}/{agent_name}")
                    )
                    # Deduplicate file reports (especially for Claude workflows)
                    new_files = [f for f in written if f not in all_files_written]
                    all_files_written.update(written)
                    actions.extend([f"✓ {f}" for f in new_files])

                # Build subagents as separate files under .kilo/agents/{agent_name}/{subagent}.md
                if agent.subagents and not dry_run and self.layout.writes_subagents:
                    for subagent_name in agent.subagents:
                        try:
                            # Load actual subagent from registry
                            subagent_key = f"{agent_name}/{subagent_name}"
                            if subagent_key in all_agents:
                                subagent = all_agents[subagent_key]

                                # Filter subagent for language
                                filtered_subagent = self._filter_agent_for_language(
                                    subagent, language, agent_name=subagent_key
                                )

                                # Build subagent with variant
                                subagent_options = BuildOptions(
                                    variant=variant,
                                    agent_name=subagent_key,
                                )

                                subagent_output = self.builder.build(
                                    filtered_subagent, subagent_options, config
                                )

                                # Write to .kilo/agents/{agent_name}/{subagent_name}.md
                                subagent_files = self._write_subagent_output(
                                    output, agent_name, subagent_name, subagent_output
                                )
                                emitted.update(subagent_files)
                                subagent_unit = (
                                    f"{UnitKind.SUBAGENT.value}/{agent_name}/"
                                    f"{subagent_name}/{variant}"
                                )
                                attribution.update(dict.fromkeys(subagent_files, subagent_unit))
                                actions.extend([f"✓ {f}" for f in subagent_files])
                        except Exception as e:
                            _never_swallow(e)
                            actions.append(
                                f"✗ Failed to build subagent {agent_name}/{subagent_name}: {e}"
                            )

            except Exception as e:
                _never_swallow(e)
                actions.append(f"✗ Failed to build {agent_name}: {e}")

        # Now collect and write skills from ALL agents (including subagents).
        # Skills live in the agent/language mapping registries, not the raw IR
        # model (whose .skills is empty for most agents), so gate on the FILTERED
        # agent's skills — otherwise the SKILL.md files an agent's markdown table
        # references would never be written, leaving dangling links.
        if not dry_run:
            for agent_name, agent in all_agents.items():
                try:
                    # Filter agent for language before writing skills
                    filtered_agent = self._filter_agent_for_language(
                        agent, language, agent_name=agent_name
                    )
                    if not filtered_agent.skills:
                        continue
                    skill_files = self._write_skill_files(
                        output, agent_name, filtered_agent, variant
                    )
                    emitted.update(skill_files)
                    attribution.update(skill_files)
                    for skill_file in skill_files:
                        if skill_file not in all_skills_written:
                            actions.append(f"✓ {skill_file}")
                            all_skills_written.add(skill_file)
                except Exception as e:
                    _never_swallow(e)
                    actions.append(f"✗ Failed to write skills for {agent_name}: {e}")

        # Write workflows (for tools that use separate workflow files like Kilo).
        # As with skills above, workflows live in the agent/language mapping
        # registries rather than the raw IR model, so gate on the FILTERED agent.
        # Gating on the raw ``agent.workflows`` skipped every agent whose IR
        # declares none — which is most of them — dropping 19 of 32 workflows for
        # each non-Claude builder. The Claude path was unaffected because it emits
        # workflows from inside the builder, against the already-filtered agent.
        # (PRO-139; the workflow-side counterpart of PRO-62.)
        all_workflows_written = set()
        if not dry_run and self.layout.writes_workflows:
            for agent_name, agent in all_agents.items():
                try:
                    # Filter agent for language before writing workflows
                    filtered_agent = self._filter_agent_for_language(
                        agent, language, agent_name=agent_name
                    )
                    if filtered_agent.workflows:
                        workflow_files = self._write_workflow_files(
                            output, agent_name, filtered_agent, variant
                        )
                        emitted.update(workflow_files)
                        attribution.update(workflow_files)
                        for workflow_file in workflow_files:
                            if workflow_file not in all_workflows_written:
                                actions.append(f"✓ {workflow_file}")
                                all_workflows_written.add(workflow_file)
                except Exception as e:
                    _never_swallow(e)
                    actions.append(f"✗ Failed to write workflows for {agent_name}: {e}")

        # Generate root AGENTS.md or CLAUDE.md file (only for primary agents in scope)
        if not dry_run:
            try:
                if self.layout.emits_claude_md:
                    # Generate CLAUDE.md for Claude
                    persona_label = _describe_personas(config)
                    claude_md_content = generate_claude_md(primary_agents_built, persona_label)
                    claude_md_path = output / "CLAUDE.md"
                    write_text(claude_md_path, claude_md_content)
                    emitted.add("CLAUDE.md")
                    attribution["CLAUDE.md"] = f"{GENERATED_UNIT_PREFIX}/claude-md"
                    actions.append("✓ CLAUDE.md")

                    # Generate convention files for Claude (only selected languages)
                    try:
                        selected_specs = self._extract_all_specs_from_config(config)
                        repository_type = (
                            (config.get("repository") or {}).get("type", "") if config else ""
                        )
                        project = config.get("project") if config else None
                        conventions = generate_all_conventions(
                            selected_specs, repository_type, project
                        )
                        for file_path_str, content_str in conventions.items():
                            full_path = output / file_path_str
                            full_path.parent.mkdir(parents=True, exist_ok=True)
                            write_text(full_path, content_str)
                            emitted.add(file_path_str)
                            # A convention file is assembled from a spec rather
                            # than copied from one authored unit, so it has no
                            # single ``convention/...`` id to name.
                            attribution[file_path_str] = f"{GENERATED_UNIT_PREFIX}/conventions"
                        actions.append(f"✓ {len(conventions)} convention files")
                    except Exception as conv_error:
                        actions.append(f"⚠ Failed to generate conventions: {conv_error}")
                elif self.layout.emits_agents_md:
                    # Generate self-contained AGENTS.md for other tools: routing
                    # index + inlined core conventions (sourced from the primary spec).
                    selected_specs = self._extract_all_specs_from_config(config)
                    primary_spec = selected_specs[0] if selected_specs else {}
                    repository_type = (
                        (config.get("repository") or {}).get("type", "") if config else ""
                    )
                    project = config.get("project") if config else None
                    agents_md_content = generate_agents_md(
                        primary_agents_built,
                        repository_type=repository_type,
                        project=project,
                        primary_language=primary_spec.get("language", ""),
                        primary_spec=primary_spec,
                        language_specs=selected_specs,
                    )
                    agents_md_path = output / "AGENTS.md"
                    write_text(agents_md_path, agents_md_content)
                    emitted.add("AGENTS.md")
                    attribution["AGENTS.md"] = f"{GENERATED_UNIT_PREFIX}/agents-md"
                    actions.append("✓ AGENTS.md")
            except Exception as e:
                file_name = self.layout.root_doc_filename()
                actions.append(f"⚠ Failed to generate {file_name}: {e}")

        # Emit any aggregate file built from all agents (e.g. Roo's .roomodes).
        if not dry_run:
            try:
                for finalized in self.layout.finalize(output, built_agent_outputs, config):
                    emitted.add(finalized)
                    # An aggregate built from every agent, so no one unit owns it.
                    stem = Path(finalized).name.lstrip(".")
                    attribution[finalized] = f"{GENERATED_UNIT_PREFIX}/{stem}"
                    actions.append(f"✓ {finalized}")
            except Exception as e:
                actions.append(f"⚠ Failed to finalize output: {e}")

        # Resolve legacy {{PRIMARY_AGENTS_LIST}} in the files this build emitted.
        # The IR-based builders (gemini/roo/zed/junie/codex/amazonq/windsurf/
        # continue/copilot-chat) emit the orchestrator's system prompt and skill
        # files verbatim, so unlike the Claude/Cline/Cursor/Copilot path they never
        # run the substitution. Resolving here — after every file is written —
        # covers agent, skill and workflow files uniformly and is a no-op for
        # builders that already substituted (the token is gone). (PRO-72)
        if not dry_run:
            self._resolve_primary_agents_token(output, config, emitted)

            # Provenance goes last, and it must: the token pass above rewrites
            # files that are already on disk, so a digest taken before it would
            # describe bytes that no longer exist. (PRO-112)
            try:
                for provenance_file in self._emit_provenance(output, attribution):
                    emitted.add(provenance_file)
                    actions.append(f"✓ {provenance_file}")
            except OSError as e:
                actions.append(f"⚠ Failed to write provenance: {e}")

            # The trace describes resolution, not output bytes, so it has no
            # ordering constraint with the passes above. (PRO-120)
            try:
                self._emit_resolution_trace(output)
            except OSError as e:
                actions.append(f"⚠ Failed to write resolution trace: {e}")

        # Only knowable once every unit has been resolved: a patch is not
        # unused until there is nothing left for it to be used on. Raised, not
        # logged — a glob that silently matches nothing is how a patch rots
        # after an upstream rename, which is the whole reason the check exists.
        # (PRO-119)
        from prompticorn.content.content_resolver import default_resolver

        default_resolver().patches.verify_all_matched()

        return actions

    def _emit_resolution_trace(self, output: Path) -> None:
        """Write ``.prompticorn/resolution.json`` for the stack this build read."""
        trace = TraceBuilder(default_resolver(), bundled_version().render()).build()
        trace.write(output / TRACE_DIRECTORY / TRACE_FILENAME)

    def _emit_provenance(self, output: Path, attribution: dict[str, str]) -> list[str]:
        """Header the emitted files and write ``.prompticorn/provenance.json``.

        Args:
            output: Build root. Attribution keys are relative to it.
            attribution: Emitted path to the unit id it was generated from.

        Returns:
            The paths the provenance pass itself wrote.
        """
        # Origins come from the resolver this build read through, so a header's
        # ``layer`` is the same answer the lock records for the same unit rather
        # than a constant that contradicts it (PRO-165). Read here rather than
        # captured in ``__init__`` because the CLI installs the project's layer
        # stack for the length of one command.
        origins = UnitOrigins.from_resolver(default_resolver(), bundled_version().render())
        return ProvenanceEmitter(origins=origins).emit(output, attribution)

    def _resolve_primary_agents_token(
        self, output: Path, config: dict[str, Any] | None, emitted: Iterable[str]
    ) -> None:
        """Replace any literal ``{{PRIMARY_AGENTS_LIST}}`` in emitted files.

        Computes the list once (it depends on the config's active personas) and
        rewrites only files that actually contain the token, via plain string
        replacement — never a Jinja re-render, so literal ``{{ }}`` in code
        examples is untouched.

        ``emitted`` is the set of paths this build wrote, relative to ``output``.
        Only those are considered. It must never walk ``output`` itself: callers
        pass the repository root (``prompticorn switch`` uses ``Path(".")``), so
        an ``rglob`` there rewrites the user's own source files — any file merely
        *mentioning* the token, including this module and the source agent
        templates, whose placeholder would be destroyed and the emitted agent list
        silently frozen. (PRO-137)

        The replacement is a multi-line markdown bullet list. In a markdown/YAML
        body those newlines are harmless, but a builder that embeds the token
        inside a **JSON string** (Amazon Q's agent ``prompt``) already escaped the
        placeholder via ``json.dumps``; substituting the raw value there would
        inject unescaped control characters and corrupt the JSON. So the value is
        JSON-escaped for ``.json`` files (PRO-80).
        """
        token = "{{PRIMARY_AGENTS_LIST}}"
        value: str | None = None
        for relative in sorted(set(emitted)):
            path = output / relative
            if not path.is_file():
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            if token not in text:
                continue
            if value is None:
                value = PrimaryAgentsHandler().handle("PRIMARY_AGENTS_LIST", config or {})
            # In .json the token sits inside an already-escaped JSON string; escape
            # the replacement to match (json.dumps(...)[1:-1] = the escaped inner
            # content, without the surrounding quotes).
            replacement = json.dumps(value)[1:-1] if path.suffix == ".json" else value
            write_text(path, text.replace(token, replacement))

    def _shared_workflow_names(
        self, all_agents: dict[str, Agent], language: str | None
    ) -> list[str]:
        """Distinct workflows across the top-level agents, in first-use order.

        Resolved through :meth:`_filter_agent_for_language` exactly as the agent
        loop does, so the shared section carries every workflow an agent block
        references, and nothing more (PRO-192).

        Args:
            all_agents: Agents in scope for this build, keyed by registry name.
            language: Primary language code, or None.

        Returns:
            Workflow names, each once.
        """
        names: dict[str, None] = {}
        for agent_name, agent in all_agents.items():
            if "/" in agent_name:
                continue
            names.update(dict.fromkeys(self._filter_agent_for_language(agent, language).workflows))
        return list(names)

    def _enforce_content_capabilities(self, all_agents: dict[str, Agent], language: str | None):
        """Apply the degradation policy to skills, workflows and rules this target drops.

        Agent-level features are enforced inside each builder's ``build()``; this
        covers the content the layouts drop without asking the builder. Runs on
        dry runs too, so a ``fail`` policy stops the build before any write.
        """
        key = resolve_builder(self.builder.get_tool_name())
        if key is None:
            return
        used = content_features(
            all_agents,
            lambda name, agent: self._filter_agent_for_language(agent, language, agent_name=name),
        )
        enforce(key, used)

    def _shared_skill_names(self, all_agents: dict[str, Agent], language: str | None) -> list[str]:
        """Distinct skills across the top-level agents, in first-use order (PRO-200)."""
        names: dict[str, None] = {}
        for agent_name, agent in all_agents.items():
            if "/" in agent_name:
                continue
            names.update(dict.fromkeys(self._filter_agent_for_language(agent, language).skills))
        return list(names)

    def _filter_agent_for_language(
        self, agent: Agent, language: str | None, agent_name: str | None = None
    ) -> Agent:
        """Filter agent skills/workflows based on agent and language.

        Uses two-tier resolution system:
        1. AgentSkillMappingLoader - language-agnostic skills/workflows for agent
        2. LanguageSkillMappingLoader - language-specific additions (if any)

        Resolution: the agent-level skills/workflows are the base; language-specific
        ones are ADDED to them (union, not replacement). Previously a language
        mapping replaced the agent-level set entirely, which silently dropped
        agent-level skills (e.g. the orchestrator's) from single-language builds.
        Falls back to the agent's own declared skills/workflows if neither loader
        yields anything.

        Args:
            agent: Agent to filter
            language: Language code (e.g., 'python', 'typescript'), or None
            agent_name: Full agent name (e.g., 'orchestrator/maintenance'), optional

        Returns:
            New Agent instance with filtered skills and workflows, or original
            if no loaders available
        """
        # Get agent-level skills/workflows (language-agnostic)
        agent_skills = []
        agent_workflows = []

        if self.agent_skill_loader:
            # Look the mapping up by the agent's REGISTRY KEY, not its declared
            # name. A subagent's frontmatter name is a leaf, unique only within
            # its parent, while the mapping is keyed by top-level agent — so
            # `orchestrator/devops` (name: devops) resolved the top-level devops
            # agent's 17 skills and leaked them into every build, orchestrator
            # being universal. Six other subagents collided the same way.
            #
            # The mapping has no slash-keyed entries, so a subagent now matches
            # nothing here and falls through to its own declared skills below.
            # That loses nothing: the only two subagents declaring any
            # (architect/data-model, test/strategy) list skills their parents
            # already map. (PRO-167)
            lookup = agent_name or agent.name
            agent_skills = self.agent_skill_loader.get_skills_for_agent(lookup)
            agent_workflows = self.agent_skill_loader.get_workflows_for_agent(lookup)

        # Get language-specific overrides (if any)
        language_skills = []
        language_workflows = []

        if language and self.language_skill_loader:
            # Use full agent_name as subagent path for mapping lookup
            # e.g., "python/orchestrator/maintenance"
            subagent_path = agent_name if agent_name and "/" in agent_name else None

            language_skills = self.language_skill_loader.get_skills_for_language(
                language, subagent=subagent_path
            )
            language_workflows = self.language_skill_loader.get_workflows_for_language(
                language, subagent=subagent_path
            )

        # Union: agent-level skills are the base; language-specific ones are added
        # on top (order-preserving, de-duplicated). A language mapping augments the
        # agent set rather than replacing it.
        final_skills = _dedupe_preserve_order(agent_skills, language_skills)
        final_workflows = _dedupe_preserve_order(agent_workflows, language_workflows)

        # If no mappings found at all, use original agent skills/workflows
        if not final_skills:
            final_skills = agent.skills or []
        if not final_workflows:
            final_workflows = agent.workflows or []

        # Create filtered copy of agent
        filtered = Agent(
            ir_version=agent.ir_version,
            name=agent.name,
            description=agent.description,
            mode=agent.mode,
            system_prompt=agent.system_prompt,
            tools=agent.tools,  # Tools never filtered (language-agnostic)
            skills=final_skills,
            workflows=final_workflows,
            subagents=agent.subagents,  # Subagents preserved (used-as-is)
            permissions=agent.permissions,
        )

        return filtered

    def _filter_subagent_for_language(
        self, agent_name: str, subagent_name: str, language: str
    ) -> Agent:
        """Filter subagent by language and subagent combination.

        Loads subagent from registry and filters using {language}/{agent_name}/{subagent_name}
        path for maximum specificity.

        Args:
            agent_name: Name of parent agent (e.g., 'code')
            subagent_name: Name of subagent (e.g., 'feature')
            language: Language code (e.g., 'python')

        Returns:
            New Agent instance with filtered skills and workflows

        Raises:
            KeyError: If subagent not found in registry
        """
        # Build full subagent path
        full_subagent_path = f"{agent_name}/{subagent_name}"
        subagent = self.registry.get_agent(full_subagent_path)

        if not self.language_skill_loader:
            return subagent

        # Get skills/workflows for this language and subagent combination
        skills = self.language_skill_loader.get_skills_for_language(
            language, subagent=subagent_name
        )
        workflows = self.language_skill_loader.get_workflows_for_language(
            language, subagent=subagent_name
        )

        # Create filtered copy
        skills_set = set(skills)
        workflows_set = set(workflows)

        filtered = Agent(
            ir_version=subagent.ir_version,
            name=subagent.name,
            description=subagent.description,
            mode=subagent.mode,
            system_prompt=subagent.system_prompt,
            tools=subagent.tools,
            skills=[s for s in subagent.skills if s in skills_set],
            workflows=[w for w in subagent.workflows if w in workflows_set],
            subagents=subagent.subagents,
            permissions=subagent.permissions,
        )

        return filtered

    def _write_output(
        self, output: Path, agent_name: str, content: str | dict[str, Any]
    ) -> list[str]:
        """Write builder output to appropriate files.

        Args:
            output: Output directory
            agent_name: Name of the agent
            content: Builder output (string or dict)

        Returns:
            List of files written
        """
        return self.layout.write_agent(output, agent_name, content)

    def _write_subagent_output(
        self, output: Path, agent_name: str, subagent_name: str, content: str | dict[str, Any]
    ) -> list[str]:
        """Write subagent file to .kilo/agents/{agent}/{subagent}.md.

        Args:
            output: Output directory path
            agent_name: Parent agent name
            subagent_name: Subagent name
            content: File content (string or dict)

        Returns:
            List of written file paths
        """
        subagent_dir = output / ".kilo" / "agents" / agent_name
        subagent_dir.mkdir(parents=True, exist_ok=True)

        subagent_file = subagent_dir / f"{subagent_name}.md"
        write_text(subagent_file, str(content))

        return [str(subagent_file.relative_to(output))]

    def _write_skill_files(
        self, output: Path, agent_name: str, agent: Any, variant: str
    ) -> dict[str, str]:
        """Write skill files for agent's skills.

        Loads skills from top-level skills/ directory and writes to output.

        Args:
            output: Output directory
            agent_name: Name of the agent
            agent: Agent IR model
            variant: Variant (minimal/verbose)

        Returns:
            Each file written, mapped to the unit id it came from. Keyed by path
            rather than returned as a bare list because provenance has to name
            the *skill* a file came from, and only this loop knows which skill
            produced which path. (PRO-112)
        """
        written_files: dict[str, str] = {}

        # Get list of skills from agent model
        if not hasattr(agent, "skills") or not agent.skills:
            return written_files

        # Load each skill the agent uses, through the resolver. (PRO-106)
        for skill_name in agent.skills:
            skill_content = read_variant_unit(UnitKind.SKILL, skill_name, variant)

            if skill_content is None:
                # A skill an agent maps to but that has no SKILL.md would
                # otherwise vanish from the build with no signal at all (PRO-89).
                warnings.warn(
                    f"Agent '{agent_name}' maps to skill '{skill_name}', but no "
                    f"SKILL.md exists in either variant for skill/{skill_name}; "
                    "the skill will be missing from the build. Check the skill "
                    "name and the file's casing.",
                    MissingSkillWarning,
                    stacklevel=2,
                )
                continue

            # Synthesize the frontmatter here rather than in the layout, because
            # only here is the other variant at hand: verbose bodies have no
            # Purpose section, and the minimal variant's is the honest one-line
            # description of the same skill. (PRO-171)
            skill_data = {
                "name": skill_name,
                "full_content": ensure_frontmatter(
                    skill_name, skill_content, other_variant_texts(skill_name, variant)
                ),
            }

            # Write skill to tool-specific location
            unit = f"{UnitKind.SKILL.value}/{skill_name}/{variant}"
            for skill_file in self._write_single_skill(output, skill_data):
                written_files[skill_file] = unit

        return written_files

    def _write_workflow_files(
        self, output: Path, agent_name: str, agent: Any, variant: str
    ) -> dict[str, str]:
        """Write workflow files for agent's workflows.

        Loads workflows from top-level workflows/ directory and writes to output.
        Currently only used for Kilo (separate command files).

        Args:
            output: Output directory
            agent_name: Name of the agent
            agent: Agent IR model
            variant: Variant (minimal/verbose)

        Returns:
            Each file written, mapped to the unit id it came from — see
            :meth:`_write_skill_files` for why this is keyed by path.
        """
        written_files: dict[str, str] = {}

        if not hasattr(agent, "workflows") or not agent.workflows:
            return written_files

        # Write each workflow as a command file via the tool's layout.
        if self.layout.writes_workflows:
            for workflow_name in agent.workflows:
                workflow_content = self._load_workflow_content(workflow_name, variant)
                if workflow_content:
                    unit = f"{UnitKind.WORKFLOW.value}/{workflow_name}/{variant}"
                    for workflow_file in self.layout.write_workflow(
                        output, workflow_name, workflow_content
                    ):
                        written_files[workflow_file] = unit

        return written_files

    def _load_workflow_content(self, workflow_name: str, variant: str) -> str | None:
        """Load workflow content from workflows/ directory.

        Args:
            workflow_name: Name of the workflow
            variant: Variant (minimal/verbose)

        Returns:
            Workflow content as string, or None if not found
        """
        return read_variant_unit(UnitKind.WORKFLOW, workflow_name, variant)

    def _parse_skills_file(self, content: str) -> list[dict[str, str]]:
        """Parse skills.md content into individual skills.

        Skills are in YAML format with --- delimiters.
        Each skill has frontmatter between --- markers, followed by body content.
        Skills are separated by standalone --- lines.

        Args:
            content: Full skills.md content

        Returns:
            List of skill dicts with 'name' and 'full_content' keys
        """
        import re

        skills = []

        # Split content into individual skill blocks
        # Pattern: ---\nfrontmatter\n---\nbody\n\n---\n (next skill)
        # We need to find each skill block that starts with ---

        current_pos = 0
        while True:
            # Find next ---
            start = content.find("---", current_pos)
            if start == -1:
                break

            # Find the closing --- for frontmatter
            frontmatter_end = content.find("\n---\n", start + 3)
            if frontmatter_end == -1:
                break

            # Extract frontmatter (between the two ---)
            frontmatter = content[start + 4 : frontmatter_end].strip()

            # Find the next skill's start (next standalone ---)
            body_start = frontmatter_end + 5
            next_skill = content.find("\n---\n", body_start)

            if next_skill == -1:
                # This is the last skill
                body = content[body_start:].strip()
                next_pos = len(content)
            else:
                body = content[body_start:next_skill].strip()
                next_pos = next_skill + 1

            # Parse skill name from frontmatter
            name_match = re.search(r"^name:\s*(.+)$", frontmatter, re.MULTILINE)
            if name_match:
                skill_name = name_match.group(1).strip()
                full_content = f"---\n{frontmatter}\n---\n\n{body}"

                skills.append(
                    {
                        "name": skill_name,
                        "frontmatter": frontmatter,
                        "body": body,
                        "full_content": full_content,
                    }
                )

            current_pos = next_pos

        return skills

    def _write_single_skill(self, output: Path, skill: dict[str, str]) -> list[str]:
        """Write a single skill file to output directory.

        Args:
            output: Output directory
            skill: Skill dict with name and full_content

        Returns:
            List of files written
        """
        return self.layout.write_skill(output, skill["name"], skill["full_content"])


def get_prompt_builder(tool: str):
    """Get prompt builder for a tool.

    Args:
        tool: Tool name (e.g., 'kilo-cli', 'kilo-ide', 'cline', 'cursor', 'copilot')

    Returns:
        Builder instance

    Raises:
        ValueError: If tool is unknown
    """
    # Map tool ids to internal builder names (from the central tool registry).
    internal_tool = builder_dispatch().get(tool)
    if not internal_tool:
        raise ValueError(f"Unknown tool: {tool}")

    return PromptBuilder(internal_tool)
