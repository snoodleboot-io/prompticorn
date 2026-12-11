"""What is known about a provider without running it."""

from __future__ import annotations

from dataclasses import dataclass

from prompticorn.publish.trust_level import TrustLevel


@dataclass(frozen=True)
class ProviderInfo:
    """A discovered entry point. Nothing has been imported to produce this."""

    name: str
    target: str
    distribution: str | None

    @property
    def trust(self) -> TrustLevel:
        return TrustLevel.CODE
