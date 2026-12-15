"""Importing prompticorn prints nothing, whichever module is entered first (PRO-206).

`prompticorn/__init__.py` imports every module to fill the sweet_tea registry.
A cycle between packages makes one of those imports fail part-way, and sweet_tea
reports it as a ``SweetTeaWarning`` on stderr. That used to hit every CLI run
(``store`` -> ``lockfile`` -> ``sources`` -> ``store``) and forced
``prompticorn.api`` to import its writer lazily. These run in a fresh
interpreter because an already-warmed ``sys.modules`` hides the problem.
"""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

import pytest

import prompticorn.store

ENTRY_POINTS = [
    "prompticorn",
    "prompticorn.api",
    "prompticorn.publish",
    "prompticorn.sources",
    "prompticorn.lockfile",
    "prompticorn.store",
    "prompticorn.store.install_recorder",
]


def _import_in_fresh_interpreter(module: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-W", "error::Warning", "-c", f"import {module}"],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize("module", ENTRY_POINTS)
def test_import_is_silent_and_succeeds_in_a_clean_interpreter(module: str) -> None:
    result = _import_in_fresh_interpreter(module)

    assert result.stderr == ""
    assert result.returncode == 0


def test_api_and_publish_together_in_either_order() -> None:
    for first, second in (("api", "publish"), ("publish", "api")):
        result = subprocess.run(
            [
                sys.executable,
                "-W",
                "error::Warning",
                "-c",
                f"import prompticorn.{first}, prompticorn.{second}",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.stderr == ""
        assert result.returncode == 0


def test_the_store_barrel_does_not_import_the_lockfile_side() -> None:
    """The structural fix: the cycle was the store package pulling in the lock."""
    barrel = Path(prompticorn.store.__file__)
    tree = ast.parse(barrel.read_text(encoding="utf-8"))
    imported = {node.module for node in tree.body if isinstance(node, ast.ImportFrom)}

    assert "prompticorn.store.install_recorder" not in imported
    assert not any(name and name.startswith("prompticorn.lockfile") for name in imported)


def test_running_a_module_with_dash_m_is_silent() -> None:
    """The registry scan imports the -m target before runpy runs it; the
    package filters exactly that runpy notice, so entry points stay quiet."""
    result = subprocess.run(
        [sys.executable, "-m", "prompticorn.builders.capability_docs", "--check"],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.stderr == "", result.stderr
