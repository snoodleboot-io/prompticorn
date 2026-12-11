"""Validation of every value that reaches git or the filesystem when publishing.

PRO-163 found option injection and path traversal in ``GitSource``: a value that
git parses as an option (``--upload-pack=...``) runs a command, and a value
joined to a path escapes the directory. Publish takes the same kinds of input
(a ``--to`` URL, a tag, a branch, names from ``artifact.yaml``), so each one is
checked *here*, once, before use, and positional arguments are additionally
passed after ``--``. Neither defence is relied on alone.
"""

from __future__ import annotations

import re
from pathlib import Path

from prompticorn.publish.errors import UnsafePublishInputError


class PublishInputGuard:
    """Refuses inputs that git or the filesystem would misinterpret."""

    # Characters that never belong in a remote URL or path and are used to smuggle
    # arguments or terminate strings.
    _forbidden = re.compile(r"[\x00-\x20\x7f]")
    # A git ref component. Stricter than git itself (no '@{', no '..', no control
    # characters), because the values come from authors and locks, not from git.
    _ref = re.compile(r"[a-z0-9][a-z0-9._/@-]*")
    # Transports that execute programs or reach arbitrary schemes.
    _dangerous_schemes = ("ext::", "fd::")

    @classmethod
    def remote_url(cls, url: str) -> str:
        """``url`` if it is safe to hand to ``git clone``, else a refusal."""
        if not isinstance(url, str) or not url:
            raise UnsafePublishInputError("a git remote must be a non-empty string")
        if url.startswith("-"):
            raise UnsafePublishInputError(
                f"{url!r} starts with '-', so git would read it as an option"
            )
        if cls._forbidden.search(url):
            raise UnsafePublishInputError(
                "a git remote may not contain whitespace or control characters"
            )
        lowered = url.lower()
        if any(lowered.startswith(scheme) for scheme in cls._dangerous_schemes):
            raise UnsafePublishInputError(
                f"{url!r} uses a transport that executes commands, which is not allowed"
            )
        return url

    @classmethod
    def ref_name(cls, name: str, what: str = "ref", allow_uppercase: bool = False) -> str:
        """``name`` if it is a plain, safe git ref name.

        Branch names come from the remote and may legitimately be mixed case, so
        they may opt in; tags derive from lowercase artifact ids and may not.
        """
        if not isinstance(name, str) or not name:
            raise UnsafePublishInputError(f"{what} must be a non-empty string")
        if (
            cls._ref.fullmatch(name.lower() if allow_uppercase else name) is None
            or ".." in name
            or "@{" in name
            or "//" in name
            or name.endswith((".", ".lock", "/"))
            or "/." in name
        ):
            raise UnsafePublishInputError(
                f"{what} {name!r} is not a safe git ref name "
                "(lowercase letters, digits, '.', '_', '-', '/', '@'; no '..')"
            )
        return name

    @staticmethod
    def contained(base: Path, candidate: Path) -> Path:
        """``candidate`` resolved, if it still sits inside ``base``.

        Checked on the resolved path, which is what actually gets opened, so a
        symlink on the way cannot lead out.
        """
        resolved_base = base.resolve()
        resolved = candidate.resolve()
        if resolved != resolved_base and resolved_base not in resolved.parents:
            raise UnsafePublishInputError(f"{candidate} escapes {base}")
        return resolved
