"""Publish: validate, stage, write. In that order, always."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from prompticorn.artifact.artifact_id import ArtifactId
from prompticorn.publish.artifact_manifest import ArtifactManifest
from prompticorn.publish.artifact_validator import ArtifactValidator
from prompticorn.publish.errors import ValidationFailedError
from prompticorn.publish.source_publisher import SourcePublisher
from prompticorn.publish.staged_artifact import StagedArtifact


@dataclass(frozen=True)
class PublishResult:
    """What a successful publish produced."""

    artifact_id: ArtifactId
    digest: str
    destination: str


class ArtifactPublisher:
    """Publishing is refused unless validation passes; there is no bypass flag.

    ``force`` only permits overwriting an existing *version*; it never skips
    validation.
    """

    def __init__(self, validator: ArtifactValidator | None = None) -> None:
        self._validator = validator or ArtifactValidator()

    def publish(self, root: Path, target: SourcePublisher, force: bool = False) -> PublishResult:
        report = self._validator.validate(root)
        if not report.ok:
            raise ValidationFailedError(report.render())
        manifest = ArtifactManifest.load(root)
        staged = StagedArtifact.from_tree(root, manifest)
        destination = target.publish(staged, force=force)
        return PublishResult(staged.artifact_id, staged.digest, destination)
