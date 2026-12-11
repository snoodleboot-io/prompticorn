"""Every builder's monorepo output names every configured folder (PRO-194).

PRO-180 made the core conventions list each configured monorepo folder with its
language, but the continue, aider, bedrock, windsurf, amazonq and copilot-chat
builders kept passing only the primary spec, so their core conventions named
just the first folder. This builds the golden ``monorepo`` config for every
tool and checks the folder list end to end.
"""

from pathlib import Path

import pytest

from prompticorn.prompt_builder import get_prompt_builder
from prompticorn.tools import supported_tool_ids
from tests.golden_corpus import CONFIGS

_CONFIG = CONFIGS["monorepo"]
_FOLDERS = [spec["folder"] for spec in _CONFIG["spec"]]


def _build(tool: str, root: Path) -> dict[str, str]:
    """Build the monorepo config for ``tool`` and return ``{relative_path: text}``."""
    get_prompt_builder(tool).build(root, {**_CONFIG, "variant": "minimal"}, dry_run=False)
    return {
        path.relative_to(root).as_posix(): path.read_text(encoding="utf-8", errors="ignore")
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


@pytest.mark.parametrize("tool", sorted(supported_tool_ids()))
def test_monorepo_output_names_every_configured_folder(tool: str, tmp_path: Path) -> None:
    # Arrange
    assert len(_FOLDERS) > 1, "the monorepo config must configure several folders"

    # Act
    files = _build(tool, tmp_path)

    # Assert: every folder appears somewhere in the output ...
    for folder in _FOLDERS:
        assert any(f"`{folder}`" in text for text in files.values()), (
            f"{tool}: no output file names configured folder {folder!r}"
        )

    # ... and no file lists only some of them, which is how dropping every spec
    # but the primary shows up when another file (e.g. AGENTS.md) lists them all.
    for relative, text in files.items():
        named = [folder for folder in _FOLDERS if f"`{folder}`" in text]
        assert not named or named == _FOLDERS, (
            f"{tool}: {relative} names {named} but not every configured folder {_FOLDERS}"
        )
