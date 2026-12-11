"""Upgrading one repository from the install index (PRO-129).

Each repository is planned and applied on its own, and *every* failure is turned
into a :class:`RepoOutcome` rather than raised: one repository that cannot be
read, resolved or built must not stop the others. Atomicity is inherited from
:class:`~prompticorn.lockfile.upgrade_service.UpgradeService`, so a repository
that fails part way is restored before the next one starts.

Builders and the manifest loader read the working directory, so each repository
is processed from inside it. Repositories are handled one at a time, which is
what makes changing directory safe.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from prompticorn.commands.project_context import ProjectContext
from prompticorn.commands.project_unavailable import ProjectUnavailable
from prompticorn.lockfile.lock_service import LockService
from prompticorn.lockfile.repo_outcome import RepoOutcome
from prompticorn.lockfile.repo_status import RepoStatus
from prompticorn.lockfile.upgrade_service import UpgradeService
from prompticorn.store.install_index import InstallIndex
from prompticorn.store.install_recorder import InstallRecorder


def record_install(index: InstallIndex, root: Path, seen_at: str) -> None:
    """Note a repository in the index under its absolute path. Best effort.

    The index is a convenience and the upgrade has already landed, so a failure
    here is swallowed.
    """
    try:
        InstallRecorder(index=index).record(root.resolve(), seen_at)
    except Exception:  # noqa: BLE001
        pass


@contextmanager
def _inside(directory: Path) -> Iterator[None]:
    previous = Path.cwd()
    os.chdir(directory)
    try:
        yield
    finally:
        os.chdir(previous)


@dataclass(frozen=True)
class RepoUpgrader:
    """Plans and applies an upgrade for repositories one at a time.

    Attributes:
        index: Refreshed from each repository's lock after a successful upgrade.
    """

    index: InstallIndex

    def plan(self, repo_id: str, path: Path, resolved_at: str) -> RepoOutcome:
        """Re-resolve and diff one repository. Writes nothing."""
        if not path.is_absolute():
            return RepoOutcome(
                repo_id,
                path,
                RepoStatus.SKIPPED,
                f"cannot locate it: the index holds only a relative path ({path}), as "
                "recorded by `prompticorn status`",
            )
        if not path.is_dir():
            return RepoOutcome(repo_id, path, RepoStatus.MISSING, "not found on disk")
        try:
            with _inside(path):
                return self._plan_here(repo_id, path, resolved_at)
        except Exception as error:  # noqa: BLE001 - one repository must not stop the rest
            return RepoOutcome(repo_id, path, RepoStatus.FAILED, f"{type(error).__name__}: {error}")

    def apply(self, outcome: RepoOutcome, resolved_at: str) -> RepoOutcome:
        """Apply a planned upgrade atomically. The repository is unchanged on failure."""
        if outcome.status is not RepoStatus.WOULD_UPGRADE or outcome.planned is None:
            return outcome
        try:
            with _inside(outcome.path):
                project = ProjectContext.load_quietly(Path("."))
                service = self._service(project)
                service.apply(outcome.planned, project.builder, resolved_at)
                record_install(self.index, project.root, resolved_at)
        except Exception as error:  # noqa: BLE001 - state was restored by the atomic block
            return RepoOutcome(
                outcome.repo_id,
                outcome.path,
                RepoStatus.FAILED,
                f"rolled back, nothing changed: {type(error).__name__}: {error}",
                diff=outcome.diff,
            )
        return RepoOutcome(outcome.repo_id, outcome.path, RepoStatus.UPGRADED, diff=outcome.diff)

    def _plan_here(self, repo_id: str, path: Path, resolved_at: str) -> RepoOutcome:
        try:
            project = ProjectContext.load_quietly(Path("."))
        except ProjectUnavailable as error:
            return RepoOutcome(repo_id, path, RepoStatus.SKIPPED, str(error))
        if not LockService.lock_path(project.root).is_file():
            return RepoOutcome(repo_id, path, RepoStatus.SKIPPED, "no lock to upgrade from")

        planned = self._service(project).plan(resolved_at)
        if planned.is_unusable:
            return RepoOutcome(
                repo_id, path, RepoStatus.FAILED, f"unusable lock: {planned.unusable_reason}"
            )
        if planned.is_unavailable:
            return RepoOutcome(
                repo_id,
                path,
                RepoStatus.FAILED,
                f"source unavailable: {planned.unavailable_reason}",
            )
        if planned.report.is_clean:
            return RepoOutcome(repo_id, path, RepoStatus.UP_TO_DATE)

        diff = planned.report.render()
        if planned.report.has_suspicious_drift:
            return RepoOutcome(
                repo_id,
                path,
                RepoStatus.FAILED,
                "refused: content changed under an unchanged version; investigate, "
                "then run `prompticorn lock` there",
                diff=diff,
            )
        return RepoOutcome(
            repo_id, path, RepoStatus.WOULD_UPGRADE, diff=diff, planned=planned.resolved
        )

    @staticmethod
    def _service(project: ProjectContext) -> UpgradeService:
        return UpgradeService(project.root, project.tool, project.config, project.output_paths)
