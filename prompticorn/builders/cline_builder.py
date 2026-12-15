"""ClineBuilder for generating Cline AI rules files.

This module implements the ClineBuilder class that translates Agent IR models
into Cline AI configuration files (.clinerules) with markdown formatting.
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
    shared_skills_section,
    shared_workflows_section,
    skill_references,
    workflow_references,
    write_preamble,
)
from prompticorn.ir.loaders import CoreFilesLoader
from prompticorn.ir.models import Agent


class ClineBuilder(Builder):
    """Builder for Cline AI configuration files.

    Generates `.clinerules` files (single markdown file) with system prompt,
    tools, skills, workflows, and subagents sections.

    Output Format:
        # {Agent Name} Rules

        [System prompt as prose - no markdown formatting]

        ## Tools

        - tool1: Description and usage
        - tool2: Description and usage

        ## Skills

        - `skill-name`   (invocation is defined once under "Shared Skills")

        ## Workflows

        ### Workflow: workflow-name
        Step-by-step workflow instructions...

        ## Subagents

        ### Subagent: subagent-name
        Description of what this subagent does...
        Invoke by: use_skill workflow-name or @subagent-name
    """

    def __init__(self, agents_dir: Path | str = "agents") -> None:
        """Initialize ClineBuilder.

        Args:
            agents_dir: Base directory for agent configurations (default: 'agents')
        """
        self.agents_dir = agents_dir
        self.core_loader = CoreFilesLoader()
        # Legacy Builder provides template-variable substitution (e.g.
        # {{PRIMARY_AGENTS_LIST}}) for agent system prompts.
        self._legacy_builder = LegacyBuilder()

    def build(self, agent: Agent, options: BuildOptions, config: dict | None = None) -> str:
        """Build a Cline AI configuration file.

        Core system, conventions, session and language conventions are not part
        of an agent block: ``write_rules_files`` writes them once at the top of
        the shared output file (PRO-172).

        Args:
            agent: The Agent IR model to build from
            options: Build configuration options
            config: Optional configuration dict with 'spec' key containing language info

        Returns:
            String containing markdown content for .clinerules file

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
        sections.append(self._format_system_prompt_prose(system_prompt))
        sections.append("")

        # 3. Tools section (if requested)
        if options.include_tools and agent.tools:
            sections.append(self._format_tools_section(agent.tools))
            sections.append("")

        # 4. Skills section (if requested)
        if options.include_skills and agent.skills:
            sections.append(self._format_skills_section(agent.skills))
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
        """Start ``.clinerules`` with the core conventions, once.

        The build calls this before appending any agent block, so the core
        files (and conventions for every configured language) appear exactly
        once in the file instead of once per agent (PRO-172).

        Args:
            output_dir: Root output directory.
            config: Build configuration (``spec`` selects the languages).

        Returns:
            ``[".clinerules"]`` when a preamble was written, else ``[]``.
        """
        blocks = [
            render_section(heading, body)
            for heading, body in core_sections(self.core_loader, config)
        ]
        blocks += [
            render_section(heading, body)
            for _, heading, body in language_sections(self.core_loader, config)
        ]
        return write_preamble(output_dir, ".clinerules", "\n\n".join(blocks))

    def write_shared_workflows(
        self, output_dir: Path, workflow_names: list[str], variant: str
    ) -> list[str]:
        """Append every workflow's text to ``.clinerules``, once.

        Runs after ``write_rules_files`` and before any agent block, so each
        workflow appears once in the file and the agent blocks list them by
        name (PRO-192).

        Args:
            output_dir: Root output directory.
            workflow_names: Distinct workflow names used by the built agents.
            variant: Variant to load (minimal/verbose).

        Returns:
            ``[".clinerules"]`` when a section was written, else ``[]``.
        """
        return append_section(
            output_dir, ".clinerules", shared_workflows_section(workflow_names, variant)
        )

    def write_shared_skills(self, output_dir: Path, skill_names: list[str]) -> list[str]:
        """Append every skill's invocation reference to ``.clinerules``, once.

        Runs after the shared workflows and before any agent block, so each
        skill appears once and the agent blocks list them by name (PRO-200).

        Args:
            output_dir: Root output directory.
            skill_names: Distinct skill names used by the built agents.

        Returns:
            ``[".clinerules"]`` when a section was written, else ``[]``.
        """
        return append_section(
            output_dir,
            ".clinerules",
            shared_skills_section(skill_names, self._skill_invocation),
        )

    @staticmethod
    def _skill_invocation(skill: str) -> str:
        """The ``use_skill`` line for one skill (skill name in snake_case)."""
        skill_key = skill.lower().replace(" ", "_").replace("-", "_")
        return f"Invoke by: `use_skill {skill_key}`"

    def validate(self, agent: Agent) -> list[str]:
        """Validate an Agent IR model for Cline.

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
            Description of Cline format
        """
        return "Cline AI Rules File (Markdown)"

    def get_tool_name(self) -> str:
        """Get the tool name.

        Returns:
            "cline"
        """
        return "cline"

    def _format_header(self, agent: Agent) -> str:
        """Format the .clinerules header with agent name.

        Args:
            agent: The Agent IR model

        Returns:
            Markdown header string
        """
        return f"# {agent.name} Rules"

    def _format_system_prompt_prose(self, prompt: str) -> str:
        """Format system prompt as prose narrative.

        The system prompt is the first prose section after the header,
        without any special markdown formatting.

        Args:
            prompt: The system prompt content

        Returns:
            System prompt as prose (stripped)
        """
        return prompt.strip()

    def _format_tools_section(self, tools: list[str]) -> str:
        """Format tools as markdown section with descriptions.

        Args:
            tools: List of tool names

        Returns:
            Formatted markdown section
        """
        lines = ["## Tools", ""]
        lines.append("Available tools:")
        lines.append("")

        for tool in tools:
            # Format as markdown list with tool name
            lines.append(f"- **{tool}**: [Tool description and usage]")

        return "\n".join(lines)

    def _format_skills_section(self, skill_names: list[str]) -> str:
        """Format the agent's skills as a list of names.

        The invocation reference is written once, in the shared section ahead
        of the agent blocks, by ``write_shared_skills`` (PRO-200).

        Args:
            skill_names: List of skill names from agent

        Returns:
            Formatted markdown section referencing each skill by name
        """
        return skill_references(
            skill_names, "Invoke a skill by calling `use_skill skill_name` (name in snake_case)."
        )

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
        """Format subagents section with delegation instructions.

        Args:
            subagent_names: List of subagent names

        Returns:
            Formatted markdown section
        """
        lines = ["## Subagents", ""]
        lines.append("You may delegate to these specialists:")
        lines.append("")

        for subagent in subagent_names:
            # Convert subagent name to key format
            subagent_key = subagent.lower().replace(" ", "_").replace("-", "_")
            lines.append(f"### Subagent: {subagent}")
            lines.append("")
            lines.append(f"Specializes in {subagent} tasks.")
            lines.append("")
            lines.append(f"Invoke by: `use_skill {subagent_key}` or request '{subagent} subagent'")
            lines.append("")

        return "\n".join(lines)
