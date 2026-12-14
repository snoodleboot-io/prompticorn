"""Base class and configuration for all builders.

This module defines the Builder interface class that all tool-specific
builders must implement, as well as the BuildOptions configuration class.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from prompticorn.builders.capabilities import enforce, resolve_builder, supports
from prompticorn.builders.capability_usage import agent_features
from prompticorn.builders.feature import Feature
from prompticorn.ir.models import Agent


@dataclass
class BuildOptions:
    """Configuration options for building tool-specific output.

    Attributes:
        variant: Build variant ('minimal' for lightweight output, 'verbose' for detailed)
        agent_name: Name of the agent being built (for context in error messages)
        include_subagents: Whether to include subagents in the output
        include_skills: Whether to include skills in the output
        include_workflows: Whether to include workflows in the output
        include_rules: Whether to include rules in the output
        include_tools: Whether to include tools in the output
    """

    variant: str = "minimal"
    agent_name: str = ""
    include_subagents: bool = True
    include_skills: bool = True
    include_workflows: bool = True
    include_rules: bool = True
    include_tools: bool = True

    def __post_init__(self) -> None:
        """Validate build options after initialization."""
        if self.variant not in ("minimal", "verbose"):
            raise ValueError(f"Invalid variant: {self.variant}. Must be 'minimal' or 'verbose'")


class Builder:
    """Interface class for tool-specific builders.

    All tool-specific builders (Kilo, Claude, Cline, etc.) must inherit
    from this class and implement the interface methods. The builder is
    responsible for transforming Agent IR models into tool-specific output.

    This class defines the interface that all builders must follow,
    ensuring consistent behavior across different tool targets.
    """

    def build(
        self, agent: Agent, options: BuildOptions, config: dict | None = None
    ) -> str | dict[str, Any]:
        """Build tool-specific output from an Agent IR model.

        Args:
            agent: The Agent IR model to build from
            options: Build configuration options

        Returns:
            str or dict depending on the tool's output format.
            String for text-based formats (YAML, JSON strings, Markdown),
            dict for structured formats.

        Raises:
            BuilderValidationError: If the agent model fails validation
            BuilderException: For other builder-specific errors
        """
        raise NotImplementedError(f"{self.__class__.__name__} must implement build()")

    def validate(self, agent: Agent) -> list[str]:
        """Validate an Agent IR model for this builder.

        This method should check all requirements specific to the builder's
        target tool. For example, a Kilo builder might validate that
        required fields are present, while a Cline builder might have
        different requirements.

        Args:
            agent: The Agent IR model to validate

        Returns:
            List of validation error messages. Empty list if valid.
        """
        raise NotImplementedError(f"{self.__class__.__name__} must implement validate()")

    def supports_feature(self, feature_name: str) -> bool:
        """Check if this builder supports a specific feature.

        Answers from the declared capability matrix (``builders/capabilities.py``).
        The legacy names ``tools`` and ``rules`` map to ``tool_restrictions`` and
        ``rules``; a feature name outside the matrix is unsupported. A builder not
        declared in the matrix (custom or third-party) keeps the historical
        default set.

        Args:
            feature_name: The name of the feature to check

        Returns:
            True if the builder emits the feature (fully or partially).
        """
        name = feature_name.lower()
        key = resolve_builder(self.get_tool_name())
        if key is None:
            return name in {"skills", "workflows", "rules", "subagents", "tools"}
        feature = {"tools": Feature.TOOL_RESTRICTIONS}.get(name)
        if feature is None:
            try:
                feature = Feature(name)
            except ValueError:
                return False
        return supports(key, feature)

    def enforce_capabilities(self, agent: Agent) -> None:
        """Apply the degradation policy for features ``agent`` uses but this builder drops.

        Raises:
            UnsupportedFeatureError: If a dropped feature's policy is ``fail``.
        """
        key = resolve_builder(self.get_tool_name())
        if key is not None:
            enforce(key, agent_features(agent))

    def get_output_format(self) -> str:
        """Get a human-readable description of the output format.

        Returns:
            Description of what format this builder outputs (e.g., "YAML", "JSON", "Markdown")
        """
        return "Unknown"

    def write_rules_files(self, output_dir: Path, config: dict | None = None) -> list[str]:
        """Write standalone core/convention rule files for this builder.

        Only builders whose layout sets ``writes_rules`` (Kilo, Windsurf, Aider,
        AmazonQ, Continue, Copilot Chat) emit rule files, and the single-file
        builders (Cline, Cursor, Copilot) use it to start their shared output
        file with the core conventions once; the base implementation is a no-op
        so the caller can invoke it uniformly.

        Args:
            output_dir: Root output directory.
            config: Optional build configuration.

        Returns:
            List of written file paths (empty for builders without rule files).
        """
        return []

    def write_shared_workflows(
        self, output_dir: Path, workflow_names: list[str], variant: str
    ) -> list[str]:
        """Write every workflow's text once into a single-file output.

        Only the single-file builders (Cline, Cursor, Copilot), whose layout
        sets ``shares_workflows``, implement this: their agent blocks list
        workflows by name instead of inlining them per agent (PRO-192). The
        base implementation is a no-op.

        Args:
            output_dir: Root output directory.
            workflow_names: Distinct workflow names used by the built agents.
            variant: Variant to load (minimal/verbose).

        Returns:
            List of written file paths (empty for builders without one).
        """
        return []

    def write_shared_skills(self, output_dir: Path, skill_names: list[str]) -> list[str]:
        """Write every skill's reference once into a single-file output.

        Only builders whose layout sets ``shares_skills`` (Cline) implement
        this: their agent blocks list skills by name instead of repeating each
        reference per agent (PRO-200). The base implementation is a no-op.

        Args:
            output_dir: Root output directory.
            skill_names: Distinct skill names used by the built agents.

        Returns:
            List of written file paths (empty for builders without one).
        """
        return []

    def get_tool_name(self) -> str:
        """Get the name of the tool this builder targets.

        Returns:
            The tool name (e.g., 'kilo', 'claude', 'cline')
        """
        return self.__class__.__name__.replace("Builder", "").lower()
