"""Convention-coverage invariants (PRO-93).

Language conventions resolve by filename: ``conventions-{language}.md``
(``convention_generator.generate_language_convention``). A supported language
whose convention file is misnamed silently ships with **no** language
conventions — exactly the go/golang mismatch that left every Go project
convention-less, with nothing guarding it (same species as PRO-89's SKILL.md
casing bug). These tests pin both directions so it can't recur.
"""

from pathlib import Path

import pytest

from prompticorn.questions.language import LanguageRegistry

_CORE = Path(__file__).parent.parent.parent / "prompticorn" / "agents" / "core"

# Convention files that match no supported language. This set may only SHRINK:
# wire the language into languages.yaml, or delete the file — never add entries.
# (c/cpp/objc have conventions authored but are not offered by the picker.)
KNOWN_UNSELECTABLE = frozenset()  # PRO-136: c/cpp/objc are now selectable


def _convention_languages() -> set[str]:
    return {p.stem.replace("conventions-", "") for p in _CORE.glob("conventions-*.md")}


@pytest.mark.unit
class TestConventionCoverage:
    """Every supported language resolves a convention; no silent orphans."""

    def test_every_supported_language_has_a_convention(self):
        """The go/golang guard: each supported language must resolve its file."""
        supported = set(LanguageRegistry.get_supported_languages())
        missing = sorted(
            lang for lang in supported if not (_CORE / f"conventions-{lang}.md").is_file()
        )
        assert not missing, (
            "These supported languages have no conventions-<lang>.md and would ship "
            f"with zero language conventions (the PRO-93 go/golang class): {missing}"
        )

    def test_no_orphan_conventions_outside_the_allowlist(self):
        """Every convention file is selectable, or explicitly allow-listed."""
        supported = set(LanguageRegistry.get_supported_languages())
        orphans = sorted(_convention_languages() - supported - KNOWN_UNSELECTABLE)
        assert not orphans, (
            "These convention files match no supported language and aren't allow-listed. "
            f"Add the language to languages.yaml or delete the file: {orphans}"
        )

    def test_allowlist_entries_are_still_unselectable(self):
        """If an allow-listed language becomes supported, drop it from the set."""
        supported = set(LanguageRegistry.get_supported_languages())
        stale = sorted(KNOWN_UNSELECTABLE & supported)
        assert not stale, (
            f"These are now supported languages — remove from KNOWN_UNSELECTABLE: {stale}"
        )

    def test_allowlist_names_real_files(self):
        """KNOWN_UNSELECTABLE must not accumulate names of deleted conventions."""
        missing = sorted(
            name for name in KNOWN_UNSELECTABLE if not (_CORE / f"conventions-{name}.md").is_file()
        )
        assert not missing, f"KNOWN_UNSELECTABLE names a nonexistent convention: {missing}"


@pytest.mark.unit
class TestLanguageDefaultRuntimes:
    """Guard the runtime pins in language_defaults.yaml (PRO-94)."""

    def _defaults(self):
        import yaml

        path = (
            Path(__file__).parent.parent.parent
            / "prompticorn"
            / "configurations"
            / "language_defaults.yaml"
        )
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        return {k: v for k, v in data.items() if isinstance(v, dict) and "runtime" in v}

    def test_every_pinned_language_has_a_nonempty_runtime(self):
        blank = sorted(k for k, v in self._defaults().items() if not str(v["runtime"]).strip())
        assert not blank, f"languages with a blank runtime pin: {blank}"

    def test_default_runtime_agrees_with_the_version_picker(self):
        """The two sources of the `runtime` field must agree (PRO-94).

        Every version question stores its answer into config_key="runtime", so a
        language's language_defaults `runtime` pin and its version-question
        `default` are the same field populated two ways (non-interactive vs
        interactive). They must match, or a project's runtime differs by mode.
        Java is compared with its " (LTS)" suffix stripped (a display-only
        difference in the picker).
        """
        from prompticorn.questions.language import get_core_questions

        defaults = self._defaults()
        mismatches = {}
        for lang, cfg in defaults.items():
            pinned = str(cfg["runtime"])
            runtime_qs = [
                q for q in get_core_questions(lang) if getattr(q, "config_key", None) == "runtime"
            ]
            if not runtime_qs:
                continue
            picker_default = runtime_qs[0].default.replace(" (LTS)", "")
            if pinned.replace(" (LTS)", "") != picker_default:
                mismatches[lang] = (pinned, runtime_qs[0].default)
        assert not mismatches, (
            "language_defaults runtime pin disagrees with the version picker's "
            f"default (same field, two sources): {mismatches}"
        )


@pytest.mark.unit
class TestEngineVsVersion:
    """language version and execution engine render as distinct fields (PRO-134)."""

    def test_js_ts_csharp_separate_version_from_engine(self):
        from prompticorn.builders.convention_generator import generate_language_convention

        cases = {
            "typescript": ("v7.0", "Node.js 24"),
            "javascript": ("ES2026", "Node.js 24"),
            "csharp": ("14.0", ".NET 10"),
        }
        for lang, (version, engine) in cases.items():
            out = generate_language_convention(
                lang, {"language": lang, "runtime": version, "engine": engine}
            )
            lines = out.splitlines()
            lang_line = next(ln for ln in lines if ln.startswith("Language:"))
            rt_line = next(ln for ln in lines if ln.startswith("Runtime:"))
            assert version in lang_line, f"{lang}: version {version} not on Language line"
            assert engine in rt_line, f"{lang}: engine {engine} not on Runtime line"
            # The engine must NOT be the version, and the Runtime line must not show the version.
            assert version not in rt_line, (
                f"{lang}: version leaked onto Runtime line (the overload)"
            )

    def test_folderspec_fills_engine_from_defaults(self):
        from prompticorn.questions.base.folder_spec import FolderSpec

        spec = FolderSpec(folder=".", type="backend", subtype="api", language="typescript")
        assert spec.engine, "FolderSpec should populate engine from language_defaults"
        assert "engine" in spec.to_dict()


