"""Shipped content must not name a contributor's machine.

Five maintenance workflows opened with ``cd /home/<contributor>/...`` — a path
that exists on one laptop and ships into every user's generated config, where
the agent following the workflow either fails or wanders into the wrong tree.
(PRO-184)

This lint covers every authored content tree that is emitted into user
projects, so the next pasted shell session is caught in CI rather than by a
user.
"""

import re

import pytest

#: Authored content that ships into generated configs.
CONTENT_TREES = ("agents", "workflows", "skills", "prompts")

#: Home-directory prefixes on Linux, macOS and Windows. ``C:\Users`` is matched
#: with either slash and any drive letter.
_HOME_PATH = re.compile(r"/home/|/Users/|[A-Za-z]:[\\/]+Users[\\/]")


def _content_files(project_root):
    for tree in CONTENT_TREES:
        for path in sorted((project_root / "prompticorn" / tree).rglob("*")):
            if path.is_file() and path.suffix in {".md", ".j2", ".yaml", ".yml", ".txt"}:
                yield path


@pytest.mark.unit
def test_shipped_content_has_no_absolute_home_paths(project_root):
    offenders = []
    for path in _content_files(project_root):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if _HOME_PATH.search(line):
                offenders.append(f"{path.relative_to(project_root)}:{number}: {line.strip()}")
    assert not offenders, (
        "Shipped content names a machine-specific home directory; use a "
        'repo-relative path such as `cd "$(git rev-parse --show-toplevel)"`:\n'
        + "\n".join(offenders)
    )


@pytest.mark.unit
def test_the_lint_scans_every_content_tree(project_root):
    """A renamed tree would otherwise make the lint above pass vacuously."""
    scanned = {
        path.relative_to(project_root / "prompticorn").parts[0]
        for path in _content_files(project_root)
    }
    assert scanned == set(CONTENT_TREES)


@pytest.mark.unit
@pytest.mark.parametrize(
    "line",
    [
        "cd /home/someone/Documents/software/project",
        "cd /Users/someone/src/project",
        r"cd C:\Users\someone\src\project",
        "cd c:/Users/someone/src/project",
    ],
)
def test_the_pattern_catches_each_platform_home(line):
    assert _HOME_PATH.search(line)


@pytest.mark.unit
@pytest.mark.parametrize(
    "line",
    ['cd "$(git rev-parse --show-toplevel)"', "/homepage/index.html", "src/users/model.py"],
)
def test_the_pattern_leaves_ordinary_paths_alone(line):
    assert not _HOME_PATH.search(line)


# --- Maintenance workflows fit any language (PRO-185, PRO-195) ---------------
#
# Workflows are emitted verbatim into every project, whatever its language. The
# maintenance workflows were written against prompticorn's own stack and told a
# Go or TypeScript user's assistant to run ``pytest --cov=prompticorn`` or
# ``radon cc prompticorn/``. They now phrase each step in terms of the project's
# own tooling and give the concrete commands in a per-ecosystem table.

#: A path into prompticorn's own package, or a coverage target naming it. The
#: lookbehind leaves ``.prompticorn/`` (the generated project-local directory)
#: alone.
_OWN_PACKAGE = re.compile(r"(?<![.\w-])prompticorn/|--cov=prompticorn\b")

#: The header row of a per-ecosystem command table.
_ECOSYSTEM_TABLE = re.compile(r"^\|\s*Ecosystem\s*\|", re.MULTILINE)


def _workflow_files(project_root):
    return sorted((project_root / "prompticorn" / "workflows").rglob("workflow.md"))


def _maintenance_workflow_files(project_root):
    return [
        p for p in _workflow_files(project_root) if p.parent.parent.name.endswith("-maintenance")
    ]


@pytest.mark.unit
def test_shipped_workflows_do_not_target_prompticorns_own_package(project_root):
    offenders = []
    for path in _workflow_files(project_root):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if _OWN_PACKAGE.search(line):
                offenders.append(f"{path.relative_to(project_root)}:{number}: {line.strip()}")
    assert not offenders, (
        "Shipped workflows point at prompticorn's own source tree; use a "
        "placeholder such as `<src>` or `<package>`:\n" + "\n".join(offenders)
    )


@pytest.mark.unit
def test_every_maintenance_workflow_gives_commands_per_ecosystem(project_root):
    files = _maintenance_workflow_files(project_root)
    # Eight workflows, minimal + verbose; guards against a rename emptying the scan.
    assert len(files) >= 16
    missing = [
        str(path.relative_to(project_root))
        for path in files
        if not _ECOSYSTEM_TABLE.search(path.read_text(encoding="utf-8"))
    ]
    assert not missing, (
        "Maintenance workflows ship to every language; give concrete commands in "
        "a table whose first column is `Ecosystem`:\n" + "\n".join(missing)
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    "line",
    [
        "radon cc prompticorn/ -a",
        "pytest --cov=prompticorn --cov-report=json -q",
        "# File: prompticorn/__init__.py",
    ],
)
def test_the_own_package_pattern_catches_prompticorn_paths(line):
    assert _OWN_PACKAGE.search(line)


@pytest.mark.unit
@pytest.mark.parametrize(
    "line",
    [
        "**Session file location:** `.prompticorn/sessions/session.md`",
        "pytest --cov=<package> --cov-report=html",
        "radon cc <src> -a",
    ],
)
def test_the_own_package_pattern_leaves_placeholders_alone(line):
    assert not _OWN_PACKAGE.search(line)
