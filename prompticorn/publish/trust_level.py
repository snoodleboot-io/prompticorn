"""The two trust levels an artifact can carry, kept deliberately distinct."""

from __future__ import annotations

from enum import Enum


class TrustLevel(Enum):
    """How much a consumer is trusting by using something.

    ``DECLARATIVE`` is inert data. Nothing in it runs; what arrives is checked
    against its digest, so the worst a malicious one can do is say something
    misleading in prompt text, which a reviewer can read.

    ``CODE`` is an entry-point provider: Python that executes when it is
    imported. Installing one is exactly as trusting as installing any other
    dependency, and a digest does not change that.
    """

    DECLARATIVE = "declarative"
    CODE = "code"

    @property
    def summary(self) -> str:
        if self is TrustLevel.DECLARATIVE:
            return "declarative data, verified by digest; nothing executes"
        return "executes Python on import; same trust as any installed dependency"
