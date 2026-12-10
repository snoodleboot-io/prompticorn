"""Project-setting rows show their e.g. hint only when unset (PRO-188).

Each row used to append its example regardless, so a configured value rendered
as ``Target: kubernetes  e.g., AWS Lambda, Vercel, GKE``.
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
    "Database:            _(not specified)_  e.g., PostgreSQL, DynamoDB\n",
    "Data access:         _(not specified)_  e.g., Prisma, SQLAlchemy, GORM, raw SQL\n",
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
