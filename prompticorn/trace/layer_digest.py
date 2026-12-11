"""A layer and the digest of the copy of a unit it carries (PRO-120)."""

from __future__ import annotations

from dataclasses import dataclass

LAYER_KEY = "layer"
DIGEST_KEY = "digest"


@dataclass(frozen=True)
class LayerDigest:
    """One layer's copy of one unit.

    Attributes:
        layer: The layer's name, as provenance headers and the lock name it.
        digest: Canonical sha256 of the unit as that layer authored it, before
            patches or slots, so it is comparable with the lock's digest.
    """

    layer: str
    digest: str

    def to_mapping(self) -> dict[str, str]:
        return {LAYER_KEY: self.layer, DIGEST_KEY: self.digest}

    @classmethod
    def from_mapping(cls, mapping: dict[str, str]) -> LayerDigest:
        return cls(layer=mapping[LAYER_KEY], digest=mapping[DIGEST_KEY])
