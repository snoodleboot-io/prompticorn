"""Repeat-group question: select 0..N items, then ask follow-ups per item (PRO-76, D4)."""

from collections.abc import Mapping
from typing import Any

from prompticorn.questions.base.item_question import ItemQuestion
from prompticorn.questions.base.question import Question


class RepeatGroupQuestion(Question):
    """A multi-select whose selections each get their own follow-up questions.

    The runner (``run_group``) asks ``selector``, then for every selected option
    builds an item with ``new_item`` and asks each of ``item_questions`` about it.
    The stored answer is a list of item dicts: ``[]`` when nothing was selected,
    absent from the spec when the group itself was skipped.

    Attributes:
        config_key: Spec key the list of items is stored under.
        selector: Multi-select question whose chosen options become the items.
        item_key: Item field the selected option is stored in.
        item_questions: Follow-up question classes, asked in order per item.
        derived_fields: Item fields ``new_item`` seeds besides ``item_key``.
    """

    config_key: str = ""
    selector: Question
    item_key: str = ""
    item_questions: tuple[type[ItemQuestion], ...] = ()
    derived_fields: tuple[str, ...] = ()

    @property
    def key(self) -> str:
        """Unique identifier; a group is identified by the spec key it fills."""
        return self.config_key

    def new_item(self, selected: str, answers: Mapping[str, Any]) -> dict[str, Any]:
        """Create the item for one selected option.

        Override to seed derived fields (list them in ``derived_fields``).

        Args:
            selected: The option the user selected.
            answers: The spec collected so far.

        Returns:
            A new item dict with ``item_key`` set.
        """
        return {self.item_key: selected}
