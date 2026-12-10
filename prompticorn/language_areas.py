"""Configured language areas for the core conventions' Repository Structure (PRO-180).

The core conventions used to print a fixed illustration (``/frontend`` →
TypeScript, ``/backend`` → Python, ``/shared`` → Go) whatever the config said.
These helpers turn the configured spec(s) into the rows that section renders, so
both render paths — ``convention_generator`` and ``CoreFilesLoader`` — list the
same folders from the same config.
"""

from typing import Any


def language_areas(specs: Any) -> list[dict[str, str]]:
    """Return one area per configured spec that names a language.

    Args:
        specs: ``config["spec"]`` — a single spec dict (single-language or
            mixed-collocation) or a list of folder specs
            (multi-language-monorepo). Anything else yields no areas.

    Returns:
        Dicts with ``folder``, ``language``, ``type``, ``subtype`` and ``kind``
        (``type (subtype)``, or whichever of the two is set), in config order.
        Missing values are empty strings so templates can test them directly.
    """
    if isinstance(specs, dict):
        specs = [specs]
    if not isinstance(specs, list):
        return []

    areas: list[dict[str, str]] = []
    for spec in specs:
        if not isinstance(spec, dict) or not spec.get("language"):
            continue
        area_type = str(spec.get("type") or "")
        subtype = str(spec.get("subtype") or "")
        if area_type and subtype:
            kind = f"{area_type} ({subtype})"
        else:
            kind = area_type or subtype
        areas.append(
            {
                "folder": str(spec.get("folder") or ""),
                "language": str(spec["language"]),
                "type": area_type,
                "subtype": subtype,
                "kind": kind,
            }
        )
    return areas


def area_languages(areas: list[dict[str, str]]) -> list[str]:
    """Distinct languages across ``areas``, in first-seen order."""
    return list(dict.fromkeys(area["language"] for area in areas))
