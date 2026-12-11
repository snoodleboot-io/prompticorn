# TypeScript framework question

from prompticorn.questions.base.question import Question


class TypeScriptFrameworkQuestion(Question):
    """Question for the TypeScript/JavaScript framework (React, Express, etc).

    Asked for monorepo frontend folders and, since PRO-177, in the
    single-language flow, where a project may be a server as well as a UI, so
    the common server frameworks are offered too.
    """

    @property
    def key(self) -> str:
        return "typescript_framework"

    @property
    def question_text(self) -> str:
        return "What framework does this code use?"

    @property
    def explanation(self) -> str:
        return """The framework affects:
- Component or handler structure
- State management and routing patterns
- Build configuration
- Type definitions needed"""

    @property
    def options(self) -> list[str]:
        """Available options."""
        return ["React", "Next.js", "Vue", "Angular", "Svelte", "Express", "NestJS", "None"]

    @property
    def default(self) -> str:
        """Default selection."""
        return "React"

    config_key = "framework"
