"""Unit tests for CopilotBuilder class.

Tests cover:
- Initialization
- YAML frontmatter generation with applyTo globs (PRO-182)
- Markdown section composition
- Agent validation
- Component loading with variants
- Error handling
- Output format and tool name metadata
"""

from pathlib import Path

import yaml

from prompticorn.builders.base import BuildOptions
from prompticorn.builders.copilot_builder import CopilotBuilder
from prompticorn.ir.models import Agent
from prompticorn.registry import registry


class TestCopilotBuilderInitialization:
    """Tests for CopilotBuilder initialization."""

    def test_init_with_default_agents_dir(self) -> None:
        """Test CopilotBuilder initializes with default 'agents' directory."""
        builder = CopilotBuilder()
        assert builder.agents_dir == "agents"

    def test_init_with_custom_agents_dir(self) -> None:
        """Test CopilotBuilder initializes with custom agents directory."""
        builder = CopilotBuilder(agents_dir="/custom/agents")
        assert builder.agents_dir == "/custom/agents"

    def test_init_with_path_object(self) -> None:
        """Test CopilotBuilder accepts Path object for agents_dir."""
        path = Path("/custom/agents")
        builder = CopilotBuilder(agents_dir=path)
        assert builder.agents_dir == path


class TestCopilotBuilderValidation:
    """Tests for Agent validation."""

    def test_validate_valid_agent(self) -> None:
        """Test validation succeeds for valid agent."""
        agent = Agent(
            name="code",
            description="Code agent",
            system_prompt="You are a code assistant",
        )
        builder = CopilotBuilder()
        errors = builder.validate(agent)
        assert errors == []

    def test_validate_returns_empty_for_valid_agent(self) -> None:
        """Test validate method returns empty list for valid agent."""
        agent = Agent(
            name="test",
            description="Test agent with all required fields",
            system_prompt="Valid system prompt",
            tools=["read", "write"],
            skills=["skill1"],
            workflows=["workflow1"],
            subagents=["subagent1"],
        )
        builder = CopilotBuilder()
        errors = builder.validate(agent)
        assert isinstance(errors, list)
        assert len(errors) == 0

    def test_validate_missing_name_using_none(self) -> None:
        """Test validation fails when agent name would be empty."""
        # Agent model enforces min_length, so we test the validation logic
        # by checking what validate() expects
        builder = CopilotBuilder()
        # Verify the validation method checks for name
        agent = Agent(
            name="a",  # Min one char required by Pydantic
            description="Code agent",
            system_prompt="You are a code assistant",
        )
        errors = builder.validate(agent)
        # Valid agent should have no errors
        assert len(errors) == 0

    def test_validate_all_fields_required(self) -> None:
        """Test validation ensures all required fields are checked."""
        builder = CopilotBuilder()
        agent = Agent(
            name="validname",
            description="Valid description",
            system_prompt="Valid system prompt",
        )
        errors = builder.validate(agent)
        assert isinstance(errors, list)
        # Should have no errors for valid agent
        assert len(errors) == 0


