"""Custom exceptions for the IR layer.

This module defines custom exceptions for parsing, loading, and validating
IR models from files and configuration sources.
"""


class IRException(Exception):
    """Base exception for all IR layer errors."""

    pass


class ParseError(IRException):
    """Raised when parsing a file fails (YAML, Markdown, or other format)."""

    pass


class MissingFileError(IRException):
    """Raised when a required file is missing."""

    pass


class ValidationError(IRException):
    """Raised when a loaded model fails validation."""

    pass


class IRCompatibilityError(IRException):
    """Base for failures of the IR version compatibility check at load."""

    pass


class InvalidIRVersionError(IRCompatibilityError):
    """Raised when a declared ``ir_version`` is not ``MAJOR`` or ``MAJOR.MINOR``."""

    pass


class IncompatibleIRVersionError(IRCompatibilityError):
    """Raised when an artifact declares an IR major this build cannot read.

    Attributes:
        artifact: The artifact or unit the content was loaded from.
        declared: The ``ir_version`` the content declares.
        supported: The ``ir_version`` this build implements.
    """

    def __init__(self, artifact: str, declared: str, supported: str) -> None:
        self.artifact = artifact
        self.declared = declared
        self.supported = supported
        super().__init__(
            f"{artifact}: declares ir_version {declared} but this prompticorn "
            f"implements ir_version {supported}; the major versions differ so the "
            f"content cannot be loaded. Upgrade prompticorn or republish the "
            f"artifact against ir_version {supported}."
        )


class UnknownIRFieldError(IRCompatibilityError):
    """Raised when content carries fields its declared ir_version does not define."""

    def __init__(self, artifact: str, declared: str, fields: list[str]) -> None:
        self.artifact = artifact
        self.declared = declared
        self.fields = fields
        super().__init__(
            f"{artifact}: unknown field(s) {', '.join(sorted(fields))} for "
            f"ir_version {declared}. Fields are only accepted unknown when the "
            f"content declares a newer compatible minor; check for typos or "
            f"declare the ir_version that defines them."
        )
