"""Elixir mocking question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class ElixirMockingLibraryQuestion(ToolChoiceQuestion):
    """Elixir mocking - core, multi-select (PRO-176).

    Backs the ``Mocking`` row of the Elixir conventions, which used to show a
    value init never asked for.
    """

    question_key = "elixir_mocking_library"
    prompt_text = "Which mocking library(ies) do the Elixir tests use?"
    prompt_explanation = (
        "Mocking libraries replace collaborators in unit tests. You can select several."
    )
    choices = {
        "Mox": "Behaviour-based mocks that are safe for async tests",
        "Mimic": "Mocks any module without defining a behaviour",
        "Mock": "Meck-based module mocking (not async-safe)",
    }
    default_choices = ("Mox",)
    multiple = True
