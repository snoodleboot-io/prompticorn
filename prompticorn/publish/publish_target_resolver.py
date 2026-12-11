"""Turns ``--to <source>`` into something that can be written to."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from prompticorn.manifest.errors import ManifestError
from prompticorn.manifest.manifest_schema import ManifestSchema
from prompticorn.manifest.source_declaration import SourceDeclaration
from prompticorn.manifest.source_type import SourceType
from prompticorn.publish.errors import InvalidPublishTargetError
from prompticorn.publish.git_publisher import GitPublisher
from prompticorn.publish.local_directory_publisher import LocalDirectoryPublisher
from prompticorn.publish.source_publisher import SourcePublisher
from prompticorn.sources.artifact_source import ArtifactSource
from prompticorn.sources.git_source import GitSource
from prompticorn.sources.local_directory_source import LocalDirectorySource
from prompticorn.sources.source_factory import build_artifact_source


class PublishTargetResolver:
    """Resolves a ``--to`` value, in this order:

    1. ``git:<url>`` or ``dir:<path>``: explicit, never guessed.
    2. A source name declared under ``sources:`` in the project manifest.
    3. An existing directory: a git repository (bare, or with ``.git``) is a git
       source, anything else a local-directory source.
    4. Something shaped like a git URL (``scheme://...`` or ``user@host:path``).

    With no value, the manifest's only non-builtin source, if there is exactly
    one. Anything ambiguous is an error rather than a guess about where to write.
    """

    _url_shape = re.compile(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*://|[\w.-]+@[\w.-]+:)")

    def __init__(self, project_root: Path, manifest_config: dict[str, Any] | None = None) -> None:
        self._root = Path(project_root)
        self._config = manifest_config or {}

    def resolve(self, spec: str | None) -> SourcePublisher:
        declared = self._declared()
        if spec is None:
            writable = [d for d in declared if d.type is not SourceType.BUILTIN]
            if len(writable) != 1:
                raise InvalidPublishTargetError(
                    "no --to given and the manifest does not declare exactly one source "
                    f"({len(writable)} found); pass --to <source>"
                )
            return self._from_declaration(writable[0])

        if spec.startswith("git:"):
            return GitPublisher(spec.removeprefix("git:"))
        if spec.startswith("dir:"):
            return LocalDirectoryPublisher(self._path(spec.removeprefix("dir:")))

        for declaration in declared:
            if declaration.name == spec:
                return self._from_declaration(declaration)

        if self._url_shape.match(spec):
            return GitPublisher(spec)
        path = self._path(spec)
        if path.is_dir():
            return GitPublisher(str(path)) if self._is_git(path) else LocalDirectoryPublisher(path)
        raise InvalidPublishTargetError(
            f"{spec!r} is not a declared source, an existing directory, or a git URL. "
            "Use git:<url> or dir:<path> to be explicit."
        )

    def read_sources(self, spec: str | None) -> list[ArtifactSource]:
        """Sources to *read* from: one named by ``spec``, or every declared one.

        Uses the same ``spec`` forms as :meth:`resolve`, so ``artifact list
        --from X`` and ``publish --to X`` always mean the same place.
        """
        if spec is None:
            built = (build_artifact_source(d, self._root) for d in self._declared())
            return [source for source in built if source is not None]
        publisher = self.resolve(spec)
        if isinstance(publisher, GitPublisher):
            return [GitSource(publisher.url, name=spec)]
        if isinstance(publisher, LocalDirectoryPublisher):
            return [LocalDirectorySource(publisher.root, name=spec)]
        raise InvalidPublishTargetError(f"cannot read from {spec!r}")

    # -- helpers -------------------------------------------------------------

    def _declared(self) -> tuple[SourceDeclaration, ...]:
        try:
            return ManifestSchema.parse(self._config).sources
        except ManifestError as error:
            raise InvalidPublishTargetError(f"the project manifest is invalid: {error}") from error

    def _from_declaration(self, declaration: SourceDeclaration) -> SourcePublisher:
        if declaration.type is SourceType.BUILTIN or declaration.location is None:
            raise InvalidPublishTargetError(
                f"source {declaration.name!r} is the bundled content and cannot be published to"
            )
        if declaration.type is SourceType.GIT:
            return GitPublisher(declaration.location)
        return LocalDirectoryPublisher(self._path(declaration.location))

    def _path(self, raw: str) -> Path:
        path = Path(raw).expanduser()
        return path if path.is_absolute() else self._root / path

    @staticmethod
    def _is_git(path: Path) -> bool:
        return (path / ".git").exists() or (
            (path / "HEAD").is_file() and (path / "objects").is_dir()
        )
