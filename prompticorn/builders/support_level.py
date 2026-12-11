"""How well a builder can express a feature."""

from enum import Enum


class SupportLevel(str, Enum):
    """Whether, and how faithfully, a builder emits a feature."""

    #: Emitted natively, in the target tool's own primitive for it.
    SUPPORTED = "supported"
    #: Emitted, but approximated (folded into prose, a shared file, another primitive).
    PARTIAL = "partial"
    #: Not emitted at all; the content is dropped.
    UNSUPPORTED = "unsupported"