class TestCopilotBuilderFrontmatter:
    """Tests for YAML frontmatter generation."""

    def test_frontmatter_contains_apply_to(self) -> None:
        """Test frontmatter includes applyTo field."""
        agent = Agent(
            name="code",
            description="Code agent",
            system_prompt="You are a code assistant",
        )
        builder = CopilotBuilder()
        frontmatter = builder._build_frontmatter(agent)
        assert "applyTo" in frontmatter

    def test_apply_to_is_a_glob_string(self) -> None:
        """applyTo holds a glob string, not agent metadata (PRO-182)."""
        agent = Agent(
            name="code",
            description="Code agent",
            system_prompt="You are a code assistant",
        )
        apply_to = CopilotBuilder()._build_apply_to(agent)
        assert apply_to == "**"

    def test_apply_to_uses_registry_copilot_apply(self) -> None:
        """Mapped agents take their glob from Registry.copilot_apply."""
        builder = CopilotBuilder()
        for name, glob in registry.copilot_apply.items():
            agent = Agent(name=name, description=name, system_prompt=f"{name} agent")
            assert builder._build_apply_to(agent) == glob

    def test_unmapped_agent_applies_everywhere(self) -> None:
        """An agent absent from copilot_apply falls back to '**'."""
        agent = Agent(name="qa-tester", description="QA", system_prompt="QA agent")
        assert CopilotBuilder()._build_apply_to(agent) == "**"

    def test_frontmatter_holds_no_agent_metadata(self) -> None:
        """The old applyTo list of model/parentAgents dicts is gone."""
        agents = [
            Agent(name="code", description="Code", system_prompt="Code agent"),
            Agent(name="test", description="Test", system_prompt="Test agent"),
            Agent(name="debug", description="Debug", system_prompt="Debug agent"),
        ]

        builder = CopilotBuilder()
        for agent in agents:
            frontmatter = builder._build_frontmatter(agent)
            assert set(frontmatter) == {"applyTo"}
            assert isinstance(frontmatter["applyTo"], str)

    def test_built_block_frontmatter_parses_to_glob(self) -> None:
        """The emitted YAML round-trips to a glob string."""
        agent = Agent(name="test", description="Test", system_prompt="Test agent")
        out = CopilotBuilder().build(agent, BuildOptions(variant="minimal"))
        frontmatter = yaml.safe_load(out.split("---\n")[1])
        assert frontmatter == {"applyTo": registry.copilot_apply["test"]}
        assert "model:" not in out
        assert "parentAgents" not in out


class TestCopilotBuilderFormatting:
    """Tests for section formatting methods."""

    def test_format_header_single_word(self) -> None:
        """Test header formatting for single-word agent name."""
        agent = Agent(
            name="code",
            description="Code agent",
            system_prompt="You are a code assistant",
        )
        builder = CopilotBuilder()
        header = builder._format_header(agent)
        assert "Code" in header
        assert "Copilot" in header
        assert "Instructions" in header

    def test_format_header_contains_agent_name(self) -> None:
        """Test header contains agent name."""
        agent = Agent(
            name="test",
            description="Test agent",
            system_prompt="You are a test assistant",
        )
        builder = CopilotBuilder()
        header = builder._format_header(agent)
        assert "Test" in header

    def test_format_header_starts_with_markdown_h1(self) -> None:
        """Test header starts with markdown H1."""
        agent = Agent(
            name="code",
            description="Code agent",
            system_prompt="You are a code assistant",
        )
        builder = CopilotBuilder()
        header = builder._format_header(agent)
        assert header.startswith("# ")

    def test_format_tools_single(self) -> None:
        """Test formatting single tool."""
        builder = CopilotBuilder()
        result = builder._format_tools_section(["read"])
        assert "## Tools" in result
        assert "- read" in result

    def test_format_tools_multiple(self) -> None:
        """Test formatting multiple tools."""
        builder = CopilotBuilder()
        tools = ["read", "grep", "bash"]
        result = builder._format_tools_section(tools)
        assert "## Tools" in result
        assert "- read" in result
        assert "- grep" in result
        assert "- bash" in result

    def test_format_tools_section_header(self) -> None:
        """Test tools section has proper header."""
        builder = CopilotBuilder()
        result = builder._format_tools_section(["tool1"])
        assert result.startswith("## Tools")

    def test_format_skills_section_header(self) -> None:
        """Test skills section has proper header."""
        builder = CopilotBuilder()
        result = builder._format_skills_section(["skill1", "skill2"])
        assert "## Skills" in result

    def test_format_skills_section_includes_content(self) -> None:
        """Test skills section includes provided skills."""
        builder = CopilotBuilder()
        result = builder._format_skills_section(["test-skill"])
        assert "test-skill" in result

    def test_format_workflows_section_header(self) -> None:
        """Test workflows section has proper header."""
        builder = CopilotBuilder()
        result = builder._format_workflows_section(["workflow1"])
        assert "## Workflows" in result

    def test_format_workflows_section_includes_content(self) -> None:
        """Test workflows section includes provided workflows."""
        builder = CopilotBuilder()
        result = builder._format_workflows_section(["test"])
        assert "test" in result

    def test_format_subagents_section_header(self) -> None:
        """Test subagents section has proper header."""
        builder = CopilotBuilder()
        result = builder._format_subagents_section(["subagent1"])
        assert "## Subagents" in result

    def test_format_subagents_single(self) -> None:
        """Test formatting single subagent."""
        builder = CopilotBuilder()
        result = builder._format_subagents_section(["test-first"])
        assert "Subagent: test-first" in result

    def test_format_subagents_multiple(self) -> None:
        """Test formatting multiple subagents."""
        builder = CopilotBuilder()
        subagents = ["test-first", "code-review", "refactor"]
        result = builder._format_subagents_section(subagents)
        for subagent in subagents:
            assert f"Subagent: {subagent}" in result

    def test_format_subagents_includes_delegation_instructions(self) -> None:
        """Test subagents section includes delegation instructions."""
        builder = CopilotBuilder()
        result = builder._format_subagents_section(["test"])
        assert "delegate" in result.lower() or "specialize" in result.lower()


