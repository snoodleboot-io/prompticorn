"""The load-time IR compatibility check."""

import warnings
from typing import Any, ClassVar

from prompticorn.ir.exceptions import IncompatibleIRVersionError, UnknownIRFieldError
from prompticorn.ir.versioning.ir_compatibility_warning import IRCompatibilityWarning
from prompticorn.ir.versioning.ir_version import IRVersion


class IRCompatibility:
    """Applies the policy in docs/reference/IR_VERSIONING.reference.md.

    * different major: :class:`IncompatibleIRVersionError`;
    * newer minor: loads, with ONE warning per document, and unknown fields are
      carried through (not dropped);
    * same or older minor: unknown fields are rejected, because that version
      defines every field it may legitimately contain.

    Authoring metadata (``category``, ``tags``...) is accepted without being IR:
    it is documented, not silently dropped, and never reaches a builder.
    """

    authoring_metadata: ClassVar[frozenset[str]] = frozenset(
        {
            "agent",
            "category",
            "languages",
            "minimal",
            "mode",
            "permissions",
            "related_workflows",
            "skills",
            "subagents",
            "tags",
            "tools",
            "type",
            "variant",
            "version",
            "when_to_use",
            "workflows",
        }
    )

    def __init__(self, supported: IRVersion | None = None) -> None:
        self._supported = supported or IRVersion.current()

    def declared(self, raw: dict[str, Any], artifact: str) -> IRVersion:
        """Check only the declared version; return it."""
        declared = IRVersion.parse(raw.get("ir_version"), artifact)
        if declared.major != self._supported.major:
            raise IncompatibleIRVersionError(artifact, str(declared), str(self._supported))
        return declared

    def admit(self, raw: dict[str, Any], known_fields: frozenset[str], artifact: str) -> list[str]:
        """Check one document's frontmatter.

        Returns:
            The unknown field names accepted under a newer minor (empty
            otherwise), so the caller can carry them through.

        Raises:
            InvalidIRVersionError: malformed ``ir_version``.
            IncompatibleIRVersionError: different major.
            UnknownIRFieldError: unknown fields under a non-newer minor.
        """
        declared = self.declared(raw, artifact)
        unknown = sorted(
            k
            for k in raw
            if k not in known_fields and k != "ir_version" and k not in self.authoring_metadata
        )
        if declared.minor > self._supported.minor:
            detail = (
                f"; unknown fields carried through unchanged: {', '.join(unknown)}"
                if unknown
                else ""
            )
            warnings.warn(
                f"{artifact}: declares ir_version {declared}, newer than the "
                f"{self._supported} this prompticorn implements{detail}",
                IRCompatibilityWarning,
                stacklevel=3,
            )
            return unknown
        if unknown:
            raise UnknownIRFieldError(artifact, str(declared), unknown)
        return []