def _convention(lang: str, spec: dict) -> str:
    from prompticorn.builders.convention_generator import generate_language_convention

    return generate_language_convention(lang, {"language": lang, **spec})


@pytest.mark.unit
class TestGoElmVersionOnLanguageRow:
    """The chosen Go/Elm version renders on the Language row, not Runtime (PRO-197)."""

    @pytest.mark.parametrize(
        ("lang", "version", "expected"),
        [("go", "1.23", "Go 1.23"), ("elm", "0.19.1", "Elm 0.19.1")],
    )
    def test_version_on_language_row_without_placeholder(self, lang, version, expected):
        out = _convention(lang, {"runtime": version})
        lang_line = next(ln for ln in out.splitlines() if ln.startswith("Language:"))
        assert lang_line.split(":", 1)[1].strip() == expected
        assert "e.g.," not in lang_line

    @pytest.mark.parametrize("lang", ["go", "elm"])
    def test_runtime_row_removed(self, lang):
        out = _convention(lang, {"runtime": "1.23", "engine": "Go 1.26 toolchain"})
        assert not any(ln.startswith("Runtime:") for ln in out.splitlines())

    @pytest.mark.parametrize("lang", ["go", "elm"])
    def test_no_version_renders_bare_language_name(self, lang):
        out = _convention(lang, {})
        lang_line = next(ln for ln in out.splitlines() if ln.startswith("Language:"))
        assert lang_line.split(":", 1)[1].strip() == lang.capitalize()

    def test_saved_config_holding_runtime_still_renders(self):
        # Saved configs keep the version under `runtime`; the key is unchanged.
        out = _convention("go", {"runtime": "1.21", "linter": "golangci-lint"})
        assert "Language:             Go 1.21" in out


@pytest.mark.unit
class TestVersionOnLanguageRowEverywhere:
    """Every language whose version question stores into `runtime` shows the
    chosen version on the Language row and has no Runtime row that would
    mislabel it (PRO-197, widened from Go/Elm to all such languages)."""

    CASES = [
        ("clojure", "1.12", "Clojure 1.12"),
        ("dart", "3.9", "Dart 3.9"),
        ("elixir", "1.18", "Elixir 1.18"),
        ("fsharp", "9.0", "F# 9.0"),
        ("groovy", "4.0", "Groovy 4.0"),
        ("java", "21 (LTS)", "Java 21 (LTS)"),
        ("kotlin", "2.1", "Kotlin 2.1"),
        ("lua", "5.4", "Lua 5.4"),
        ("lua", "LuaJIT 2.1", "LuaJIT 2.1"),
        ("objc", "2.0", "Objective-C 2.0"),
        ("php", "8.3", "PHP 8.3"),
        ("python", "3.12", "Python 3.12"),
        ("python", "pypy", "Python (PyPy)"),
        ("ruby", "3.3", "Ruby 3.3"),
        ("rust", "1.85", "Rust 1.85"),
        ("scala", "3.6", "Scala 3.6"),
        ("swift", "6.1", "Swift 6.1"),
    ]

    @staticmethod
    def _rows(out: str) -> tuple[str, list[str]]:
        lines = out.splitlines()
        language = next(ln for ln in lines if ln.startswith("Language:"))
        return language.split(":", 1)[1].strip(), [ln for ln in lines if ln.startswith("Runtime:")]

    @pytest.mark.parametrize(("lang", "version", "expected"), CASES)
    def test_chosen_version_is_on_the_language_row(self, lang, version, expected):
        language, runtime_rows = self._rows(_convention(lang, {"runtime": version}))

        assert language == expected
        assert runtime_rows == []

    @pytest.mark.parametrize("lang", sorted({lang for lang, _, _ in CASES}))
    def test_no_version_renders_no_placeholder(self, lang):
        language, runtime_rows = self._rows(_convention(lang, {}))

        assert "e.g." not in language
        assert runtime_rows == []


@pytest.mark.unit
class TestSwiftToolCommands:
    """SwiftLint/SwiftFormat commands follow the chosen tools (PRO-198)."""

    def test_default_tools_show_commands(self):
        out = _convention("swift", {"linter": "SwiftLint", "formatter": "SwiftFormat"})
        assert "swiftlint --config .swiftlint.yml" in out
        assert "swiftformat ." in out

    def test_list_values_show_commands(self):
        out = _convention("swift", {"linter": ["SwiftLint"], "formatter": ["SwiftFormat"]})
        assert "swiftlint --config" in out
        assert "swiftformat ." in out

    def test_other_tools_show_no_swift_commands(self):
        out = _convention("swift", {"linter": "Other", "formatter": "Other"})
        assert "swiftlint" not in out.lower().replace("e.g., swiftlint", "")
        assert "swiftformat ." not in out
        assert "# SwiftLint" not in out
        assert "# SwiftFormat" not in out

    def test_nothing_chosen_omits_command_block_entries(self):
        out = _convention("swift", {})
        assert "swiftlint --config" not in out
        assert "swiftformat ." not in out
        assert "# SwiftLint" not in out
        assert "# SwiftFormat" not in out