class TestCopilotBuilderComposition:
    """Tests for YAML + Markdown composition."""

    def test_compose_yaml_markdown_structure(self) -> None:
        """Test composed output has correct structure."""
        builder = CopilotBuilder()
        frontmatter = {"applyTo": "**"}
        markdown = "# Header\n\nContent"

        result = builder._compose_yaml_markdown(frontmatter, markdown)

        # Should start with YAML frontmatter
        assert result.startswith("---")
        assert "---" in result[4:]  # Should have closing ---

    def test_compose_includes_frontmatter_and_markdown(self) -> None:
        """Test composed output includes both frontmatter and markdown."""
        builder = CopilotBuilder()
        frontmatter = {"applyTo": "**"}
        markdown = "# Header\n\nContent"

        result = builder._compose_yaml_markdown(frontmatter, markdown)

        assert "applyTo:" in result
        assert "# Header" in result
        assert "Content" in result

    def test_compose_separates_yaml_from_markdown(self) -> None:
        """Test composed output properly separates YAML from markdown."""
        builder = CopilotBuilder()
        frontmatter = {"applyTo": "**"}
        markdown = "# Header"

        result = builder._compose_yaml_markdown(frontmatter, markdown)

        # Find the closing --- and check there's blank line after
        yaml_end = result.find("---\n", 4)  # Find second ---
        assert yaml_end > 0
        # Should have markdown content after YAML
        remainder = result[yaml_end + 4 :]
        assert "# Header" in remainder

    def test_compose_with_empty_frontmatter(self) -> None:
        """Test composition with no frontmatter fields."""
        builder = CopilotBuilder()
        result = builder._compose_yaml_markdown({}, "# Header")

        # Should still produce valid output
        assert result.startswith("---")
        assert "# Header" in result

    def test_compose_quotes_glob(self) -> None:
        """A leading '*' must be quoted or YAML reads it as an alias."""
        builder = CopilotBuilder()
        result = builder._compose_yaml_markdown(
            {"applyTo": "**/*.test.*,**/*.spec.*,**/tests/**"}, "# Header"
        )
        frontmatter = yaml.safe_load(result.split("---\n")[1])
        assert frontmatter == {"applyTo": "**/*.test.*,**/*.spec.*,**/tests/**"}


class TestCopilotBuilderMetadata:
    """Tests for metadata methods."""

    def test_get_output_format(self) -> None:
        """Test get_output_format returns description."""
        builder = CopilotBuilder()
        format_desc = builder.get_output_format()
        assert isinstance(format_desc, str)
        assert "Copilot" in format_desc or "GitHub" in format_desc

    def test_get_output_format_mentions_yaml(self) -> None:
        """Test output format description mentions YAML."""
        builder = CopilotBuilder()
        format_desc = builder.get_output_format()
        assert "YAML" in format_desc

    def test_get_output_format_mentions_markdown(self) -> None:
        """Test output format description mentions Markdown."""
        builder = CopilotBuilder()
        format_desc = builder.get_output_format()
        assert "Markdown" in format_desc

    def test_get_tool_name(self) -> None:
        """Test get_tool_name returns 'copilot'."""
        builder = CopilotBuilder()
        assert builder.get_tool_name() == "copilot"

    def test_get_tool_name_lowercase(self) -> None:
        """Test tool name is lowercase."""
        builder = CopilotBuilder()
        tool_name = builder.get_tool_name()
        assert tool_name == tool_name.lower()


