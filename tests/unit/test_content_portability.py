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
