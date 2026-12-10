"""Rendering regressions for the language convention templates (PRO-170 et al.).

Each convention renders on two paths: ``convention_generator`` (Claude/AGENTS.md)
and ``CoreFilesLoader`` (kilo/cline/cursor/copilot, StrictUndefined). Both are
exercised so a fix on one path cannot silently miss the other.
"""

import pytest

from prompticorn.builders.convention_generator import generate_language_convention
from prompticorn.ir.loaders import CoreFilesLoader
from prompticorn.questions.language import LanguageRegistry

_LANGUAGES = sorted(LanguageRegistry.get_supported_languages())


def _render_both(language: str, spec: dict) -> list[str]:
    claude = generate_language_convention(language, spec)
    loader = CoreFilesLoader().get_language_conventions(language, {"spec": spec})
    assert claude is not None and loader is not None
    return [claude, loader]


def _line(output: str, prefix: str) -> str:
    return next(line for line in output.splitlines() if line.startswith(prefix))


@pytest.mark.unit
class TestMultiSelectRendering:
    """PRO-170: a multi-select answer never renders as a Python list repr."""

    @pytest.mark.parametrize("language", _LANGUAGES)
    def test_no_list_repr_in_any_convention(self, language):
        spec = {
            "language": language,
            "linter": ["lint-a", "lint-b"],
            "formatter": ["fmt-a", "fmt-b"],
            "test_framework": ["tf-a", "tf-b"],
            "mocking_library": ["mock-a", "mock-b"],
            "coverage_tool": ["cov-a", "cov-b"],
            "package_manager": ["pm-a", "pm-b"],
        }
        for output in _render_both(language, spec):
            assert "['" not in output, f"{language}: list repr rendered"

    def test_python_linter_and_formatter_are_comma_joined(self):
        spec = {"language": "python", "linter": ["ruff", "pyright"], "formatter": ["ruff"]}
        for output in _render_both("python", spec):
            assert _line(output, "Linter:").endswith("ruff, pyright")
            assert _line(output, "Formatter:").endswith("ruff")

    def test_python_additional_linters_follow_the_linter_answer(self):
        # The init seed (linters=[ruff]) must not render as an "additional" linter
        # that merely repeats -- or contradicts -- the user's linter answer.
        spec = {"language": "python", "linter": ["pyright"], "linters": ["ruff"]}
        for output in _render_both("python", spec):
            assert "Additional linters" not in output

    def test_python_explicit_additional_linters_render(self):
        spec = {"language": "python", "linter": ["ruff"], "linters": ["ruff", "mypy"]}
        for output in _render_both("python", spec):
            assert "- Additional linters: mypy" in output
