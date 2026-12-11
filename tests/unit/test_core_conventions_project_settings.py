"""Project-setting rows show their e.g. hint only when unset (PRO-188).

Each row used to append its example regardless, so a configured value rendered
as ``Target: kubernetes  e.g., AWS Lambda, Vercel, GKE``.

The Database section and the error-handling Pattern line are different: not
every language's init asks for them, so they are omitted when unset rather than
showing a placeholder the user had no way to fill (PRO-176, PRO-177).
"""

import pytest

from prompticorn.builders.convention_generator import generate_core_convention
from prompticorn.ir.loaders import CoreFilesLoader

_PROJECT = {"commit_style": "conventional", "pr_size": "400", "deploy_target": "kubernetes"}
_SPEC = {"language": "python", "databases": ["postgresql"], "data_access": ["sqlalchemy"]}

_SET_ROWS = [
    "Database:            postgresql\n",
    "Data access:         sqlalchemy\n",
    "Commit style:        conventional\n",
    "PR size:             400 lines changed (soft limit)\n",
    "Target:              kubernetes\n",
]

_UNSET_ROWS = [
    "Commit style:        _(not specified)_  e.g., Conventional Commits, free-form\n",
    "PR size:             _(not specified)_  e.g., 400 lines changed (soft limit)\n",
    "Target:              _(not specified)_  e.g., AWS Lambda, Vercel, GKE\n",
]


def _generated(project, spec) -> str:
    return generate_core_convention("single-language", project, "python", spec)


def _loaded(project, spec) -> str:
    loader = CoreFilesLoader()
    raw = loader.read_core("conventions")
    assert raw is not None
    return loader._template_content(raw, {"spec": spec, "project": project})


@pytest.mark.parametrize("render", [_generated, _loaded], ids=["generator", "loader"])
def test_set_values_render_without_example_hint(render):
    out = render(_PROJECT, _SPEC)
    for row in _SET_ROWS:
        assert row in out
    section = out[out.index("## Database") : out.index("## Deployment") + 80]
    assert "e.g.," not in section


@pytest.mark.parametrize("render", [_generated, _loaded], ids=["generator", "loader"])
def test_unset_values_keep_the_example_hint(render):
    out = render({}, {"language": "python"})
    for row in _UNSET_ROWS:
        assert row in out


@pytest.mark.parametrize("render", [_generated, _loaded], ids=["generator", "loader"])
def test_unset_database_section_is_omitted(render):
    out = render({}, {"language": "elm"})
    assert "## Database" not in out
    assert "Data access:" not in out
    # The surrounding sections keep a single blank line between them.
    assert "- Mocking approaches\n\n## Git & PR Conventions" in out


@pytest.mark.parametrize("render", [_generated, _loaded], ids=["generator", "loader"])
def test_database_rows_render_independently(render):
    out = render({}, {"language": "go", "databases": ["PostgreSQL"], "data_access": []})
    assert "Database:            PostgreSQL\n" in out
    assert "Data access:" not in out
    assert "Database:            PostgreSQL\n\n## Git & PR Conventions" in out


@pytest.mark.parametrize("render", [_generated, _loaded], ids=["generator", "loader"])
@pytest.mark.parametrize("value", ["", "Not specified"])
def test_unset_error_handling_omits_the_pattern_line(render, value):
    out = render({}, {"language": "elm", "error_handling": value})
    assert "Pattern:" not in out
    assert "not specified" not in out.split("## Error Handling", 1)[1][:200].lower()
    assert "## Error Handling\n\n- Never swallow errors silently" in out


@pytest.mark.parametrize("render", [_generated, _loaded], ids=["generator", "loader"])
def test_set_error_handling_renders_the_pattern_line(render):
    out = render({}, {"language": "go", "error_handling": "Wrapped errors"})
    assert "Pattern: Wrapped errors\n\n- Never swallow errors silently" in out
