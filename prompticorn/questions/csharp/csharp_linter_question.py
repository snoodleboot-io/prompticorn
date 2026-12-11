"""C# linter question (PRO-176)."""

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class CSharpLinterQuestion(ToolChoiceQuestion):
    """C# linter - core, multi-select (PRO-176).

    Backs the ``Linter`` row of the C# conventions, which used to show a
    value init never asked for.
    """

    question_key = "csharp_linter"
    prompt_text = "Which analyzer(s) lint the C# code?"
    prompt_explanation = (
        "Linters catch bugs and style problems before review. You can select several."
    )
    choices = {
        "Roslyn analyzers": "The .NET SDK's built-in code-quality and style analyzers",
        "StyleCop.Analyzers": "Style and consistency rules as Roslyn analyzers",
        "SonarAnalyzer": "SonarSource bug and code-smell rules",
        "Roslynator": "Large collection of analyzers and refactorings",
    }
    default_choices = ("Roslyn analyzers",)
    multiple = True
