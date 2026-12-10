"""Coverage-target presets and their resolution to a targets dict (PRO-181).

``spec.coverage`` may hold either a targets dict (``{"line": 80, ...}``) or a
preset *name* (``standard`` / ``strict`` / ``minimal``). ``init`` resolves the
name when it writes the config, but a hand-written ``.prompticorn.yaml`` keeps
the name — so the render context resolves it again here. Both paths read the one
table below; the coverage question imports it rather than keeping its own copy.
"""

import warnings
from typing import Any

COVERAGE_PRESETS: dict[str, dict[str, int]] = {
    "standard": {
        "line": 80,
        "branch": 70,
        "function": 90,
        "statement": 85,
        "mutation": 80,
        "path": 60,
    },
    "strict": {
        "line": 90,
        "branch": 80,
        "function": 95,
        "statement": 90,
        "mutation": 85,
        "path": 70,
    },
    "minimal": {
        "line": 70,
        "branch": 60,
        "function": 80,
        "statement": 75,
        "mutation": 70,
        "path": 50,
    },
}


class UnknownCoveragePresetWarning(UserWarning):
    """Raised when ``spec.coverage`` names a preset that does not exist."""


def coverage_preset(name: str) -> dict[str, int] | None:
    """Return a copy of the targets for preset ``name``, or None if unknown.

    The lookup ignores case and surrounding whitespace, so ``Standard`` in a
    hand-edited config resolves the same as ``standard``.
    """
    targets = COVERAGE_PRESETS.get(name.strip().lower())
    return dict(targets) if targets is not None else None


def resolve_coverage_targets(coverage: Any) -> dict[str, Any]:
    """Resolve a spec's ``coverage`` value to the targets dict templates render.

    Args:
        coverage: The raw ``spec.coverage`` value — a targets dict, a preset
            name, or empty.

    Returns:
        The targets dict. Empty when coverage is unset, or when it names an
        unknown preset or has an unusable shape (both of which warn rather than
        silently dropping the Coverage Targets section).
    """
    if isinstance(coverage, dict):
        return coverage
    if coverage is None or coverage == "":
        return {}
    if isinstance(coverage, str):
        targets = coverage_preset(coverage)
        if targets is not None:
            return targets
        known = ", ".join(COVERAGE_PRESETS)
        warnings.warn(
            f"Unknown coverage preset {coverage!r} in spec.coverage; expected one of "
            f"{known} or a targets mapping. Coverage targets will be omitted.",
            UnknownCoveragePresetWarning,
            stacklevel=2,
        )
        return {}
    warnings.warn(
        f"spec.coverage must be a preset name or a targets mapping, got "
        f"{type(coverage).__name__}. Coverage targets will be omitted.",
        UnknownCoveragePresetWarning,
        stacklevel=2,
    )
    return {}
