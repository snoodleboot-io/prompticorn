"""Rendering regressions for the language convention templates (PRO-170 et al.).

Each convention renders on two paths: ``convention_generator`` (Claude/AGENTS.md)
and ``CoreFilesLoader`` (kilo/cline/cursor/copilot, StrictUndefined). Both are
exercised so a fix on one path cannot silently miss the other.
"""

import re

import pytest

from prompticorn.builders.convention_generator import generate_language_convention
from prompticorn.content.content_resolver import read_core_convention, read_language_convention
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


@pytest.mark.unit
class TestRuntimeRow:
    """PRO-175: the Runtime row shows the configured engine, never a placeholder
    next to a configured version."""

    @pytest.mark.parametrize(
        ("language", "version"),
        [("typescript", "v7.0"), ("javascript", "ES2026"), ("csharp", "14.0")],
    )
    def test_runtime_row_omitted_without_engine(self, language, version):
        for output in _render_both(language, {"language": language, "runtime": version}):
            assert version in _line(output, "Language:")
            assert not any(line.startswith("Runtime:") for line in output.splitlines())

    @pytest.mark.parametrize(
        ("language", "engine"),
        [("typescript", "Bun 1.2"), ("javascript", "Deno 2"), ("csharp", ".NET 10")],
    )
    def test_runtime_row_shows_engine(self, language, engine):
        spec = {"language": language, "runtime": "x", "engine": engine}
        for output in _render_both(language, spec):
            assert _line(output, "Runtime:").split(":", 1)[1].strip() == engine


@pytest.mark.unit
class TestVersionRow:
    """PRO-178: languages whose pipeline asks for a version render it."""

    @pytest.mark.parametrize(
        ("language", "version"),
        [("c", "C11"), ("cpp", "C++17"), ("terraform", "1.9"), ("r", "4.4"), ("julia", "1.11")],
    )
    def test_version_answer_is_rendered(self, language, version):
        for output in _render_both(language, {"language": language, "runtime": version}):
            assert _line(output, "Version:").split(":", 1)[1].strip() == version


@pytest.mark.unit
class TestTypeScriptTestingTools:
    """PRO-179: TypeScript renders mocking library and coverage tool rows."""

    def test_rows_render_selections(self):
        spec = {
            "language": "typescript",
            "test_framework": "vitest",
            "mocking_library": ["vi.fn", "msw"],
            "coverage_tool": "c8",
        }
        for output in _render_both("typescript", spec):
            assert _line(output, "Mocking library:").endswith("vi.fn, msw")
            assert _line(output, "Coverage tool:").endswith("c8")
            # The rows continue the macro's "Framework & Tools" block.
            lines = output.splitlines()
            framework = next(i for i, line in enumerate(lines) if line.startswith("Framework:"))
            assert lines[framework + 1].startswith("Mocking library:")

    def test_rows_fall_back_to_examples(self):
        for output in _render_both("typescript", {"language": "typescript"}):
            assert "e.g." in _line(output, "Mocking library:")
            assert "e.g." in _line(output, "Coverage tool:")


@pytest.mark.unit
class TestNoUnbackedPlaceholderRows:
    """PRO-186: no hardcoded "e.g." row that no spec value can ever fill."""

    @pytest.mark.parametrize(
        ("language", "prefixes"),
        [
            ("c", ("Compiler:",)),
            ("cpp", ("Compiler:",)),
            ("terraform", ("Provider:", "State:", "Validation:", "Policy:")),
            ("sql", ("Factory tool:", "Mocking library:", "Coverage tool:")),
        ],
    )
    def test_unbacked_rows_are_gone(self, language, prefixes):
        for output in _render_both(language, {"language": language}):
            present = [ln for ln in output.splitlines() if ln.startswith(prefixes)]
            assert not present, f"{language}: unbacked placeholder rows {present}"

    def test_compiler_row_renders_a_configured_compiler(self):
        for language in ("c", "cpp"):
            for output in _render_both(language, {"language": language, "compiler": "clang"}):
                assert _line(output, "Compiler:").endswith("clang")

    def test_sql_examples_are_sql_tools(self):
        for output in _render_both("sql", {"language": "sql"}):
            framework = _line(output, "Framework:")
            assert "pgTAP" in framework
            assert not any(tool in framework for tool in ("pytest", "Go test", "Jest"))

    def test_sql_tool_rows_render_configured_values(self):
        spec = {"language": "sql", "test_framework": "pgTAP", "coverage_tool": "piggly"}
        for output in _render_both("sql", spec):
            assert _line(output, "Framework:").endswith("pgTAP")
            assert _line(output, "Coverage tool:").endswith("piggly")


