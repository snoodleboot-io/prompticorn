"""Finds and (only on request) runs entry-point artifact providers."""

from __future__ import annotations

import re
from collections.abc import Callable
from importlib import metadata
from pathlib import Path

from prompticorn.publish.artifact_provider import ArtifactProvider
from prompticorn.publish.errors import ProviderError
from prompticorn.publish.provider_info import ProviderInfo


class ProviderDiscovery:
    """Listing is metadata only. Running imports the provider's code.

    Args:
        entry_points: Returns the entry points for a group. Injected so tests
            do not need to install a distribution.
    """

    group = "prompticorn.artifact_providers"
    _name = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")

    def __init__(
        self,
        entry_points: Callable[[str], metadata.EntryPoints] | None = None,
    ) -> None:
        self._entry_points = entry_points or (lambda group: metadata.entry_points(group=group))

    def discover(self) -> list[ProviderInfo]:
        """Registered providers, sorted by name. Imports nothing."""
        found = []
        for entry in self._entry_points(self.group):
            dist = getattr(entry, "dist", None)
            found.append(
                ProviderInfo(
                    name=entry.name,
                    target=entry.value,
                    distribution=dist.name if dist is not None else None,
                )
            )
        return sorted(found, key=lambda info: info.name)

    def generate(self, name: str, output: Path) -> ProviderInfo:
        """Load the provider called ``name`` and run it into ``output``.

        This is the only place provider code is imported, and it happens only
        because the user named the provider.

        Raises:
            ProviderError: Unknown name, failed import, wrong type, or a
                provider that raised.
        """
        if self._name.fullmatch(name) is None:
            raise ProviderError(f"{name!r} is not a valid provider name")
        matches = [e for e in self._entry_points(self.group) if e.name == name]
        if not matches:
            known = ", ".join(info.name for info in self.discover()) or "none"
            raise ProviderError(f"no provider named {name!r} (registered: {known})")
        entry = matches[0]
        try:
            loaded = entry.load()
            provider = loaded() if isinstance(loaded, type) else loaded
        except Exception as error:
            raise ProviderError(f"provider {name!r} failed to load: {error}") from error
        if not isinstance(provider, ArtifactProvider):
            raise ProviderError(
                f"provider {name!r} ({entry.value}) is not an ArtifactProvider subclass"
            )
        try:
            provider.generate(output)
        except Exception as error:
            raise ProviderError(f"provider {name!r} failed: {error}") from error
        dist = getattr(entry, "dist", None)
        return ProviderInfo(name, entry.value, dist.name if dist is not None else None)
