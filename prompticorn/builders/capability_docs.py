"""Generate or check ``docs/reference/CAPABILITY_MATRIX.reference.md`` (PRO-114).

Usage:
    uv run python -m prompticorn.builders.capability_docs          # rewrite
    uv run python -m prompticorn.builders.capability_docs --check  # exit 1 if stale
"""

import argparse
import sys
from pathlib import Path

from prompticorn.builders.capability_renderer import render_markdown
from prompticorn.text_writer import write_text

DOC_PATH = (
    Path(__file__).resolve().parents[2] / "docs" / "reference" / "CAPABILITY_MATRIX.reference.md"
)


def is_current(path: Path = DOC_PATH) -> bool:
    """Whether the doc at ``path`` matches the rendered matrix exactly."""
    return path.is_file() and path.read_text(encoding="utf-8") == render_markdown()


def main(argv: list[str] | None = None) -> int:
    """Rewrite the doc, or with ``--check`` report whether it is stale."""
    parser = argparse.ArgumentParser(description="Generate the capability matrix doc.")
    parser.add_argument("--check", action="store_true", help="fail if the doc is stale")
    args = parser.parse_args(argv)
    if args.check:
        if is_current():
            return 0
        print(f"{DOC_PATH} is stale; run: uv run python -m prompticorn.builders.capability_docs")
        return 1
    write_text(DOC_PATH, render_markdown())
    print(f"wrote {DOC_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
