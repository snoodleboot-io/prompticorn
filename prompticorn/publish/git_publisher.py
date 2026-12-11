"""Publish into a git source: a commit carrying the tree, and a tag naming it.

The layout is the one :class:`GitSource` reads: the tag ``ns/name@1.2.3`` points
at a commit whose tree holds ``ns/name/1.2.3/``.

Security (PRO-163 lessons applied from the start):

* the remote, the tag and the branch are validated by
  :class:`PublishInputGuard` before use;
* every positional argument follows ``--``;
* the remote is given to git exactly once (``clone``); later commands use the
  clone's own ``origin``, so no author-controlled string reaches ``push``;
* dangerous transports are blocked through ``GIT_ALLOW_PROTOCOL``;
* no credentials are handled here and prompts are disabled: auth is git's.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from prompticorn.publish.errors import GitPublishError, VersionExistsError
from prompticorn.publish.publish_input_guard import PublishInputGuard
from prompticorn.publish.source_publisher import SourcePublisher
from prompticorn.publish.staged_artifact import StagedArtifact


class GitPublisher(SourcePublisher):
    """Writes and tags an artifact in a git repository, then pushes both."""

    timeout_seconds = 120

    def __init__(self, url: str) -> None:
        self._url = PublishInputGuard.remote_url(url)

    @property
    def url(self) -> str:
        return self._url

    def describe(self) -> str:
        return f"git remote {self._url}"

    def publish(self, staged: StagedArtifact, force: bool = False) -> str:
        artifact = staged.artifact_id
        tag = PublishInputGuard.ref_name(artifact.render(), "tag")
        relative = Path(artifact.namespace) / artifact.name / artifact.version.render()

        work = Path(tempfile.mkdtemp(prefix="prompticorn-publish-"))
        try:
            clone = work / "clone"
            self._git("clone", "--quiet", "--", self._url, str(clone), cwd=work)
            self._identity(clone)

            tag_exists = bool(self._git("tag", "--list", "--", tag, cwd=clone).strip())
            destination = PublishInputGuard.contained(clone, clone / relative)
            if (tag_exists or (destination / "artifact.yaml").exists()) and not force:
                raise VersionExistsError(artifact.render(), self.describe())

            if destination.exists():
                shutil.rmtree(destination)
            destination.mkdir(parents=True)
            self.write_files(destination, staged)

            branch = PublishInputGuard.ref_name(
                self._git("symbolic-ref", "--short", "HEAD", cwd=clone).strip(),
                "branch",
                allow_uppercase=True,
            )
            self._git("add", "--all", "--", relative.as_posix(), cwd=clone)
            self._git(
                "commit",
                "--quiet",
                "--allow-empty",
                "-m",
                f"publish {artifact.render()}",
                cwd=clone,
            )
            tag_args = ["tag", "--force"] if tag_exists else ["tag"]
            self._git(*tag_args, "--", tag, cwd=clone)

            plus = "+" if force else ""
            self._git(
                "push",
                "--quiet",
                "--atomic",
                "--",
                "origin",
                f"HEAD:refs/heads/{branch}",
                f"{plus}refs/tags/{tag}:refs/tags/{tag}",
                cwd=clone,
            )
        finally:
            shutil.rmtree(work, ignore_errors=True)
        return f"{self._url} (tag {tag})"

    # -- git ---------------------------------------------------------------

    def _identity(self, clone: Path) -> None:
        """Use the user's git identity; fall back only when there is none."""
        for key in ("user.name", "user.email"):
            if not self._git("config", "--get", key, cwd=clone, check=False).strip():
                self._git("config", key, "prompticorn", cwd=clone)

    def _git(self, *args: str, cwd: Path, check: bool = True) -> str:
        env = dict(os.environ)
        env["GIT_TERMINAL_PROMPT"] = "0"
        # Defence in depth beside the URL check: even a value that slipped past
        # it cannot select a command-executing transport.
        env["GIT_ALLOW_PROTOCOL"] = "file:git:http:https:ssh"
        try:
            completed = subprocess.run(
                ["git", *args],
                cwd=cwd,
                env=env,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.timeout_seconds,
                check=False,
            )
        except FileNotFoundError as error:
            raise GitPublishError("git is not installed or not on PATH") from error
        except subprocess.TimeoutExpired as error:
            raise GitPublishError(
                f"git {args[0]} timed out after {self.timeout_seconds}s"
            ) from error
        if completed.returncode != 0 and check:
            detail = (completed.stderr or completed.stdout).strip().splitlines()
            reason = detail[-1] if detail else f"exit {completed.returncode}"
            raise GitPublishError(f"git {args[0]} failed against {self._url}: {reason}")
        return completed.stdout
