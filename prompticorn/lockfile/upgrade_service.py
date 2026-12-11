"""Re-resolve, diff, then apply as one atomic step (PRO-122).

A thin shell around machinery that already exists: re-resolution and the diff are
:meth:`LockService.inspect` and :class:`DriftReport`; the rebuild is the builder
`build` uses. What this adds is the guarantee `build` never had: the generated
tree and the lock land together or not at all (:class:`AtomicApply`).

Planning writes nothing, which is what `--dry-run` rests on. Applying resolves
once more *pinned to the plan*, so what is written is what was shown, even if a
remote moved while the user was reading the diff.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from prompticorn.config_handler import ConfigHandler
from prompticorn.lockfile.atomic_apply import AtomicApply
from prompticorn.lockfile.errors import UpgradeError
from prompticorn.lockfile.lock_file import LockFile
from prompticorn.lockfile.lock_service import LockOutcome, LockService
from prompticorn.lockfile.upgrade_result import UpgradeResult
from prompticorn.lockfile.version_override import VersionOverride
from prompticorn.verify.output_verifier import OutputVerifier

if TYPE_CHECKING:  # pragma: no cover
    from prompticorn.prompt_builder import PromptBuilder


@dataclass(frozen=True)
class UpgradeService:
    """Plans and applies an upgrade of one project.

    Attributes:
        root: Project root.
        tool: The selected tool.
        config: The loaded manifest.
        output_paths: The roots the tool emits, digested into the lock.
    """

    root: Path
    tool: str
    config: dict
    output_paths: tuple[str, ...]

    def plan(self, resolved_at: str, to: str | None = None) -> LockOutcome:
        """Re-resolve and compare. Writes nothing.

        Raises:
            UpgradeError: If ``to`` cannot be honoured.
        """
        config = self._config_for(to)
        return LockService.inspect(self.root, config, resolved_at)

    def apply(
        self,
        planned: LockFile,
        builder: PromptBuilder,
        resolved_at: str,
        to: str | None = None,
    ) -> UpgradeResult:
        """Rebuild the tree and write the lock, or change nothing.

        Raises:
            UpgradeError: If the rebuilt tree does not match the lock it would
                be committed with. Nothing has been changed when this is raised.
            Exception: Anything the builder or the resolver raises. The tracked
                paths are restored before it propagates.
        """
        config = self._config_for(to)
        tracked = (*self.output_paths, ConfigHandler.DEFAULT_CONFIG_DIR.name)
        with AtomicApply(self.root, tracked) as transaction:
            actions = tuple(builder.build(self.root, config=self.config, dry_run=False))
            lock = LockService.resolve_current(
                self.root, config, resolved_at, self.output_paths, pinned_to=planned
            )
            findings = OutputVerifier(root=self.root, tool=self.tool).verify(lock)
            if not findings.is_clean:
                raise UpgradeError(
                    "the rebuilt tree does not match the lock it would be committed "
                    f"with, so nothing was changed: {findings.render()}"
                )
            staged = LockService.prepare(self.root, lock)
            transaction.stage_all(staged)
            transaction.commit()
        return UpgradeResult(actions=actions, lock_changed=bool(staged))

    def _config_for(self, to: str | None) -> dict:
        return VersionOverride.apply(self.config, to) if to else self.config
