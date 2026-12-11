"""A project that cannot be acted on, reported without printing (PRO-129)."""

from __future__ import annotations


class ProjectUnavailable(Exception):  # noqa: N818 - a condition, read as a status
    """The directory has no manifest, no selected tool, or an unknown tool.

    Raised by :meth:`ProjectContext.load_quietly` for callers that handle many projects
    and must report each one's problem instead of aborting the whole run.
    """
