"""Base question class for prompt init CLI.

This module defines the Question interface class that all question
implementations must inherit from. Each question represents a single
configuration choice in the prompt init flow.

Classes:
    Question: Interface class for all questions.
"""

from collections.abc import Collection, Mapping, Sequence
from typing import Any

from prompticorn.questions.base.presentation import Presentation


class Question:
    """Base interface class for all questions in the prompt init flow.

    This interface class defines the interface that all question
    implementations must follow. Each question represents a single
    configuration choice that the user needs to make.

    Each question explains what it's solving and why, providing context
    to help users make informed decisions.

    Attributes:
        key: Unique identifier for this question.
        question_text: What to ask the user.
        explanation: Why we're asking - what problem it solves.
        options: Available options.
        option_explanations: Why each option exists (optional override).
        default: Sensible default choice.
        default_indices: Default selected indices for multi-select.
        allow_multiple: Whether multiple selections are allowed.
        none_index: Index of mutually exclusive option (optional).
        depends_on: Spec keys that must all be truthy for the question to be
            asked. Empty means the question is always asked.
    """

    depends_on: tuple[str, ...] = ()

    @property
    def key(self) -> str:
        """Unique identifier for this question.

        Returns:
            A unique string key that identifies this question.
        """
        raise NotImplementedError(f"{self.__class__.__name__} must implement key property")

    @property
    def question_text(self) -> str:
        """What to ask the user.

        Returns:
            The question text to display to the user.
        """
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement question_text property"
        )

    @property
    def explanation(self) -> str:
        """Why we're asking this - what problem it solves.

        Returns:
            Explanation of why this question matters and what
            configuration problem it solves.
        """
        raise NotImplementedError(f"{self.__class__.__name__} must implement explanation property")

    @property
    def options(self) -> list[str]:
        """Available options.

        Returns:
            List of option strings that the user can choose from.
        """
        raise NotImplementedError(f"{self.__class__.__name__} must implement options property")

    @property
    def option_explanations(self) -> dict[str, str]:
        """Why each option exists. Override in subclasses.

        Returns:
            Dictionary mapping option strings to their explanations.
            Empty by default.
        """
        return {}

    @property
    def default(self) -> str:
        """Sensible default.

        Returns:
            The default option to use if user doesn't specify.
            Defaults to first option.
        """
        return self.options[0] if self.options else ""

    @property
    def default_indices(self) -> set[int]:
        """Default selected indices for multi-select questions. Override in subclasses.

        Returns:
            Set of default indices to select. Defaults to first option.
        """
        # Default to first option if no specific defaults set
        return {0} if self.options else set()

    @property
    def allow_multiple(self) -> bool:
        """Whether multiple selections are allowed. Default is False.

        Returns:
            True if multiple options can be selected, False otherwise.
        """
        return False

    def explain_option(self, option: str) -> str:
        """Get explanation for a specific option.

        Args:
            option: The option string to get explanation for.

        Returns:
            The explanation for the option, or empty string if not found.
        """
        return self.option_explanations.get(option, "")

    @property
    def none_index(self) -> int | None:
        """Index of option that is mutually exclusive with all others (e.g., 'none').

        If set, selecting this option deselects all others, and selecting any other
        option deselects this one. This is useful for questions like "Which
        frameworks do you use?" where "None" is an option.

        Returns:
            The index of the mutually exclusive option, or None if not applicable.
        """
        return None

    def applies(self, answers: Mapping[str, Any]) -> bool:
        """Whether this question should be asked given the answers so far.

        Pure and deterministic. ``answers`` is the spec accumulated so far,
        keyed by spec key. Only keys produced by earlier questions in the same
        run (or seeded keys) may be read; a test enforces this.

        Args:
            answers: The spec collected so far.

        Returns:
            True when every ``depends_on`` key is truthy in ``answers``.
        """
        return all(answers.get(key) for key in self.depends_on)

    def present(self, answers: Mapping[str, Any]) -> Presentation:
        """Build how this question is shown, given the answers so far.

        The default is built from the static properties: the default index is
        the position of ``default`` in ``options`` (0 when absent). Questions
        whose options depend on earlier answers override this.

        Args:
            answers: The spec collected so far.

        Returns:
            The presentation for the selector.
        """
        options = self.options
        default_index = options.index(self.default) if self.default in options else 0
        return Presentation(
            question_text=self.question_text,
            explanation=self.explanation,
            options=options,
            option_explanations=self.option_explanations,
            default_index=default_index,
            default_indices=self.default_indices,
            allow_multiple=self.allow_multiple,
            none_index=self.none_index,
        )

    def build_presentation(
        self,
        options: Sequence[str],
        *,
        default: str | None = None,
        default_values: Collection[str] | None = None,
        none_option: str | None = None,
        option_explanations: Mapping[str, str] | None = None,
        question_text: str | None = None,
        explanation: str | None = None,
    ) -> Presentation:
        """Build a presentation from options computed at run time.

        The helper for ``present`` overrides (design D3, option providers).
        Defaults and the exclusive option are given by value, never by index,
        and resolved against ``options`` here, so they can never point outside
        the computed options. A missing default falls back to index 0.

        Args:
            options: The computed options. Empty means the question is skipped.
            default: Preselected option for single-select; falls back to the first.
            default_values: Preselected options for multi-select; absent values
                are dropped, and the first option is used if none remain.
            none_option: The option exclusive with all others, if present.
            option_explanations: Computed explanations (static ones when omitted).
            question_text: Computed question text (static when omitted).
            explanation: Computed explanation (static when omitted).

        Returns:
            A presentation whose indices are valid for ``options``.
        """
        computed = list(options)
        wanted = set(default_values) if default_values is not None else set()
        return Presentation(
            question_text=self.question_text if question_text is None else question_text,
            explanation=self.explanation if explanation is None else explanation,
            options=computed,
            option_explanations=dict(
                self.option_explanations if option_explanations is None else option_explanations
            ),
            default_index=computed.index(default) if default in computed else 0,
            default_indices={i for i, o in enumerate(computed) if o in wanted},
            allow_multiple=self.allow_multiple,
            none_index=computed.index(none_option) if none_option in computed else None,
        ).normalized()
