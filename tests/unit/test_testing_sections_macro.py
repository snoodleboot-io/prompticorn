"""``render_testing_section`` omits rows with no value (PRO-189).

The Framework row rendered unguarded, leaving a bare ``Framework:`` (under a
``#### Framework & Tools`` heading with nothing in it) when no test framework
was configured. Coverage rows had the same shape for an empty target value.
"""

from pathlib import Path

import jinja2
import pytest

_PROMPTS = Path(__file__).resolve().parents[2] / "prompticorn" / "prompts"

_CALL = (
    "{% import 'macros/testing_sections.jinja2' as testing %}"
    "{{ testing.render_testing_section(language, framework, coverage_targets) }}|END"
)


def _environments() -> list[jinja2.Environment]:
    # The two render paths: convention_generator (trim/lstrip blocks) and
    # CoreFilesLoader (StrictUndefined, no trimming).
    loader = jinja2.FileSystemLoader(str(_PROMPTS))
    return [
        jinja2.Environment(loader=loader, trim_blocks=True, lstrip_blocks=True),
        jinja2.Environment(loader=loader, undefined=jinja2.StrictUndefined),
    ]


def _render(env: jinja2.Environment, **context) -> str:
    return env.from_string(_CALL).render(**context)


@pytest.mark.parametrize("env", _environments(), ids=["trimmed", "strict"])
@pytest.mark.parametrize("language", ["python", "typescript", "go"])
def test_empty_framework_omits_row_and_heading(env, language):
    out = _render(env, language=language, framework="", coverage_targets={})
    assert "Framework:" not in out
    assert "Framework & Tools" not in out
    # No trailing run of blank lines where the row used to be.
    body = out.removesuffix("|END")
    assert body == body.rstrip()


@pytest.mark.parametrize("env", _environments(), ids=["trimmed", "strict"])
def test_set_framework_renders_row(env):
    out = _render(env, language="python", framework="pytest", coverage_targets={})
    assert "#### Framework & Tools\nFramework:         pytest|END" in out


@pytest.mark.parametrize("env", _environments(), ids=["trimmed", "strict"])
def test_empty_coverage_values_are_omitted(env):
    out = _render(
        env,
        language="python",
        framework="pytest",
        coverage_targets={"line": 80, "branch": "", "path": None},
    )
    assert "Line:           80" in out
    assert "Branch:" not in out
    assert "Path:" not in out
