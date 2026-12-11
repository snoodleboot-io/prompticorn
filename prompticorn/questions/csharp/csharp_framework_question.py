# C# framework question

from prompticorn.questions.base.tool_choice_question import ToolChoiceQuestion


class CSharpFrameworkQuestion(ToolChoiceQuestion):
    """Application framework the C# code is built on (PRO-177).

    Rendered on the ``Framework`` row of conventions-csharp.md. The question
    used to ask for a .NET *version* (already covered by the version question
    and the seeded engine) and was wired into no pipeline, so the row could
    never render. It now asks for the application framework the row names, in
    the single-language flow and for backend/frontend monorepo folders.
    """

    question_key = "csharp_framework"
    config_key = "framework"
    prompt_text = "Which application framework does the C# code use?"
    prompt_explanation = (
        "The framework shapes project structure, dependency injection and hosting. "
        "Documented in the C# conventions."
    )
    choices = {
        "ASP.NET Core": "Web APIs and MVC apps on the ASP.NET Core host",
        "Blazor": "Interactive web UI in C# (Server or WebAssembly)",
        ".NET MAUI": "Cross-platform native mobile and desktop apps",
        "WPF": "Windows desktop UI with XAML",
        "Worker Service": "Long-running background services on the generic host",
        "None": "Console app or library without an application framework",
    }
