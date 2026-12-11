"""One repository's result in `upgrade --all` (PRO-129)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from prompticorn.lockfile.lock_file import LockFile
from prompticorn.lockfile.repo_status import RepoStatus


@dataclass(frozen=True)
class RepoOutcome:
    """What planning or applying an upgrade did to one repository.

    Attributes:
        repo_id: The install index's identity for the repository.
        path: Where the index last saw it.
        status: The outcome.
        detail: Why, in one line, for anything but a clean success.
        diff: The rendered drift report, when there was drift.
        planned: The resolved lock to apply. Carried between the plan and apply
            phases; never serialised.
    """

    repo_id: str
    path: Path
    status: RepoStatus
    detail: str = ""
    diff: str = ""
    planned: LockFile | None = field(default=None, compare=False, repr=False)

    def to_mapping(self) -> dict[str, Any]:
        """The machine-readable form used by ``--format json``."""
        return {
            "repo_id": self.repo_id,
            "path": str(self.path),
            "status": self.status.value,
            "detail": self.detail,
            "diff": self.diff,
        }
