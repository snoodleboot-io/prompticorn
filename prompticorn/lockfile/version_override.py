"""Resolving ``upgrade --to <version>`` against the declared sources (PRO-122).

The manifest declares a *range*; ``--to`` picks one version inside it. The
override is applied to a copy of the manifest in memory, so the manifest on disk
is never edited behind the author's back. A version outside the declared range
is refused with the instruction to widen the range deliberately: honouring it
would write a lock the manifest immediately contradicts, and the next build
would re-resolve it away.
"""

from __future__ import annotations

import copy

from prompticorn.artifact.artifact_requirement import ArtifactRequirement
from prompticorn.artifact.errors import ArtifactError
from prompticorn.artifact.semantic_version import SemanticVersion
from prompticorn.artifact.version_range import VersionRange
from prompticorn.lockfile.errors import UpgradeError
from prompticorn.manifest.manifest_schema import ARTIFACTS_KEY, ManifestSchema

_TARGET_SEPARATOR = "@"


class VersionOverride:
    """Pins declared, sourced artifacts to one requested version."""

    @classmethod
    def apply(cls, config: dict, to: str) -> dict:
        """A copy of ``config`` with the requested version substituted.

        Args:
            config: The loaded manifest.
            to: ``<version>``, applied to every artifact declared with a source,
                or ``<namespace/name>@<version>`` for one artifact.

        Raises:
            UpgradeError: If the version is malformed, outside a declared range,
                or there is no sourced artifact to apply it to.
        """
        target, _, raw_version = to.rpartition(_TARGET_SEPARATOR)
        try:
            version = SemanticVersion.parse(raw_version)
        except ArtifactError as error:
            raise UpgradeError(f"--to {to!r} is not a version: {error}") from error

        declarations = ManifestSchema.parse(config).artifacts
        updated = copy.deepcopy(config)
        applied = 0
        for index, declaration in enumerate(declarations):
            if declaration.source is None:
                continue
            requirement: ArtifactRequirement = declaration.requirement
            if target and requirement.coordinate != target:
                continue
            if not requirement.version_range.contains(version):
                raise UpgradeError(
                    f"{version.render()} is outside the range "
                    f"{requirement.version_range.render()!r} declared for "
                    f"{requirement.coordinate}. Widen the range in the manifest "
                    "first; upgrade does not edit it."
                )
            updated[ARTIFACTS_KEY][index]["version"] = VersionRange.exact(version).render()
            applied += 1

        if applied == 0:
            raise UpgradeError(
                f"--to {to!r} matches no artifact declared with a source; "
                "bundled artifacts move with prompticorn itself."
            )
        return updated
