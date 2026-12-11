"""All-or-nothing changes to the generated tree and the lock (PRO-122).

A build writes many generated files and then the lock. If the second step fails
the tree describes one resolution and the lock another, and neither `verify` nor
`regenerate` can say which is right. This makes the pair move together: either
every change lands, or the tracked paths are put back byte for byte.

Mechanism, in two halves:

- **Snapshot on entry.** Every tracked path is copied aside. Whatever happens
  inside the block - a builder raising half way, a failed write,
  ``KeyboardInterrupt`` - leaving the block by exception restores the snapshot,
  including deleting files the failed attempt created.
- **Staged files, committed together.** Text that must land as a set (the lock,
  and anything written beside it) is handed to :meth:`stage` and written by
  :meth:`commit`. Commit writes every file to a sibling temporary first and only
  then renames them into place, so a failure while writing leaves no real file
  touched, and a failure between renames is rolled back like any other.

Generic on purpose: nothing here knows about locks. A new file that must move
with the lock joins by being staged.

Limit: this protects against failures the process can observe. A SIGKILL or
power loss between renames is not recovered.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from collections.abc import Iterable, Mapping
from pathlib import Path
from types import TracebackType

from prompticorn.lockfile.errors import RollbackFailedError

_STAGING_SUFFIX = ".prompticorn-staging"


class AtomicApply:
    """Context manager that restores tracked paths unless the block succeeds.

    Attributes:
        root: Directory the tracked paths are relative to.
    """

    def __init__(self, root: Path, tracked: Iterable[str]) -> None:
        """
        Args:
            root: Project root.
            tracked: Relative files or directories the block may change. Staged
                files must live under one of them; anything changed outside
                them is not restored.
        """
        self.root = root
        self._tracked = self._minimal(tracked)
        self._staged: dict[str, bytes] = {}
        self._deletions: set[str] = set()
        self._backup: Path | None = None
        self._existed: set[str] = set()
        self._created_dirs: list[Path] = []

    @staticmethod
    def _minimal(tracked: Iterable[str]) -> tuple[str, ...]:
        """Normalised paths with any that sit inside another dropped."""
        cleaned = sorted({Path(item.rstrip("/")).as_posix() for item in tracked})
        kept: list[str] = []
        for item in cleaned:
            if not any(item == base or item.startswith(base + "/") for base in kept):
                kept.append(item)
        return tuple(kept)

    def __enter__(self) -> AtomicApply:
        self._backup = Path(tempfile.mkdtemp(prefix="prompticorn-atomic-"))
        for relative in self._tracked:
            source = self.root / relative
            if source.is_symlink() or source.exists():
                self._copy(source, self._backup / relative)
                self._existed.add(relative)
            self._created_dirs.extend(self._missing_parents(source))
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        try:
            if exc_type is not None:
                self._restore()
        finally:
            # _restore clears the handle when it fails, keeping the copy.
            if self._backup is not None:
                shutil.rmtree(self._backup, ignore_errors=True)

    def stage(self, relative: str, content: str | bytes) -> None:
        """Queue a file to be written by :meth:`commit`.

        Raises:
            ValueError: If the path is outside every tracked path, since a
                failure could not then be undone.
        """
        key = Path(relative).as_posix()
        if not any(key == base or key.startswith(base + "/") for base in self._tracked):
            raise ValueError(f"{relative!r} is not under a tracked path; it could not be restored")
        self._staged[key] = content.encode("utf-8") if isinstance(content, str) else content
        self._deletions.discard(key)

    def stage_all(self, files: Mapping[str, str | bytes]) -> None:
        """Queue several files; see :meth:`stage`."""
        for relative, content in files.items():
            self.stage(relative, content)

    def stage_delete(self, relative: str) -> None:
        """Queue a file for removal by :meth:`commit`, after the writes land.

        Raises:
            ValueError: If the path is outside every tracked path.
        """
        key = Path(relative).as_posix()
        if not any(key == base or key.startswith(base + "/") for base in self._tracked):
            raise ValueError(f"{relative!r} is not under a tracked path; it could not be restored")
        self._staged.pop(key, None)
        self._deletions.add(key)

    def commit(self) -> None:
        """Write every staged file: all temporaries first, then the renames."""
        written: list[tuple[Path, Path]] = []
        try:
            for relative, data in sorted(self._staged.items()):
                destination = self.root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                temporary = destination.with_name(destination.name + _STAGING_SUFFIX)
                temporary.write_bytes(data)
                written.append((temporary, destination))
            for temporary, destination in written:
                os.replace(temporary, destination)
            for relative in sorted(self._deletions):
                (self.root / relative).unlink(missing_ok=True)
        finally:
            for temporary, _ in written:
                temporary.unlink(missing_ok=True)
        self._staged.clear()
        self._deletions.clear()

    def _restore(self) -> None:
        backup = self._backup
        assert backup is not None
        try:
            for relative in self._tracked:
                target = self.root / relative
                self._remove(target)
                if relative in self._existed:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    self._copy(backup / relative, target)
            for directory in sorted(self._created_dirs, key=lambda d: len(d.parts), reverse=True):
                if directory.is_dir() and not any(directory.iterdir()):
                    directory.rmdir()
        except OSError as error:
            self._backup = None  # keep the copy: it is now the only good one
            raise RollbackFailedError(str(backup), str(error)) from error

    def _missing_parents(self, path: Path) -> list[Path]:
        missing = []
        for parent in path.parents:
            if parent == self.root or parent in self.root.parents:
                break
            if not parent.exists():
                missing.append(parent)
        return missing

    @staticmethod
    def _remove(path: Path) -> None:
        if path.is_symlink() or path.is_file():
            path.unlink()
        elif path.is_dir():
            shutil.rmtree(path)

    @staticmethod
    def _copy(source: Path, destination: Path) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir() and not source.is_symlink():
            shutil.copytree(source, destination, symlinks=True)
        else:
            shutil.copy2(source, destination, follow_symlinks=False)
