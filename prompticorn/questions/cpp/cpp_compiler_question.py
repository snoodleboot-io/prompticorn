"""C++ compiler question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class CppCompilerQuestion(ToolChoiceQuestion):
    """C++ compiler - core, single-select (PRO-176).

    Backs the ``Compiler`` row of the C++ conventions, which used to show a
    value init never asked for.
    """

    question_key = "cpp_compiler"
    prompt_text = "Which compiler builds the C++ code?"
    prompt_explanation = (
        "The compiler decides which standard features, warnings and sanitizers are available."
    )
    choices = {
        "GCC": "GNU Compiler Collection (g++) - the default on most Linux systems",
        "Clang": "LLVM-based compiler (clang++) with strong diagnostics and sanitizers",
        "MSVC": "Microsoft Visual C++ compiler for Windows targets",
    }
