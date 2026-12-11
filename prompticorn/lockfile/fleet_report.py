"""The summary of an `upgrade --all` run (PRO-129)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from prompticorn.lockfile.repo_outcome import RepoOutcome
from prompticorn.lockfile.repo_status import RepoStatus


@dataclass(frozen=True)
class FleetReport:
    """Per-repository outcomes, with counts and the exit code they imply.

    Attributes:
        outcomes: One per repository considered, in index order.
        dry_run: Whether nothing was allowed to be written.
        filtered_out: Repositories the ``--filter`` excluded.
        pruned: Repository ids removed from the install index.
    """

    outcomes: tuple[RepoOutcome, ...]
    dry_run: bool = False
    filtered_out: int = 0
    pruned: tuple[str, ...] = ()

    def count(self, status: RepoStatus) -> int:
        return sum(1 for outcome in self.outcomes if outcome.status is status)

    @property
    def failed(self) -> bool:
        return self.count(RepoStatus.FAILED) > 0

    @property
    def exit_code(self) -> int:
        """Non-zero if any repository failed; everything else is reported only."""
        return 1 if self.failed else 0

    def summary(self) -> dict[str, int]:
        counts = {status.value: self.count(status) for status in RepoStatus}
        counts["pruned"] = len(self.pruned)
        return counts

    def to_json(self) -> str:
        payload: dict[str, Any] = {
            "dry_run": self.dry_run,
            "summary": self.summary(),
            "filtered_out": self.filtered_out,
            "pruned": list(self.pruned),
            "repos": [outcome.to_mapping() for outcome in self.outcomes],
        }
        return json.dumps(payload, indent=2, sort_keys=True)

    def render_summary(self) -> str:
        """The closing human-readable tally."""
        lines = ["", "Summary:"]
        for status in RepoStatus:
            if self.count(status):
                lines.append(f"  {status.value.replace('_', ' ')}: {self.count(status)}")
        if self.pruned:
            lines.append(f"  pruned from the index: {len(self.pruned)}")
        if self.filtered_out:
            lines.append(f"  excluded by --filter: {self.filtered_out}")
        return "\n".join(lines)