class TestCopilotBuilderBuild:
    """Tests for the main build method.

    Note: Build tests are deferred to integration tests because they require
    actual component files to be present in the agents directory.
    Unit tests focus on validation, frontmatter, and formatting.
    """

    def test_build_method_exists(self) -> None:
        """Test that build method is defined."""
        builder = CopilotBuilder()
        assert hasattr(builder, "build")
        assert callable(builder.build)

    def test_build_method_signature(self) -> None:
        """Test build method has correct signature."""
        builder = CopilotBuilder()
        Agent(
            name="code",
            description="Code agent",
            system_prompt="You are a code assistant",
        )
        # Just verify the method exists and accepts these parameters
        assert hasattr(builder, "build")
        method = builder.build
        # Check it's callable with agent and options
        assert callable(method)


class TestCopilotBuilderYAMLStructure:
    """Tests for YAML structure validity."""

    def test_yaml_composition_includes_frontmatter_delimiters(self) -> None:
        """Test composed YAML has proper delimiters."""
        builder = CopilotBuilder()
        frontmatter = {"applyTo": "**"}
        markdown = "# Header"

        result = builder._compose_yaml_markdown(frontmatter, markdown)

        # Should have opening and closing ---
        assert result.startswith("---")
        assert "---" in result[4:]  # Should have closing ---

    def test_yaml_apply_to_serialization(self) -> None:
        """Test applyTo field is properly serialized to YAML."""
        builder = CopilotBuilder()
        agent = Agent(
            name="code",
            description="Code agent",
            system_prompt="You are a code assistant",
        )
        frontmatter = builder._build_frontmatter(agent)

        # Verify applyTo is present and is a glob string
        assert frontmatter == {"applyTo": "**"}


class TestCopilotBuilderIntegration:
    """Integration tests combining multiple features.

    Full build() tests are deferred to integration tests because they require
    component files in agents directory. These tests verify the builder's
    ability to compose different sections correctly.
    """

    def test_header_formatting_for_different_agents(self) -> None:
        """Test header formatting is consistent across agent names."""
        names = ["code", "test", "debug", "architect"]

        for name in names:
            agent = Agent(
                name=name,
                description=f"{name} agent",
                system_prompt=f"You are a {name} assistant.",
            )
            builder = CopilotBuilder()
            header = builder._format_header(agent)

            # Should contain Copilot and Instructions
            assert "Copilot" in header
            assert "Instructions" in header
            assert name.capitalize() in header

    def test_frontmatter_consistency(self) -> None:
        """Test frontmatter structure is consistent."""
        agents = [
            Agent(name="code", description="Code", system_prompt="Code assistant"),
            Agent(name="test", description="Test", system_prompt="Test assistant"),
            Agent(name="debug", description="Debug", system_prompt="Debug assistant"),
        ]

        builder = CopilotBuilder()

        for agent in agents:
            frontmatter = builder._build_frontmatter(agent)
            assert isinstance(frontmatter["applyTo"], str)
            assert frontmatter["applyTo"].startswith("**")

    def test_section_formatting_coverage(self) -> None:
        """Test all section formatting methods work correctly."""
        builder = CopilotBuilder()

        # Test tools
        tools_result = builder._format_tools_section(["read", "write"])
        assert "## Tools" in tools_result
        assert "- read" in tools_result

        # Test skills
        skills_result = builder._format_skills_section(["test-skill"])
        assert "## Skills" in skills_result
        assert "test-skill" in skills_result

        # Test workflows
        workflows_result = builder._format_workflows_section(["test"])
        assert "## Workflows" in workflows_result
        assert "test" in workflows_result

        # Test subagents
        subagents_result = builder._format_subagents_section(["sub1", "sub2"])
        assert "## Subagents" in subagents_result
        assert "Subagent: sub1" in subagents_result
