"""The version of the Agent IR schema."""

import re
from dataclasses import dataclass
from typing import Any, ClassVar

from prompticorn.ir.exceptions import InvalidIRVersionError


@dataclass(frozen=True, order=True)
class IRVersion:
    """An ``ir_version``: ``MAJOR`` or ``MAJOR.MINOR``.

    There is no patch component: patches cannot change the schema.
    Absent means v1.0 by definition.
    """

    major: int
    minor: int = 0

    _pattern: ClassVar[re.Pattern[str]] = re.compile(r"^(0|[1-9][0-9]*)(?:\.(0|[1-9][0-9]*))?$")

    @classmethod
    def current(cls) -> "IRVersion":
        """The IR version this build implements."""
        return cls(1, 0)

    @classmethod
    def parse(cls, value: Any, artifact: str = "<memory>") -> "IRVersion":
        """Parse a declared value; ``None`` means v1.0.

        YAML may hand us ``1`` or ``1.0`` as numbers, so non-strings are
        stringified. Bools and anything not matching the grammar are rejected.
        """
        if value is None:
            return cls(1, 0)
        if isinstance(value, bool) or not isinstance(value, (str, int, float)):
            raise InvalidIRVersionError(
                f"{artifact}: ir_version must be 'MAJOR.MINOR', got {value!r}"
            )
        match = cls._pattern.match(str(value).strip())
        if match is None:
            raise InvalidIRVersionError(
                f"{artifact}: ir_version must be 'MAJOR.MINOR', got {value!r}"
            )
        return cls(int(match.group(1)), int(match.group(2) or 0))

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}"
