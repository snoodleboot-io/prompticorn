"""CursorBuilder for generating Cursor AI rules files.

This module implements the CursorBuilder class that translates Agent IR models
into Cursor AI configuration files (.cursorrules) with markdown formatting.
"""

from pathlib import Path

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
from prompticorn.ir.loaders import CoreFilesLoader
from prompticorn.ir.models import Agent


class CursorBuilder(Builder):
    """Builder for Cursor AI configuration files.

    Generates `.cursorrules` files (single markdown file) with system prompt,
    constraints, tools, workflows, and subagents sections.

    Output Format:
        # {Agent Name} Rules

        You are an expert [description].

        Your responsibilities:
        - [responsibility 1]
        - [responsibility 2]

        ## Core Constraints

        - Type hints required on all public functions
        - [constraint 2]

        ## Available Tools

        ### read - Read files
        Purpose: [purpose]
        Usage: [usage]

        ### bash - Execute commands
        Purpose: [purpose]
        Usage: [usage]

        ## Workflows

        - `feature` (text in the shared section, once per file)

        ## Subagents Available

        - architect: [description]
        - test: [description]
    """

    def __init__(self, agents_dir: Path | str = "agents") -> None:
        """Initialize CursorBuilder.

        Args:
            agents_dir: Base directory for agent configurations (default: 'agents')
        """
        self.agents_dir = agents_dir
        self.core_loader = CoreFilesLoader()
        # Legacy Builder provides template-variable substitution (e.g.
        # {{PRIMARY_AGENTS_LIST}}) for agent system prompts.
        self._legacy_builder = LegacyBuilder()

    def build(self, agent: Agent, options: BuildOptions, config: dict | None = None) -> str:
        """Build a Cursor AI configuration file.

        Core system, conventions, session and language conventions are not part
        of an agent block: ``write_rules_files`` writes them once at the top of
        the shared output file (PRO-172).

        Args:
            agent: The Agent IR model to build from
            options: Build configuration options
            config: Optional configuration dict with 'spec' key containing language info

        Returns:
            String containing markdown content for .cursorrules file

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

        # Compose markdown output as prose (no YAML frontmatter)
        sections = []

        # Core files are not inlined here: they go into the single output
        # file once, ahead of every agent, via write_rules_files (PRO-172).

        # 1. Header with agent name
        sections.append(self._format_header(agent))
        sections.append("")

        # 2. System prompt as prose (first paragraph) - use variant content or agent model
        sections.append(self._format_system_prompt_prose(system_prompt, agent.description))
        sections.append("")

        # 3. Core Constraints section
        if options.include_rules:
            sections.append(self._format_constraints_section(""))
            sections.append("")

        # 4. Tools section (if requested)
        if options.include_tools and agent.tools:
            sections.append(self._format_tools_section(agent.tools))
            sections.append("")

        # 5. Workflows section (if requested)
        if options.include_workflows and agent.workflows:
            # Names only: the text is in the shared section (PRO-192).
            sections.append(self._format_workflows_section(agent.workflows))
            sections.append("")

        # 6. Subagents section (if requested)
        if options.include_subagents and agent.subagents:
            sections.append(self._format_subagents_section(agent.subagents))
            sections.append("")

        # Concatenate all sections
        markdown_content = "\n".join(sections).strip()
        return markdown_content

    def write_rules_files(self, output_dir: Path, config: dict | None = None) -> list[str]:
        """Start ``.cursorrules`` with the core conventions, once.

        The build calls this before appending any agent block, so the core
        files (and conventions for every configured language) appear exactly
        once in the file instead of once per agent (PRO-172).

        Args:
            output_dir: Root output directory.
            config: Build configuration (``spec`` selects the languages).

        Returns:
            ``[".cursorrules"]`` when a preamble was written, else ``[]``.
        """
        blocks = [
            render_section(heading, body)
            for heading, body in core_sections(self.core_loader, config)
        ]
        blocks += [
            render_section(heading, body)
            for _, heading, body in language_sections(self.core_loader, config)
        ]
        return write_preamble(output_dir, ".cursorrules", "\n\n".join(blocks))

    def write_shared_workflows(
        self, output_dir: Path, workflow_names: list[str], variant: str
    ) -> list[str]:
        """Append every workflow's text to ``.cursorrules``, once.

        Runs after ``write_rules_files`` and before any agent block, so each
        workflow appears once in the file and the agent blocks list them by
        name (PRO-192).

        Args:
            output_dir: Root output directory.
            workflow_names: Distinct workflow names used by the built agents.
            variant: Variant to load (minimal/verbose).

        Returns:
            ``[".cursorrules"]`` when a section was written, else ``[]``.
        """
        return append_section(
            output_dir, ".cursorrules", shared_workflows_section(workflow_names, variant)
        )

    def validate(self, agent: Agent) -> list[str]:
        """Validate an Agent IR model for Cursor.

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
            Description of Cursor format
        """
        return "Cursor AI Rules File (Markdown)"

    def get_tool_name(self) -> str:
        """Get the tool name.

        Returns:
            "cursor"
        """
        return "cursor"

    def _format_header(self, agent: Agent) -> str:
        """Format the .cursorrules header with agent name.

        Args:
            agent: The Agent IR model

        Returns:
            Markdown header string
        """
        return f"# {agent.name} Rules"

    def _format_system_prompt_prose(self, prompt: str, description: str = "") -> str:
        """Format system prompt as prose narrative with responsibilities.

        The system prompt is rendered as prose with a responsibilities section
        extracted from the system prompt content.

        Args:
            prompt: The system prompt content
            description: Agent description for context

        Returns:
            System prompt as prose with responsibilities section
        """
        # Return the prompt as-is, stripped of whitespace
        return prompt.strip()

    def _format_constraints_section(self, rules: str) -> str:
        """Format constraints/rules as markdown section.

        Args:
            rules: Raw rules/constraints content

        Returns:
            Formatted markdown section
        """
        lines = ["## Core Constraints", ""]

        if rules:
            # If rules content exists, use it
            lines.append(rules.strip())
        else:
            # Provide default constraints for Cursor
            lines.append("- Type hints required on all public functions")
            lines.append("- No `any` types without explicit justification")
            lines.append("- Read code BEFORE writing code")
            lines.append("- Match existing patterns exactly")

        return "\n".join(lines)

    def _format_tools_section(self, tools: list[str]) -> str:
        """Format tools as markdown section with descriptions.

        Args:
            tools: List of tool names

        Returns:
            Formatted markdown section
        """
        lines = ["## Available Tools", ""]

        for tool in tools:
            # Format as markdown subsection with tool name
            lines.append(f"### {tool}")
            lines.append("")
            lines.append(f"Purpose: [Description of {tool}]")
            lines.append("Usage: Call with appropriate parameters")
            lines.append("")

        return "\n".join(lines).rstrip()

    def _format_workflows_section(self, workflow_names: list[str]) -> str:
        """Format the agent's workflows as a list of names.

        The workflow text is written once, in the shared section ahead of the
        agent blocks, by ``write_shared_workflows`` (PRO-192).

        Args:
            workflow_names: List of workflow names from agent

        Returns:
            Formatted markdown section referencing each workflow by name
        """
        return workflow_references(workflow_names)

    def _format_subagents_section(self, subagent_names: list[str]) -> str:
        """Format subagents section with descriptions and roles.

        Args:
            subagent_names: List of subagent names

        Returns:
            Formatted markdown section
        """
        lines = ["## Subagents Available", ""]

        for subagent in subagent_names:
            # Convert subagent name to key format
            subagent_key = subagent.lower().replace(" ", "-").replace("_", "-")
            lines.append(f"- **{subagent}**: Specializes in {subagent_key} tasks")

        return "\n".join(lines)
