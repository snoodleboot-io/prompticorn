"""Where a staged artifact gets written."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from prompticorn.publish.publish_input_guard import PublishInputGuard
from prompticorn.publish.staged_artifact import StagedArtifact
from prompticorn.text_writer import write_text


class SourcePublisher(ABC):
    """Writes one staged artifact to a source, immutably unless forced."""

    @abstractmethod
    def describe(self) -> str:
        """Short name of the destination, for messages."""

    @abstractmethod
    def publish(self, staged: StagedArtifact, force: bool = False) -> str:
        """Write ``staged``.

        Args:
            staged: What to write.
            force: Overwrite an already-published version. Off by default:
                a version is a promise that its bytes never change.

        Returns:
            A description of where it went.

        Raises:
            VersionExistsError: The version exists and ``force`` is false.
            UnsafePublishInputError: A value was refused before use.
            GitPublishError: git failed.
        """

    @staticmethod
    def write_files(destination: Path, staged: StagedArtifact) -> None:
        """Write every staged file under ``destination``, refusing escapes."""
        for relative, text in sorted(staged.files.items()):
            target = PublishInputGuard.contained(destination, destination / relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            write_text(target, text)
