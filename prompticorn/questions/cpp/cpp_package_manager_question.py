"""C++ package manager question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class CppPackageManagerQuestion(ToolChoiceQuestion):
    """C++ package manager - core, single-select (PRO-176).

    Backs the ``Package Manager`` row of the C++ conventions, which used to show a
    value init never asked for.
    """

    question_key = "cpp_package_manager"
    prompt_text = "Which package manager provides the C++ dependencies?"
    prompt_explanation = "The package manager installs and locks the project's dependencies."
    choices = {
        "vcpkg": "Microsoft's cross-platform C/C++ library manager, integrates with CMake",
        "Conan": "Decentralised C/C++ package manager with binary caching",
        "CPM.cmake": "CMake script that fetches dependencies from source",
        "System packages": "Dependencies come from the OS package manager (apt, brew, ...)",
    }
