"""Every reference page must be linked from the reference README."""

from pathlib import Path

REFERENCE_DIR = Path(__file__).resolve().parents[2] / "docs" / "reference"


def test_every_reference_page_is_linked_from_readme() -> None:
    readme = (REFERENCE_DIR / "README.md").read_text(encoding="utf-8")
    pages = sorted(p.name for p in REFERENCE_DIR.glob("*.reference.md"))
    assert pages, "no reference pages found"
    unlinked = [name for name in pages if f"]({'./' + name})" not in readme]
    assert not unlinked, f"Not linked from docs/reference/README.md: {unlinked}"
