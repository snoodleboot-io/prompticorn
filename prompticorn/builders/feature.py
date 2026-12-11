"""The features a builder may or may not be able to express."""

from enum import Enum


class Feature(str, Enum):
    """One capability axis of the builder capability matrix (PRO-114).

    The value is the stable id used in docs and CLI output.
    """

    AGENTS = "agents"
    SUBAGENTS = "subagents"
    SKILLS = "skills"
    WORKFLOWS = "workflows"
    RULES = "rules"
    GLOB_SCOPED_RULES = "glob_scoped_rules"
    ROOT_INSTRUCTIONS = "root_instructions"
    TOOL_RESTRICTIONS = "tool_restrictions"
    PERMISSIONS = "permissions"
