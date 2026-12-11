"""``artifact.yaml``: what an artifact says about itself."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from prompticorn.artifact.artifact_id import ArtifactId
from prompticorn.artifact.errors import ArtifactError
from prompticorn.artifact.version_range import VersionRange
from prompticorn.ir.exceptions import InvalidIRVersionError
from prompticorn.ir.versioning.ir_version import IRVersion
from prompticorn.publish.errors import ArtifactManifestError

MANIFEST_FILENAME = "artifact.yaml"


@dataclass(frozen=True)
class ArtifactManifest:
    """The validated contents of an artifact's ``artifact.yaml``.

    Attributes:
        artifact_id: ``name`` and ``version`` combined, so an artifact cannot
            declare a coordinate the rest of the system would reject.
        ir_version: The IR schema this artifact's units are written against.
        description: Free text.
        requires_ir: Range of IR versions the artifact needs, if constrained.
        requires_prompticorn: Range of prompticorn versions it needs, if any.
        digest: Present only once published; the authoring tree has none.
    """

    artifact_id: ArtifactId
    ir_version: IRVersion
    description: str = ""
    requires_ir: VersionRange | None = None
    requires_prompticorn: VersionRange | None = None
    digest: str | None = None

    @classmethod
    def known_keys(cls) -> frozenset[str]:
        return frozenset({"name", "version", "ir_version", "description", "requires", "digest"})

    @classmethod
    def load(cls, root: Path) -> ArtifactManifest:
        """Read and validate ``<root>/artifact.yaml``.

        Raises:
            ArtifactManifestError: Naming the file and what is wrong. Unknown
                keys are errors rather than ignored ones, for the same reason as
                everywhere else here: an ignored key is one the author believes
                is doing something.
        """
        path = root / MANIFEST_FILENAME
        if not path.is_file():
            raise ArtifactManifestError(str(path), f"no {MANIFEST_FILENAME} found")
        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
            raise ArtifactManifestError(str(path), f"unreadable: {error}") from error
        return cls.parse(raw, str(path))

    @classmethod
    def parse(cls, raw: Any, location: str) -> ArtifactManifest:
        if not isinstance(raw, dict):
            raise ArtifactManifestError(location, "must be a mapping")
        unknown = sorted(str(k) for k in set(raw) - cls.known_keys())
        if unknown:
            raise ArtifactManifestError(
                location,
                f"unknown key(s) {unknown}; understood keys are {sorted(cls.known_keys())}",
            )
        name = raw.get("name")
        version = raw.get("version")
        if not isinstance(name, str) or not name:
            raise ArtifactManifestError(location, "'name' is required and must be a string")
        if not isinstance(version, str) or not version:
            raise ArtifactManifestError(
                location, "'version' is required and must be a quoted semver string"
            )
        try:
            artifact_id = ArtifactId.parse(f"{name}@{version}")
        except ArtifactError as error:
            raise ArtifactManifestError(location, str(error)) from error
        try:
            ir_version = IRVersion.parse(raw.get("ir_version"), location)
        except InvalidIRVersionError as error:
            raise ArtifactManifestError(location, str(error)) from error

        description = raw.get("description", "")
        if not isinstance(description, str):
            raise ArtifactManifestError(location, "'description' must be a string")
        digest = raw.get("digest")
        if digest is not None and not isinstance(digest, str):
            raise ArtifactManifestError(location, "'digest' must be a string")

        requires = raw.get("requires") or {}
        if not isinstance(requires, dict):
            raise ArtifactManifestError(location, "'requires' must be a mapping")
        bad = sorted(str(k) for k in set(requires) - {"ir", "prompticorn"})
        if bad:
            raise ArtifactManifestError(
                location, f"unknown 'requires' key(s) {bad}; expected 'ir' and/or 'prompticorn'"
            )
        return cls(
            artifact_id=artifact_id,
            ir_version=ir_version,
            description=description,
            requires_ir=cls._range(requires, "ir", location),
            requires_prompticorn=cls._range(requires, "prompticorn", location),
            digest=digest,
        )

    @staticmethod
    def _range(requires: dict[str, Any], key: str, location: str) -> VersionRange | None:
        spec = requires.get(key)
        if spec is None:
            return None
        if not isinstance(spec, str):
            raise ArtifactManifestError(location, f"requires.{key} must be a range string")
        try:
            return VersionRange.parse(spec)
        except ArtifactError as error:
            raise ArtifactManifestError(location, f"requires.{key}: {error}") from error
