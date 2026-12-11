"""Question asked once per selected item of a repeat group (PRO-76, design D4)."""

from prompticorn.questions.base.question import Question


class ItemQuestion(Question):
    """A follow-up question asked for each item a repeat group selected.

    It behaves like any ``Question`` and may use ``depends_on``, ``applies`` and
    ``present``. The ``answers`` mapping it sees is ``ChainMap(item_so_far,
    spec_so_far)``, so it can read both the item being asked about and the spec.

    Attributes:
        item_field: Key inside the item dict where the answer is stored.
    """

    item_field: str = ""
