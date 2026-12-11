"""How one question is shown to the user (PRO-75, design D3)."""

from dataclasses import dataclass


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
