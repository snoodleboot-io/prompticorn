"""Workflows must carry topic-specific guidance, not shared boilerplate (PRO-199).

Twenty workflows once shipped the same Process / Success / Pitfalls text word
for word, so an agent running the API-design workflow got the same advice as
one running disaster recovery. Long paragraphs are where that boilerplate hid,
so any paragraph long enough to be substantive must belong to one workflow.
"""

from collections import defaultdict
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[2] / "prompticorn" / "workflows"

# Shorter paragraphs are headings, one-line rules and list stubs that may
# legitimately recur; anything longer is real guidance.
SUBSTANTIVE = 200


def _shared_paragraphs() -> dict[str, list[str]]:
    """Map each substantive paragraph to the workflows it appears in, when
    more than one workflow carries it. Variants of one workflow (minimal and
    verbose) may share text with each other."""
    owners: dict[str, set[str]] = defaultdict(set)
    for source in sorted(WORKFLOWS.rglob("workflow.md")):
        workflow = source.relative_to(WORKFLOWS).parts[0]
        for paragraph in source.read_text(encoding="utf-8").split("\n\n"):
            text = paragraph.strip()
            if len(text) > SUBSTANTIVE:
                owners[text].add(workflow)
    return {text: sorted(names) for text, names in owners.items() if len(names) > 1}


def test_the_workflow_sources_exist_where_the_test_looks():
    assert any(WORKFLOWS.rglob("workflow.md"))


def test_no_substantive_paragraph_is_shared_between_workflows():
    shared = _shared_paragraphs()

    assert not shared, "paragraphs shared between workflows:\n" + "\n".join(
        f"  {names}: {text[:80]!r}…" for text, names in shared.items()
    )
