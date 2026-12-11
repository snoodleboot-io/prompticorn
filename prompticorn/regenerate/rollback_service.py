"""One-step rollback to the previous lock (PRO-123).

There is no second build here. Rolling back is `regenerate` run from the
previous generation of the lock, so it inherits that command's refusal: if the
sources no longer match the previous lock it fails with the drift explanation
rather than producing a tree no lock describes.

The regeneration and the swap of the lock files happen inside one
:class:`~prompticorn.lockfile.atomic_apply.AtomicApply`, so a rollback is itself
all-or-nothing. The previous lock is *consumed*: after a successful rollback
there is nothing further to roll back to, which is what stops a second
`rollback` silently undoing the first.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from prompticorn.config_handler import ConfigHandler
from prompticorn.lockfile.atomic_apply import AtomicApply
from prompticorn.lockfile.lock_file import LockFile
from prompticorn.lockfile.lock_reader import LockReader
from prompticorn.lockfile.lock_service import LockService
from prompticorn.regenerate.regeneration_service import RegenerationService
from prompticorn.regenerate.rollback_refused import RollbackRefused
from prompticorn.regenerate.rollback_result import RollbackResult

if TYPE_CHECKING:  # pragma: no cover
    from prompticorn.prompt_builder import PromptBuilder


@dataclass(frozen=True)
class RollbackService:
    """Restores the previous lock and the tree it describes.

    Attributes:
        root: Project root.
        tool: The selected tool.
        config: The loaded manifest.
        output_paths: The roots the tool emits.
    """

    root: Path
    tool: str
    config: dict
    output_paths: tuple[str, ...]

    def has_previous(self) -> bool:
        """Whether there is a previous lock to roll back to."""
        return LockService.previous_path(self.root).is_file()

    def previous_lock(self) -> LockFile:
        """The previous lock.

        Raises:
            LockError: If it cannot be read.
        """
        return LockReader.read(LockService.previous_path(self.root))

    def roll_back(self, builder: PromptBuilder, resolved_at: str) -> RollbackResult:
        """Regenerate from the previous lock, then make it current. Or change nothing."""
        previous = self.previous_lock()
        previous_path = LockService.previous_path(self.root)
        previous_bytes = previous_path.read_bytes()
        tracked = (*self.output_paths, ConfigHandler.DEFAULT_CONFIG_DIR.name)
        service = RegenerationService(root=self.root, tool=self.tool, config=self.config)

        try:
            with AtomicApply(self.root, tracked) as transaction:
                report = service.regenerate(previous, builder, resolved_at)
                if not report.is_clean:
                    raise RollbackRefused(report)
                transaction.stage(
                    LockService.lock_path(self.root).relative_to(self.root).as_posix(),
                    previous_bytes,
                )
                transaction.stage_delete(previous_path.relative_to(self.root).as_posix())
                transaction.commit()
        except RollbackRefused as refused:
            return RollbackResult(report=refused.report, rolled_back=False)
        return RollbackResult(report=report, rolled_back=True)
