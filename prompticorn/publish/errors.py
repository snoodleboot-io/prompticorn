"""What can go wrong authoring or publishing an artifact (PRO-126)."""

from __future__ import annotations


class PublishError(Exception):
    """Base class for every error raised by the publish package."""


class ArtifactManifestError(PublishError):
    """``artifact.yaml`` is missing, unreadable, or does not match its schema."""

    def __init__(self, location: str, reason: str) -> None:
        super().__init__(f"{location}: {reason}")
        self.location = location
        self.reason = reason


class ValidationFailedError(PublishError):
    """Publishing was refused because ``validate`` found errors."""

    def __init__(self, summary: str) -> None:
        super().__init__(f"artifact is not valid, so it was not published:\n{summary}")
        self.summary = summary


class VersionExistsError(PublishError):
    """The version is already published; versions are immutable unless forced."""

    def __init__(self, artifact: str, target: str) -> None:
        super().__init__(
            f"{artifact} is already published to {target}. Versions are immutable; "
            "bump the version, or pass --force to overwrite it deliberately "
            "(consumers pinned to the old digest will then fail verification)."
        )
        self.artifact = artifact
        self.target = target


class InvalidPublishTargetError(PublishError):
    """``--to`` does not name a usable source."""


class UnsafePublishInputError(PublishError):
    """A name, ref, URL or path was refused before reaching git or the filesystem."""


class GitPublishError(PublishError):
    """git failed while publishing."""


class ProviderError(PublishError):
    """An entry-point provider could not be found, loaded, or run."""
