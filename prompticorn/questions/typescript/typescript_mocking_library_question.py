"""TypeScript/JavaScript mocking library question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class TypeScriptMockingLibraryQuestion(ToolChoiceQuestion):
    """TypeScript/JavaScript mocking library - core, multi-select (PRO-176).

    Backs the ``Mocking library`` row of the TypeScript/JavaScript conventions, which used to show a
    value init never asked for.
    """

    question_key = "typescript_mocking_library"
    # Explicit: the JavaScript pipeline reuses this question, and the
    # ``typescript_`` prefix would not be stripped for it (see spec_key_for).
    config_key = "mocking_library"
    prompt_text = "Which mocking library(ies) do the tests use?"
    prompt_explanation = (
        "Mocking libraries replace collaborators in unit tests. You can select several."
    )
    choices = {
        "vi.fn": "Vitest's built-in mocks and spies",
        "jest.fn": "Jest's built-in mocks and spies",
        "Sinon": "Standalone spies, stubs and fakes for any test runner",
        "msw": "Mock Service Worker - intercepts HTTP at the network level",
    }
    default_choices = ("vi.fn",)
    multiple = True
