# TypeScript package manager question

from prompticorn.questions.base.question import Question


class TypeScriptPackageManagerQuestion(Question):
    """Question for TypeScript package manager."""

    @property
    def key(self) -> str:
        return "typescript_package_manager"

    @property
    def question_text(self) -> str:
        return "What package manager do you want to use for JavaScript/TypeScript?"

    @property
    def explanation(self) -> str:
        return """Package manager affects:
- Installation speed
- Lock file handling
- Workspace support
- Node version management"""

    @property
    def options(self) -> list[str]:
        return ["pnpm", "npm", "yarn"]

    @property
    def default(self) -> str:
        return "pnpm"

    @property
    def option_explanations(self) -> dict[str, str]:
        return {
            "pnpm": "Fast, disk-efficient, strict (recommended)",
            "npm": "Standard Node.js package manager",
            "yarn": "Fast, deterministic, workspace support",
        }

    # Explicit so the JavaScript pipeline, which reuses this question, stores
    # the answer under ``package_manager`` too: prefix-stripping only removes
    # the asking language's prefix, leaving ``typescript_package_manager``
    # (read by no template) for JavaScript (PRO-173).
    config_key = "package_manager"
