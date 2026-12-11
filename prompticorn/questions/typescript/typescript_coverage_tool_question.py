"""TypeScript/JavaScript coverage tool question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class TypeScriptCoverageToolQuestion(ToolChoiceQuestion):
    """TypeScript/JavaScript coverage tool - core, single-select (PRO-176).

    Backs the ``Coverage tool`` row of the TypeScript/JavaScript conventions, which used to show a
    value init never asked for.
    """

    question_key = "typescript_coverage_tool"
    # Explicit: the JavaScript pipeline reuses this question, and the
    # ``typescript_`` prefix would not be stripped for it (see spec_key_for).
    config_key = "coverage_tool"
    prompt_text = "Which coverage tool measures the tests?"
    prompt_explanation = "The coverage tool measures which code the tests exercise."
    choices = {
        "@vitest/coverage-v8": "Vitest coverage using V8's native instrumentation",
        "@vitest/coverage-istanbul": "Vitest coverage using Istanbul instrumentation",
        "Jest coverage": "Jest's built-in coverage (--coverage)",
        "c8": "V8 coverage for any Node.js test runner",
        "nyc": "Istanbul's command-line coverage tool",
    }
