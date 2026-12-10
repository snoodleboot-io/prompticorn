"""A coverage preset name in ``spec.coverage`` renders its targets (PRO-181).

``init`` stores the resolved targets dict, but a hand-written config keeps the
preset name (``coverage: standard`` — this repo's own config does). The render
contexts used to accept only the dict form, so a preset name silently dropped
the Coverage Targets section.
"""

import warnings

import pytest

from prompticorn.builders.convention_generator import (
    _build_template_context,
    generate_language_convention,
)
from prompticorn.coverage_presets import (
    COVERAGE_PRESETS,
    UnknownCoveragePresetWarning,
    coverage_preset,
    resolve_coverage_targets,
)
from prompticorn.ir.loaders import CoreFilesLoader
from prompticorn.questions.python.python_coverage_targets_question import (
    PythonCoverageTargetsQuestion,
)


class TestResolveCoverageTargets:
    @pytest.mark.parametrize("name", sorted(COVERAGE_PRESETS))
    def test_preset_name_resolves_to_its_targets(self, name):
        assert resolve_coverage_targets(name) == COVERAGE_PRESETS[name]

    def test_lookup_ignores_case_and_whitespace(self):
        assert resolve_coverage_targets("  Strict ") == COVERAGE_PRESETS["strict"]

    def test_dict_passes_through(self):
        targets = {"line": 99}
        assert resolve_coverage_targets(targets) is targets

    @pytest.mark.parametrize("unset", [None, ""])
    def test_unset_is_empty_without_warning(self, unset):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            assert resolve_coverage_targets(unset) == {}

    def test_unknown_preset_warns_and_renders_no_targets(self):
        with pytest.warns(UnknownCoveragePresetWarning, match="'bogus'"):
            assert resolve_coverage_targets("bogus") == {}

    def test_unusable_shape_warns(self):
        with pytest.warns(UnknownCoveragePresetWarning, match="list"):
            assert resolve_coverage_targets([80, 70]) == {}

    def test_resolved_targets_are_a_copy(self):
        coverage_preset("standard")["line"] = 1  # type: ignore[index]
        assert COVERAGE_PRESETS["standard"]["line"] == 80


class TestQuestionSharesThePresetTable:
    def test_question_options_are_the_shared_presets(self):
        assert PythonCoverageTargetsQuestion().options == list(COVERAGE_PRESETS)

    def test_question_get_value_matches_render_resolution(self):
        question = PythonCoverageTargetsQuestion()
        for name in COVERAGE_PRESETS:
            assert question.get_value(name) == resolve_coverage_targets(name)
        assert question.get_value("nonexistent") is None


class TestPresetNameRenders:
    def test_language_context_resolves_preset_name(self):
        ctx = _build_template_context({"language": "python", "coverage": "standard"})
        assert ctx["coverage_targets"] == COVERAGE_PRESETS["standard"]

    @pytest.mark.parametrize("language", ["python", "typescript", "go"])
    def test_generated_convention_has_coverage_targets(self, language):
        out = generate_language_convention(language, {"language": language, "coverage": "strict"})
        assert out is not None
        assert "#### Coverage Targets" in out
        assert "Line:           90" in out

    def test_core_files_loader_resolves_preset_name(self):
        out = CoreFilesLoader().get_language_conventions(
            "python", {"spec": {"language": "python", "coverage": "standard"}}
        )
        assert out is not None
        assert "#### Coverage Targets" in out
        assert "Line:           80" in out
