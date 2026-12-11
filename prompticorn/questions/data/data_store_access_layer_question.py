"""Per-store access-layer question for the data-stores group (PRO-78)."""

from collections.abc import Mapping
from typing import Any

from prompticorn.questions.base.item_question import ItemQuestion
from prompticorn.questions.base.presentation import Presentation
from prompticorn.questions.data.data_stores import (
    NO_ACCESS_LAYER,
    access_options,
    default_access_layer,
)


class DataStoreAccessLayerQuestion(ItemQuestion):
    """Which access layer(s) one selected store is used through - multi-select.

    Asked once per store. The options depend on the store's category and the
    project language (a relational store offers the language's ORMs, a document
    store its ODMs and drivers, and so on), so the question reads the item being
    asked about (``store``, ``category``) and the spec's ``language``. A store
    with nothing to offer is not asked and keeps no ``access_layers`` field.
    """

    item_field = "access_layers"

    @property
    def key(self) -> str:
        return "access_layers"

    @property
    def question_text(self) -> str:
        return "Which access layer(s) does this store use?"

    @property
    def explanation(self) -> str:
        return (
            "The layer agents use to read and write this store - ORMs, ODMs, drivers or "
            "raw queries. Documented in the core conventions. Select all that apply."
        )

    @property
    def options(self) -> list[str]:
        return []

    @property
    def allow_multiple(self) -> bool:
        """A store may be reached through several layers."""
        return True

    def present(self, answers: Mapping[str, Any]) -> Presentation:
        """Build the options for the store in ``answers``.

        Args:
            answers: The item so far chained over the spec (``store``,
                ``category`` and ``language`` are read).

        Returns:
            The presentation; empty options when the store has no access layers.
        """
        store = str(answers.get("store", ""))
        category = answers.get("category")
        options = access_options(
            str(answers.get("language", "")), store, str(category) if category else None
        )
        default = default_access_layer(
            str(answers.get("language", "")), options, str(category or "")
        )
        return self.build_presentation(
            list(options),
            default=default,
            default_values=[default] if default else None,
            none_option=NO_ACCESS_LAYER,
            option_explanations=options,
            question_text=f"Which access layer(s) does {store} use?",
        )

    def get_value(self, answer: object) -> list[str]:
        """Store the selection without the ``None`` marker.

        Args:
            answer: The selected option(s).

        Returns:
            The selected layers; empty when ``None`` was chosen.
        """
        selected = answer if isinstance(answer, list) else [answer]
        return [str(item) for item in selected if item and item != NO_ACCESS_LAYER]
