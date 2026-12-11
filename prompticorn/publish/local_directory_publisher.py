"""Publish into a local-directory source (``<root>/<namespace>/<name>/<version>/``)."""

from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from prompticorn.publish.errors import UnsafePublishInputError, VersionExistsError
from prompticorn.publish.publish_input_guard import PublishInputGuard
from prompticorn.publish.source_publisher import SourcePublisher
from prompticorn.publish.staged_artifact import StagedArtifact


class LocalDirectoryPublisher(SourcePublisher):
    """Writes the layout :class:`LocalDirectorySource` reads."""

    def __init__(self, root: Path) -> None:
        self._root = Path(root)

    @property
    def root(self) -> Path:
        return self._root

    def describe(self) -> str:
        return f"directory {self._root}"

    def publish(self, staged: StagedArtifact, force: bool = False) -> str:
        self._root.mkdir(parents=True, exist_ok=True)
        root = self._root.resolve()
        artifact = staged.artifact_id
        parent = root / artifact.namespace / artifact.name
        # Each component comes from a validated ArtifactId, and the resolved path
        # is still checked: a symlinked namespace directory must not carry a
        # publish outside the source.
        for existing in (root / artifact.namespace, parent):
            if existing.is_symlink():
                raise UnsafePublishInputError(
                    f"{existing} is a symlink; refusing to publish through it"
                )
        destination = parent / artifact.version.render()
        PublishInputGuard.contained(root, destination)
        if destination.is_symlink():
            raise UnsafePublishInputError(
                f"{destination} is a symlink; refusing to publish through it"
            )

        if destination.exists() and not force:
            raise VersionExistsError(artifact.render(), self.describe())

        parent.mkdir(parents=True, exist_ok=True)
        # Written beside the destination and renamed in, so a failed or killed
        # publish never leaves a half-written version that looks published.
        partial = parent / f".{artifact.version.render()}.{uuid.uuid4().hex}.partial"
        try:
            partial.mkdir()
            self.write_files(partial, staged)
            if destination.exists():
                shutil.rmtree(destination)
            partial.rename(destination)
        except BaseException:
            shutil.rmtree(partial, ignore_errors=True)
            raise
        return str(destination)
