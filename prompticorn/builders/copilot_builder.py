"""CopilotBuilder for generating GitHub Copilot instructions files.

This module implements the CopilotBuilder class that translates Agent IR models
into GitHub Copilot instructions files with YAML frontmatter and markdown sections.
"""

from pathlib import Path
from typing import Any

import yaml

from prompticorn.builders.base import Builder, BuildOptions
from prompticorn.builders.builder import Builder as LegacyBuilder
from prompticorn.builders.errors import BuilderValidationError
from prompticorn.builders.single_file_preamble import (
    append_section,
    core_sections,
    language_sections,
    render_section,
    shared_workflows_section,
    workflow_references,
    write_preamble,
)
from prompticorn.builders.windsurf_builder import _LANG_EXT
from prompticorn.ir.loaders import CoreFilesLoader
from prompticorn.ir.models import Agent
from prompticorn.registry import registry

#: The single file every agent block is appended to.
COPILOT_INSTRUCTIONS_PATH = ".github/copilot-instructions.md"


class CopilotBuilder(Builder):
    """Builder for GitHub Copilot instructions files.

    Generates agent blocks for the single ``.github/copilot-instructions.md``
    file: a YAML frontmatter whose ``applyTo`` is a glob string (from
    ``Registry.copilot_apply``, ``'**'`` for unmapped agents) followed by
    markdown sections for system prompts, tools, skills, workflows, and
    subagents. The core conventions are written once at the top of the file by
    ``write_rules_files`` (``applyTo: '**'``), with each configured language's
    conventions scoped to ``'**/*.<ext>'``.

    Output Format:
        ---
        applyTo: '**'
        ---

        # Copilot Code Agent Instructions

        [System prompt content]

        ## Tools

        - tool1
        - tool2

        ## Skills

        ### Skill: skill-name
        Description and activation instructions

        ## Workflows

        - `workflow-name` (text in the shared section, once per file)

        ## Subagents

        ### Subagent: subagent-name
        Subagent description
    """

    def __init__(self, agents_dir: Path | str = "agents") -> None:
        """Initialize CopilotBuilder.

        Args:
            agents_dir: Base directory for agent configurations (default: 'agents')
        """
        self.agents_dir = agents_dir
        self.core_loader = CoreFilesLoader()
        # Legacy Builder provides template-variable substitution (e.g.
        # {{PRIMARY_AGENTS_LIST}}) for agent system prompts.
        self._legacy_builder = LegacyBuilder()

    def build(self, agent: Agent, options: BuildOptions, config: dict | None = None) -> str:
        """Build a GitHub Copilot instructions file.

        Core system, conventions, session and language conventions are not part
        of an agent block: ``write_rules_files`` writes them once at the top of
        the shared output file (PRO-172).

        Args:
            agent: The Agent IR model to build from
            options: Build configuration options
            config: Optional configuration dict with 'spec' key containing language info

        Returns:
            String containing YAML frontmatter + markdown sections

        Raises:
            BuilderValidationError: If the agent model is invalid
        """
        # Validate the agent
        self.enforce_capabilities(agent)
        errors = self.validate(agent)
        if errors:
            raise BuilderValidationError(
                errors=errors, message=f"Invalid agent '{agent.name}': {'; '.join(errors)}"
            )

        # Use agent system prompt directly (no variants for top-level agents)
        system_prompt = agent.system_prompt
        if config:
            system_prompt = self._legacy_builder._substitute_template_variables(
                system_prompt, config
            )

        # Prepare YAML frontmatter with applyTo
        frontmatter = self._build_frontmatter(agent)

        # Compose markdown output
        markdown_sections = []

        # Core files are not inlined here: they go into the single output
        # file once, ahead of every agent, via write_rules_files (PRO-172).

        # 1. Header with agent name
        markdown_sections.append(self._format_header(agent))
        markdown_sections.append("")

        # 2. System prompt as prose - use variant content or agent model
        markdown_sections.append(system_prompt)
        markdown_sections.append("")

        # 3. Tools (if requested)
        if options.include_tools and agent.tools:
            markdown_sections.append(self._format_tools_section(agent.tools))
            markdown_sections.append("")

        # 4. Skills (if requested)
        if options.include_skills and agent.skills:
            markdown_sections.append(self._format_skills_section(agent.skills))
            markdown_sections.append("")

        # 5. Workflows (if requested)
        if options.include_workflows and agent.workflows:
            # Names only: the text is in the shared section (PRO-192).
            markdown_sections.append(self._format_workflows_section(agent.workflows))
            markdown_sections.append("")

        # 6. Subagents (if requested)
        if options.include_subagents and agent.subagents:
            markdown_sections.append(self._format_subagents_section(agent.subagents))
            markdown_sections.append("")

        markdown_content = "\n".join(markdown_sections).strip()

        # Compose YAML frontmatter + markdown
        return self._compose_yaml_markdown(frontmatter, markdown_content)

    def write_rules_files(self, output_dir: Path, config: dict | None = None) -> list[str]:
        """Start ``.github/copilot-instructions.md`` with the core conventions, once.

        The build calls this before appending any agent block, so the core
        files (and conventions for every configured language) appear exactly
        once in the file instead of once per agent (PRO-172).

        Args:
            output_dir: Root output directory.
            config: Build configuration (``spec`` selects the languages).

        Returns:
            ``[".github/copilot-instructions.md"]`` when a preamble was written,
            else ``[]``.
        """
        blocks: list[str] = []
        core = [
            render_section(heading, body)
            for heading, body in core_sections(self.core_loader, config)
        ]
        if core:
            # Core applies everywhere; each language only to its own files,
            # mirroring copilot-chat's .instructions.md globs (PRO-182).
            blocks.append(_frontmatter_block({"applyTo": "**"}) + "\n\n" + "\n\n".join(core))
        for language, heading, body in language_sections(self.core_loader, config):
            blocks.append(
                _frontmatter_block({"applyTo": _language_apply_to(language)})
                + "\n\n"
                + render_section(heading, body)
            )
        return write_preamble(output_dir, COPILOT_INSTRUCTIONS_PATH, "\n\n".join(blocks))

    def write_shared_workflows(
        self, output_dir: Path, workflow_names: list[str], variant: str
    ) -> list[str]:
        """Append every workflow's text to the instructions file, once.

        Runs after ``write_rules_files`` and before any agent block, so each
        workflow appears once in the file and the agent blocks list them by
        name (PRO-192). The section gets its own ``applyTo: '**'`` frontmatter
        so it is not scoped by the language block before it.

        Args:
            output_dir: Root output directory.
            workflow_names: Distinct workflow names used by the built agents.
            variant: Variant to load (minimal/verbose).

        Returns:
            ``[".github/copilot-instructions.md"]`` when a section was written,
            else ``[]``.
        """
        section = shared_workflows_section(workflow_names, variant)
        if section:
            section = _frontmatter_block({"applyTo": "**"}) + "\n\n" + section
        return append_section(output_dir, COPILOT_INSTRUCTIONS_PATH, section)

    def validate(self, agent: Agent) -> list[str]:
        """Validate an Agent IR model for Copilot.

        Checks that required fields are present and non-empty.

        Args:
            agent: The Agent IR model to validate

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []

        if not agent.name:
            errors.append("Agent name is required and must not be empty")

        if not agent.description:
            errors.append("Agent description is required and must not be empty")

        if not agent.system_prompt:
            errors.append("System prompt is required and must not be empty")

        return errors

    def get_output_format(self) -> str:
        """Get the output format description.

        Returns:
            Description of Copilot format
        """
        return "GitHub Copilot Instructions File (YAML frontmatter + Markdown)"

    def get_tool_name(self) -> str:
        """Get the tool name.

        Returns:
            "copilot"
        """
        return "copilot"

    def _build_frontmatter(self, agent: Agent) -> dict[str, Any]:
        """Build the agent block's YAML frontmatter.

        Args:
            agent: The Agent IR model

        Returns:
            ``{"applyTo": <glob string>}``
        """
        return {"applyTo": self._build_apply_to(agent)}

    def _build_apply_to(self, agent: Agent) -> str:
        """The ``applyTo`` glob for an agent's block (PRO-182).

        Copilot reads ``applyTo`` as a comma-separated glob string naming the
        files an instruction applies to. Agents mapped in
        ``Registry.copilot_apply`` get that glob (e.g. ``test`` ->
        ``**/*.test.*,**/*.spec.*,**/tests/**``); every other agent applies to
        ``'**'``. Agent identity is carried by the block's ``# Copilot <Name>
        Agent Instructions`` heading, not by frontmatter.

        Args:
            agent: The Agent IR model

        Returns:
            A glob string.
        """
        return registry.copilot_apply.get(agent.name, "**")

    def _format_header(self, agent: Agent) -> str:
        """Format the header for Copilot instructions.

        Args:
            agent: The Agent IR model

        Returns:
            Formatted header string
        """
        # Capitalize agent name nicely (e.g., "code" -> "Code")
        agent_display = agent.name.capitalize()
        return f"# Copilot {agent_display} Agent Instructions"

    def _format_tools_section(self, tools: list[str]) -> str:
        """Format tools section for Copilot instructions.

        Args:
            tools: List of tool names

        Returns:
            Formatted tools section as markdown
        """
        lines = ["## Tools\n"]

        for tool in tools:
            lines.append(f"- {tool}")

        return "\n".join(lines)

    def _format_skills_section(self, skill_names: list[str]) -> str:
        """Format skills section for Copilot instructions.

        Args:
            skill_names: List of skill names from agent

        Returns:
            Formatted skills section as markdown
        """
        lines = ["## Skills\n"]

        for skill in skill_names:
            lines.append(f"- {skill}")

        return "\n".join(lines)

    def _format_workflows_section(self, workflow_names: list[str]) -> str:
        """Format the agent's workflows as a list of names.

        The workflow text is written once, in the shared section ahead of the
        agent blocks, by ``write_shared_workflows`` (PRO-192).

        Args:
            workflow_names: List of workflow names from agent

        Returns:
            Formatted workflows section referencing each workflow by name
        """
        return workflow_references(workflow_names)

    def _format_subagents_section(self, subagent_names: list[str]) -> str:
        """Format subagents section for Copilot instructions.

        Args:
            subagent_names: List of subagent names

        Returns:
            Formatted subagents section as markdown
        """
        lines = ["## Subagents\n"]
        lines.append("You may delegate to specialized agents:\n")

        for subagent in subagent_names:
            lines.append(f"### Subagent: {subagent}")
            lines.append(f"Specializes in {subagent.replace('-', ' ')} tasks.\n")

        return "\n".join(lines)

    def _compose_yaml_markdown(self, frontmatter: dict[str, Any], markdown_content: str) -> str:
        """Compose YAML frontmatter and markdown content.

        Args:
            frontmatter: Dictionary of YAML frontmatter fields (``applyTo`` glob)
            markdown_content: Markdown content string

        Returns:
            Complete block with YAML frontmatter and markdown
        """
        return f"{_frontmatter_block(frontmatter)}\n\n{markdown_content}"


def _frontmatter_block(frontmatter: dict[str, Any]) -> str:
    """Serialize frontmatter as a ``---`` block.

    ``yaml.safe_dump`` quotes globs (``'**'``) so a leading ``*`` is not read
    as a YAML alias.
    """
    if not frontmatter:
        return "---\n---"
    body = yaml.safe_dump(frontmatter, sort_keys=False, default_flow_style=False).strip()
    return f"---\n{body}\n---"


def _language_apply_to(language: str) -> str:
    """``'**/*.<ext>'`` for a language with a known extension, else ``'**'``."""
    ext = _LANG_EXT.get(language)
    return f"**/*.{ext}" if ext else "**"
