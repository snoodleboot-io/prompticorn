"""Warning category for loading content from a newer compatible IR minor."""


class IRCompatibilityWarning(UserWarning):
    """Content declares a newer minor than this build implements."""