@pytest.mark.unit
class TestShellLinter:
    """PRO-187: the shell linting rule follows the linter answer."""

    def test_prose_rule_uses_configured_linter(self):
        for output in _render_both("shell", {"language": "shell", "linter": "bashate"}):
            assert "- Use bashate for linting" in output
            assert "shellcheck for linting" not in output
            assert _line(output, "Linting:").endswith("bashate")

    def test_prose_rule_defaults_to_shellcheck(self):
        for output in _render_both("shell", {"language": "shell"}):
            assert "- Use shellcheck for linting" in output

    def test_formatter_is_not_offered_as_a_linter(self):
        from prompticorn.questions.shell.shell_linter_question import ShellLinterQuestion

        question = ShellLinterQuestion()
        assert "shfmt" not in question.options
        assert question.default in question.options


# A row whose value is an ``e.g.`` literal in the template source itself, with
# no variable behind it, e.g. ``Property tool:           e.g., test.check``.
_BARE_EXAMPLE_ROW = re.compile(r"^[A-Za-z][\w &/#+().-]*:\s+e\.g\.", re.MULTILINE)


@pytest.mark.unit
class TestNoBareExampleRows:
    """PRO-196: no row is a hardcoded e.g. literal that no spec value can fill."""

    @pytest.mark.parametrize("language", _LANGUAGES)
    def test_language_convention_has_no_bare_example_row(self, language):
        source = read_language_convention(language) or ""
        rows = _BARE_EXAMPLE_ROW.findall(source)
        assert not rows, f"conventions-{language}.md has rows with no variable: {rows}"

    def test_core_convention_has_no_bare_example_row(self):
        assert not _BARE_EXAMPLE_ROW.findall(read_core_convention("conventions") or "")

    def test_pattern_detects_a_bare_row(self):
        assert _BARE_EXAMPLE_ROW.findall("Property tool:           e.g., test.check\n")
        assert not _BARE_EXAMPLE_ROW.findall('Linter:   {{ linter or "e.g., x" }}\n')

    @pytest.mark.parametrize(
        ("language", "prefix"),
        [
            ("clojure", "Property tool:"),
            ("scala", "Property tool:"),
            ("elixir", "Property tool:"),
            ("haskell", "Property tool:"),
            ("elm", "Fuzz tool:"),
            ("javascript", "E2E tool:"),
        ],
    )
    def test_unbacked_rows_are_gone(self, language, prefix):
        for output in _render_both(language, {"language": language}):
            assert not any(line.startswith(prefix) for line in output.splitlines())


