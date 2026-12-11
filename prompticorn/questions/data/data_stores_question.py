"""Data stores a project uses, each with its own access layers (PRO-78, design D5)."""

from collections.abc import Mapping
from typing import Any

from prompticorn.questions.base.repeat_group_question import RepeatGroupQuestion
from prompticorn.questions.data.data_store_access_layer_question import (
    DataStoreAccessLayerQuestion,
)
from prompticorn.questions.data.data_stores import category_of
from prompticorn.questions.data.database_question import DatabasesQuestion


class DataStoresQuestion(RepeatGroupQuestion):
    """Which datastores the project uses, then how each one is accessed.

    Replaces the flat ``databases`` + ``<Lang>DataAccessQuestion`` pair. The
    selector is the store list; every selected store becomes
    ``{store, category, access_layers}`` and is asked its own access layers.
    Stored under ``data_stores``; absent when never asked (e.g. frontend).
    """

    config_key = "data_stores"
    selector = DatabasesQuestion()
    item_key = "store"
    item_questions = (DataStoreAccessLayerQuestion,)
    derived_fields = ("category",)

    @property
    def question_text(self) -> str:
        """The selector's question."""
        return self.selector.question_text

    @property
    def explanation(self) -> str:
        """The selector's explanation."""
        return self.selector.explanation

    @property
    def options(self) -> list[str]:
        """The selector's options (the stores plus the exclusive ``None``)."""
        return self.selector.options

    @property
    def option_explanations(self) -> dict[str, str]:
        """The selector's option explanations."""
        return self.selector.option_explanations

    @property
    def allow_multiple(self) -> bool:
        """A project may use several stores."""
        return True

    def new_item(self, selected: str, answers: Mapping[str, Any]) -> dict[str, Any]:
        """Create the item for one store, seeding its category.

        Args:
            selected: The store the user selected.
            answers: The spec collected so far.

        Returns:
            ``{store, category}``; the access layers are asked next.
        """
        return {self.item_key: selected, "category": category_of(selected)}
