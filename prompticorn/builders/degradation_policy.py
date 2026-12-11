"""What happens when content asks for a feature a target cannot represent."""

from enum import Enum


class DegradationPolicy(str, Enum):
    """Per-feature response to an unsupported feature.

    ``OMIT`` is not silent: at default verbosity it still surfaces as a brief
    notice naming what was omitted. The three differ in severity only.
    """

    #: Raise :class:`UnsupportedFeatureError`; nothing is generated.
    FAIL = "fail"
    #: Emit a warning, then carry on without the feature.
    WARN = "warn"
    #: Drop the feature and record a one-line "omitted" notice.
    OMIT = "omit"