@pytest.mark.unit
class TestRowsRenderOnlyWhenSettable:
    """PRO-176: rows with no question behind them render only when set."""

    @pytest.mark.parametrize(
        ("language", "prefixes"),
        [
            ("go", ("Package Manager:",)),
            ("dart", ("Package Manager:", "Formatter:", "Coverage tool:")),
            ("elixir", ("Package Manager:", "Formatter:")),
            ("elm", ("Package Manager:", "Linter:", "Formatter:", "Coverage tool:")),
            ("fsharp", ("Linter:", "Formatter:")),
            ("groovy", ("Linter:", "Formatter:", "Coverage tool:")),
            ("haskell", ("Coverage tool:",)),
            ("julia", ("Linter:", "Formatter:", "Framework:", "Coverage tool:")),
            ("lua", ("Package Manager:", "Coverage tool:")),
            ("r", ("Linter:", "Coverage tool:")),
            ("scala", ("Formatter:", "Coverage tool:")),
            ("shell", ("Package Manager:",)),
            ("clojure", ("Coverage tool:",)),
        ],
    )
    def test_unset_rows_are_omitted_and_set_rows_render(self, language, prefixes):
        for output in _render_both(language, {"language": language}):
            present = [ln for ln in output.splitlines() if ln.startswith(prefixes)]
            assert not present, f"{language}: rows rendered with nothing set: {present}"
        spec = {
            "language": language,
            "package_manager": "pm-x",
            "linter": "lint-x",
            "formatter": "fmt-x",
            "test_framework": "tf-x",
            "coverage_tool": "cov-x",
        }
        for output in _render_both(language, spec):
            for prefix in prefixes:
                assert _line(output, prefix).endswith("-x"), (language, prefix)

    @pytest.mark.parametrize("language", _LANGUAGES)
    @pytest.mark.parametrize("filled", [False, True], ids=["bare", "filled"])
    def test_header_keeps_one_blank_line_before_naming(self, language, filled):
        """Guarded header rows leave the same spacing on both render paths,
        whether they render or not (trim_blocks differs between the paths)."""
        spec = {"language": language}
        if filled:
            spec |= {
                key: f"{key}-x"
                for key in ("package_manager", "linter", "formatter", "framework", "compiler")
            }
        for output in _render_both(language, spec):
            assert "\n\n### Naming Conventions" in output
            assert "\n\n\n### Naming Conventions" not in output

    def test_terraform_renders_no_coverage_targets(self):
        spec = {"language": "terraform", "coverage": "standard"}
        for output in _render_both("terraform", spec):
            assert "Coverage Targets" not in output


@pytest.mark.unit
class TestProseFollowsConfiguredTools:
    """PRO-196: prose names the configured tool, not a hardcoded one."""

    def test_shell_testing_rule_uses_configured_framework(self):
        for output in _render_both("shell", {"language": "shell", "test_framework": "ShellSpec"}):
            assert "- Use ShellSpec for testing" in output
            assert "bats-core for testing" not in output

    def test_swift_rules_use_configured_tools(self):
        spec = {"language": "swift", "linter": ["swift-format"], "formatter": "swift-format"}
        for output in _render_both("swift", spec):
            assert "- Use swift-format for linting" in output
            assert "- Use swift-format for formatting" in output
            assert "Use SwiftLint" not in output

    @pytest.mark.parametrize(
        ("language", "linter", "rule"),
        [
            ("ruby", "Standard", "- Use Standard for linting"),
            ("haskell", "Stan", "- Use Stan for linting"),
            ("python", ["flake8"], "- Follow PEP 8; lint with flake8"),
        ],
    )
    def test_linting_rule_uses_configured_linter(self, language, linter, rule):
        for output in _render_both(language, {"language": language, "linter": linter}):
            assert rule in output


@pytest.mark.unit
class TestSqlScaffolding:
    """PRO-196: SQL's scaffolding is SQL and follows the configured framework."""

    @pytest.mark.parametrize(
        ("framework", "marker"),
        [("pgTAP", "pg_prove"), ("tSQLt", "tSQLt.RunAll"), ("utPLSQL", "ut.expect")],
    )
    def test_example_matches_framework(self, framework, marker):
        spec = {"language": "sql", "test_framework": framework}
        for output in _render_both("sql", spec):
            assert marker in output
            assert "pytest" not in output
            assert "import " not in output

    def test_default_example_is_pgtap(self):
        for output in _render_both("sql", {"language": "sql"}):
            assert "SELECT plan(" in output
            assert "```python" not in output


@pytest.mark.unit
class TestFrameworkRows:
    """PRO-177: framework answers render in the conventions that ask for them."""

    @pytest.mark.parametrize(
        ("language", "framework"),
        [
            ("python", "fastapi"),
            ("javascript", "Express"),
            ("typescript", "NestJS"),
            ("csharp", "ASP.NET Core"),
            ("fsharp", "Giraffe"),
        ],
    )
    def test_framework_row(self, language, framework):
        spec = {"language": language, "framework": framework}
        for output in _render_both(language, spec):
            assert _line(output, "Framework:").split(":", 1)[1].strip() == framework
        for output in _render_both(language, {"language": language}):
            header = output.split("### Naming", 1)[0]
            assert "Framework:" not in header
