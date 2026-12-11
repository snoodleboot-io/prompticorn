"""How one question is shown to the user (PRO-75, design D3)."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Presentation:
    """Everything the selector needs to show one question.

    Built by ``Question.present`` from the answers collected so far. Options,
    default and ``none_index`` are produced together so a default can never
    point outside the options it was computed against.

    Attributes:
        question_text: What to ask the user.
        explanation: Why the question is asked.
        options: The options to choose from. Empty means the question is skipped.
        option_explanations: Option to explanation text.
        default_index: Preselected index for single-select questions.
        default_indices: Preselected indices for multi-select questions.
        allow_multiple: Whether several options may be selected.
        none_index: Index of the option exclusive with all others, if any.
    """

    question_text: str
    explanation: str
    options: list[str]
    option_explanations: dict[str, str]
    default_index: int
    default_indices: set[int]
    allow_multiple: bool
    none_index: int | None

    def normalized(self) -> "Presentation":
        """Return a copy whose indices are guaranteed to point into ``options``.

        Option providers compute options at run time, so a hand-built
        presentation can carry a stale index. Out-of-range indices fall back
        deterministically: ``default_index`` to 0, ``default_indices`` to the
        in-range subset (or ``{0}`` if none remain), and ``none_index`` to
        ``None``. Empty options yield index 0, no defaults and no none index.

        Returns:
            A presentation safe to hand to the selector.
        """
        size = len(self.options)
        if size == 0:
            return replace(self, default_index=0, default_indices=set(), none_index=None)
        default_index = self.default_index if 0 <= self.default_index < size else 0
        indices = {i for i in self.default_indices if 0 <= i < size} or {0}
        none_index = (
            self.none_index if self.none_index is not None and 0 <= self.none_index < size else None
        )
        return replace(
            self, default_index=default_index, default_indices=indices, none_index=none_index
        )
