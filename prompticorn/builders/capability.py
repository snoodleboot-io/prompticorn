"""One cell of the capability matrix."""

from dataclasses import dataclass

from prompticorn.builders.support_level import SupportLevel


@dataclass(frozen=True)
class Capability:
    """A builder's declared support for one feature.

    Attributes:
        level: How faithfully the feature is emitted.
        note: Short, user-facing detail on where or how (may be empty).
    """

    level: SupportLevel
    note: str = ""

    @property
    def emitted(self) -> bool:
        """Whether the builder produces any output for the feature."""
        return self.level is not SupportLevel.UNSUPPORTED
