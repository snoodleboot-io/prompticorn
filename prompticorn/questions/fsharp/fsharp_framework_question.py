# F# framework question

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class FSharpFrameworkQuestion(ToolChoiceQuestion):
    """Application framework the F# code is built on (PRO-177).

    Rendered on the ``Framework`` row of conventions-fsharp.md. The question
    used to ask for a .NET *version* and was wired into no pipeline, so the row
    could never render. It now asks for the application framework the row
    names, in the single-language flow and for backend/frontend monorepo
    folders.
    """

    question_key = "fsharp_framework"
    config_key = "framework"
    prompt_text = "Which application framework does the F# code use?"
    prompt_explanation = (
        "The framework shapes how handlers, views and hosting are written. "
        "Documented in the F# conventions."
    )
    choices = {
        "Giraffe": "Functional ASP.NET Core web framework",
        "Saturn": "MVC-style framework built on Giraffe",
        "Falco": "Lightweight functional web toolkit on ASP.NET Core",
        "Fable": "F# compiled to JavaScript for web front ends",
        "ASP.NET Core": "Plain ASP.NET Core (minimal APIs or controllers)",
        "None": "Console app or library without an application framework",
    }
