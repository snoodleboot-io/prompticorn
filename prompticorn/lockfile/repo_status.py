"""How one repository fared in `upgrade --all` (PRO-129)."""

from __future__ import annotations

from enum import Enum


class RepoStatus(str, Enum):
    """The outcome for one repository.

    ``FAILED`` is the only status that makes the run exit non-zero. A repository
    missing from disk is *reported* and, on confirmation, pruned from the index;
    it is not a failure, because a deleted checkout is not something an upgrade
    could have done anything about.
    """

    UPGRADED = "upgraded"
    WOULD_UPGRADE = "would_upgrade"
    UP_TO_DATE = "up_to_date"
    SKIPPED = "skipped"
    MISSING = "missing"
    FAILED = "failed"
