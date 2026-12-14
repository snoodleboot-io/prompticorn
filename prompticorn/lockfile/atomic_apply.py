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

Crash recovery (PRO-207). The snapshot lives in ``<root>/.prompticorn-txn/``,
not a system temp directory, and a journal beside it records what was tracked.
The journal is written, fsynced and renamed into place only once the snapshot is
complete, and the whole directory is removed on exit. So a directory that is
still there on the next run means the previous run died - SIGKILL, power loss, a
dropped SSH session - somewhere between "snapshot complete" and "exit":

- journal present: the snapshot is whole and the tree may be half changed, so
  the next :class:`AtomicApply` entered under the same root **rolls back** to it
  before doing anything else (:attr:`AtomicApply.recovered` is then true);
- journal absent: the run died while snapshotting, before any tracked path was
  touched, so the leftover is simply deleted.

Roll back, not forward, on purpose. Which half of a commit finished is not
knowable from the tree alone, and "the state before the interrupted run" is
always a state the lock described correctly. Rolling forward would need every
staged file durable and a second marker; the cost is that the interrupted run
must be repeated, which is the same as what happens for any other failure.

Residual window, bounded: a crash during recovery itself is safe (restore is
idempotent and the journal is removed last). A crash while the journal is
being renamed in leaves either the old state (no journal) or the new one,
never a torn file. Files outside the tracked paths are never restored. A second
process running at the same time is refused while the first is alive, by pid.
"""

from __future__ import annotations

import json
import os
import shutil
from collections.abc import Iterable, Mapping
from pathlib import Path
from types import TracebackType

from prompticorn.lockfile.errors import LockError, RollbackFailedError

_STAGING_SUFFIX = ".prompticorn-staging"

#: Where an in-flight transaction keeps its snapshot and journal, under the root.
TRANSACTION_DIRECTORY = ".prompticorn-txn"
_BACKUP_NAME = "backup"
_JOURNAL_NAME = "journal.json"
_JOURNAL_VERSION = 1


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
        self.recovered = False

    @property
    def _txn(self) -> Path:
        return self.root / TRANSACTION_DIRECTORY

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
        self.recovered = self._recover()
        self._txn.mkdir(parents=True)
        self._backup = self._txn / _BACKUP_NAME
        self._backup.mkdir()
        for relative in self._tracked:
            source = self.root / relative
            if source.is_symlink() or source.exists():
                self._copy(source, self._backup / relative)
                self._existed.add(relative)
            self._created_dirs.extend(self._missing_parents(source))
        self._arm()
        return self

    def _arm(self) -> None:
        """Make the snapshot count: flush it, then publish the journal atomically."""
        assert self._backup is not None
        self._fsync_tree(self._backup)
        journal = {
            "version": _JOURNAL_VERSION,
            "pid": os.getpid(),
            "tracked": list(self._tracked),
            "existed": sorted(self._existed),
            "created_dirs": [d.relative_to(self.root).as_posix() for d in self._created_dirs],
        }
        pending = self._txn / (_JOURNAL_NAME + ".tmp")
        with pending.open("w", encoding="utf-8") as handle:
            json.dump(journal, handle, sort_keys=True)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(pending, self._txn / _JOURNAL_NAME)
        self._fsync_directory(self._txn)

    def _recover(self) -> bool:
        """Undo a previous run that died mid-transaction. True if one was undone.

        Raises:
            RollbackFailedError: If the leftover snapshot cannot be restored; it
                is kept, and the next run tries again.
            LockError: If the run that owns the leftover is still alive.
        """
        txn = self._txn
        if not txn.is_dir():
            return False
        journal_path = txn / _JOURNAL_NAME
        if not journal_path.is_file():
            shutil.rmtree(txn, ignore_errors=True)  # died while snapshotting; nothing changed
            return False
        try:
            journal = json.loads(journal_path.read_text(encoding="utf-8"))
            pid = int(journal["pid"])
            tracked = tuple(journal["tracked"])
            existed = set(journal["existed"])
            created = [self.root / item for item in journal["created_dirs"]]
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise RollbackFailedError(str(txn), f"unreadable journal: {error}") from error
        if pid != os.getpid() and self._is_alive(pid):
            raise LockError(
                f"another prompticorn process (pid {pid}) is applying changes to "
                f"{self.root}; wait for it to finish."
            )
        self._restore_from(txn / _BACKUP_NAME, tracked, existed, created)
        shutil.rmtree(txn, ignore_errors=True)
        return True

    @staticmethod
    def _is_alive(pid: int) -> bool:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except OSError:
            return True  # exists, owned by someone else
        return True

    @staticmethod
    def _fsync_directory(path: Path) -> None:
        try:
            descriptor = os.open(path, os.O_RDONLY)
        except OSError:
            return  # not supported on this platform; best effort
        try:
            os.fsync(descriptor)
        except OSError:
            pass
        finally:
            os.close(descriptor)

    @classmethod
    def _fsync_tree(cls, path: Path) -> None:
        for current, _dirs, files in os.walk(path):
            for name in files:
                file_path = Path(current, name)
                if file_path.is_symlink():
                    continue
                try:
                    with file_path.open("rb") as handle:
                        os.fsync(handle.fileno())
                except OSError:
                    continue
            cls._fsync_directory(Path(current))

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
            # _restore clears the handle when it fails, keeping the copy and the
            # journal so the next run can try again.
            if self._backup is not None:
                shutil.rmtree(self._txn, ignore_errors=True)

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
            self._restore_from(backup, self._tracked, self._existed, self._created_dirs)
        except RollbackFailedError:
            self._backup = None  # keep the copy: it is now the only good one
            raise

    @classmethod
    def _restore_from(
        cls, backup: Path, tracked: Iterable[str], existed: set[str], created: list[Path]
    ) -> None:
        root = backup.parent.parent
        try:
            for relative in tracked:
                target = root / relative
                cls._remove(target)
                if relative in existed:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    cls._copy(backup / relative, target)
            for directory in sorted(created, key=lambda d: len(d.parts), reverse=True):
                if directory.is_dir() and not any(directory.iterdir()):
                    directory.rmdir()
        except OSError as error:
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
