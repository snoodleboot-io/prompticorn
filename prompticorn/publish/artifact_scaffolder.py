"""``prompticorn artifact init``: a valid starting tree."""

from __future__ import annotations

from pathlib import Path

import yaml

from prompticorn.artifact.artifact_id import ArtifactId
from prompticorn.artifact.errors import ArtifactError
from prompticorn.artifact.semantic_version import SemanticVersion
from prompticorn.ir.versioning.ir_version import IRVersion
from prompticorn.publish.artifact_manifest import MANIFEST_FILENAME
from prompticorn.publish.artifact_tree_writer import ArtifactTreeWriter
from prompticorn.publish.errors import PublishError
from prompticorn.text_writer import write_text


class ArtifactScaffolder:
    """Creates ``artifact.yaml`` plus one example of each unit kind."""

    def scaffold(self, name: str, directory: Path, version: str = "0.1.0") -> Path:
        """Create the tree at ``directory``.

        Raises:
            PublishError: If the name or version is invalid, or the directory is
                already in use. Nothing is overwritten.
        """
        try:
            artifact_id = ArtifactId.parse(f"{name}@{version}")
            SemanticVersion.parse(version)
        except ArtifactError as error:
            raise PublishError(str(error)) from error

        directory = Path(directory)
        if directory.exists() and any(directory.iterdir()):
            raise PublishError(f"{directory} already exists and is not empty; nothing was written")
        directory.mkdir(parents=True, exist_ok=True)

        ir = IRVersion.current()
        manifest = {
            "name": artifact_id.coordinate,
            "version": version,
            "ir_version": str(ir),
            "description": f"{artifact_id.name} artifact",
            "requires": {"ir": f">={ir.major}.{ir.minor}.0,<{ir.major + 1}.0.0"},
        }
        write_text(directory / MANIFEST_FILENAME, yaml.safe_dump(manifest, sort_keys=False))

        writer = ArtifactTreeWriter(directory)
        unit = artifact_id.name
        writer.add_agent(
            unit, f"Example agent from {artifact_id.coordinate}", "Describe the agent here."
        )
        writer.add_skill(
            unit, f"Example skill from {artifact_id.coordinate}", "Describe the skill here."
        )
        writer.add_workflow(
            unit, f"Example workflow from {artifact_id.coordinate}", ["First step", "Second step"]
        )
        return directory
