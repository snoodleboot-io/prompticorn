"""An artifact, read once and ready to be written to a source."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from prompticorn.artifact.artifact_digest import artifact_digest
from prompticorn.artifact.artifact_id import ArtifactId
from prompticorn.publish.artifact_manifest import ArtifactManifest
from prompticorn.sources.artifact_content_source import ArtifactContentSource


@dataclass(frozen=True)
class StagedArtifact:
    """The exact bytes a publish will write, with the digest that certifies them.

    Only the files that make up *units* are staged. A stray file in the
    authoring tree is therefore never published, and nothing is published that
    the digest does not cover.

    Attributes:
        artifact_id: What is being released.
        digest: The artifact digest, as a consumer will recompute it.
        files: Relative posix path to text, including ``artifact.yaml``.
    """

    artifact_id: ArtifactId
    digest: str
    files: dict[str, str]

    @classmethod
    def from_tree(cls, root: Path, manifest: ArtifactManifest) -> StagedArtifact:
        source = ArtifactContentSource(root=root, layer=manifest.artifact_id.render())
        members: list[tuple[str, str]] = []
        files: dict[str, str] = {}
        for unit in source.units():
            path = source.path_for(unit.id)
            if path is None:
                continue
            relative = path.relative_to(source.root).as_posix()
            files[relative] = source.read(unit.id)
            members.append((unit.id.render(), source.digest(unit.id)))
        digest = artifact_digest(members)
        files["artifact.yaml"] = cls._manifest_text(manifest, digest)
        return cls(artifact_id=manifest.artifact_id, digest=digest, files=files)

    @staticmethod
    def _manifest_text(manifest: ArtifactManifest, digest: str) -> str:
        document: dict[str, object] = {
            "name": manifest.artifact_id.coordinate,
            "version": manifest.artifact_id.version.render(),
            "ir_version": str(manifest.ir_version),
        }
        if manifest.description:
            document["description"] = manifest.description
        requires: dict[str, str] = {}
        if manifest.requires_ir is not None:
            requires["ir"] = manifest.requires_ir.render()
        if manifest.requires_prompticorn is not None:
            requires["prompticorn"] = manifest.requires_prompticorn.render()
        if requires:
            document["requires"] = requires
        document["digest"] = digest
        return yaml.safe_dump(document, sort_keys=False)
