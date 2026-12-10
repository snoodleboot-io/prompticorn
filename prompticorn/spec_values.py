"""Helpers for rendering spec values in convention templates.

A spec field can hold either a scalar (``linter: ruff``) or, when its question
allows multiple selections, a list (``linter: [ruff, pyright]``). Templates must
render both as readable text, never as a Python list repr (PRO-170). The helpers
live here, outside ``prompticorn.builders``, so both convention render paths
(``convention_generator`` and the ``CoreFilesLoader``) can share them without an
import cycle through the builders package.
"""

from typing import Any


def as_list(value: Any) -> list[str]:
    """Normalize a scalar-or-list spec value to a list of non-empty strings.

    Args:
        value: A string, a list/tuple/set of values, None, or any other scalar.

    Returns:
        The values as strings, with empty entries dropped.
    """
    if value is None or value == "":
        return []
    if isinstance(value, (list, tuple, set)):
        return [str(item) for item in value if item is not None and str(item) != ""]
    return [str(value)]


def join_values(value: Any) -> str:
    """Render a scalar-or-list spec value as comma-joined text.

    Registered as the ``join_values`` Jinja filter so every scalar slot that may
    hold a multi-select answer renders ``ruff, pyright`` rather than
    ``['ruff', 'pyright']``. Empty values render as ``""`` so the usual
    ``{{ x | join_values or "e.g., ..." }}`` fallback still applies.

    Args:
        value: A string, a list of values, None, or any other scalar.

    Returns:
        Comma-separated text, or an empty string when there is no value.

    Example:
        {{ ['ruff', 'pyright'] | join_values }} -> 'ruff, pyright'
        {{ 'ruff' | join_values }} -> 'ruff'
    """
    return ", ".join(as_list(value))


def _seeded_linters(language: str) -> list[str]:
    """The ``linters`` list init seeds before any question is answered.

    Init seeds ``linters`` from the language's default linter and no question
    ever updates it, so a list equal to this seed carries no user intent.
    """
    # Imported lazily: the registry loads a configuration document, which a
    # pure-formatting module should not do at import time.
    from prompticorn.questions.base.folder_spec import FolderSpecRegistry

    defaults = FolderSpecRegistry.get_language_defaults().get(language.lower()) or {}
    return as_list(defaults.get("linter"))


def effective_linters(spec: dict[str, Any]) -> list[str]:
    """Resolve the ``linters`` list a convention should render.

    ``linters`` is never asked for; init seeds it from the language default
    while the user's answer lands in ``linter``. Rendering the seed verbatim
    contradicts the answer (``Linter: ruff, pyright`` next to ``Additional
    linters: ruff``). So ``linters`` follows ``linter`` unless it was set
    explicitly, meaning it names a tool the linter answer does not and is not
    just the untouched seed.

    Args:
        spec: Folder/language spec dict.

    Returns:
        The linters to render, as a list of strings.
    """
    configured = as_list(spec.get("linter"))
    listed = as_list(spec.get("linters"))
    if not configured:
        return listed
    if not listed or set(listed) <= set(configured):
        return configured
    if listed == _seeded_linters(str(spec.get("language") or "")):
        return configured
    return listed


def register_spec_filters(environment: Any) -> None:
    """Register the spec-value filters on a Jinja2 environment.

    Args:
        environment: A Jinja2 Environment instance.
    """
    environment.filters["join_values"] = join_values
