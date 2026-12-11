"""The contract for entry-point artifact providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class ArtifactProvider(ABC):
    """Generates an artifact tree from some internal system.

    Register it in the ``prompticorn.artifact_providers`` entry-point group::

        [project.entry-points."prompticorn.artifact_providers"]
        wiki = "acme_prompts.provider:WikiProvider"

    A provider is Python and runs with the user's full privileges. It is never
    imported by discovery or listing; only ``prompticorn artifact generate
    <name>`` loads it, by name, on explicit request.
    """

    @abstractmethod
    def generate(self, output: Path) -> None:
        """Write the artifact tree (``artifact.yaml`` plus units) into ``output``.

        Use :mod:`prompticorn.api` with ``root=output`` for the units.
        """
