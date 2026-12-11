"""A feature the content uses that a target cannot represent."""

from dataclasses import dataclass

from prompticorn.builders.degradation_policy import DegradationPolicy
from prompticorn.builders.feature import Feature


@dataclass(frozen=True)
class Degradation:
    """One lost feature and the policy that governs it.

    Attributes:
        builder_name: Internal builder key of the target.
        feature: The feature that cannot be represented.
        policy: What to do about it.
        message: User-facing one-line description.
    """

    builder_name: str
    feature: Feature
    policy: DegradationPolicy
    message: str
