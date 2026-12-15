"""A derived SQLite index over the profile files (PRO-131).

**The files are the truth; this is a convenience.** Nothing here may be the only
place a fact lives. ``FileProfileStore`` is the sole constructor of this class,
so the service layer cannot come to depend on it, and every read the store
serves from here falls back to a directory scan when the index misses, is
unusable, or raises ``sqlite3.DatabaseError``. A test deletes the database
between two identical invocations and requires identical output.

**Content never enters the index.** Rows hold a name, a version, a digest, a
description and timestamps taken from the profile itself, all rebuildable from
``profiles/*/v*.yaml`` and none of it the payload.

**Failure is quiet by design.** Every method returns a default instead of
raising on a database fault. A damaged database is repaired in place (profile
tables dropped and recreated) or, failing that, deleted, because what it held
can be read again from disk. A database written by a *newer* prompticorn is
left untouched and simply not used, since it also holds data this version
cannot rebuild. A locked database is treated as a miss, not a fault.

The database is shared with the install index (``store.db``), in WAL mode so
concurrent invocations read while one writes. Each call opens and closes its own
connection, which is what makes separate processes safe.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import TypeVar

from prompticorn.profiles.profile import Profile
from prompticorn.profiles.profile_summary import ProfileSummary
from prompticorn.store.schema import (
    PROFILE_MIGRATION_BASE,
    PROFILE_TABLES,
    SCHEMA_VERSION,
    current_version,
    migrate,
)
from prompticorn.store.store_paths import ensure_directory

SCOPE_USER = "user"
SOURCE_FILE = "file"
_BUSY_TIMEOUT_SECONDS = 5.0
_SIDECAR_SUFFIXES = ("", "-wal", "-shm")

_T = TypeVar("_T")


class SqliteIndex:
    """Profile metadata, derived from the files and never authoritative.

    Args:
        path: The shared ``store.db``.
    """

    def __init__(self, path: Path) -> None:
        self._path = path

    @property
    def path(self) -> Path:
        return self._path

    # -- reading ---------------------------------------------------------

    def lookup(self, name: str) -> ProfileSummary | None:
        """The indexed summary of one profile, or None on a miss or any fault."""

        def query(connection: sqlite3.Connection) -> ProfileSummary | None:
            row = connection.execute(
                "SELECT name, current_version, updated_at, description"
                " FROM profiles WHERE name = ?",
                (name,),
            ).fetchone()
            if row is None:
                return None
            return ProfileSummary(row[0], int(row[1]), row[2], row[3])

        return self._attempt(query, None)

    # -- writing ---------------------------------------------------------

    def record(self, profile: Profile) -> bool:
        """Index one version that has already landed on disk. Best effort."""

        def write(connection: sqlite3.Connection) -> bool:
            with connection:
                connection.execute("BEGIN IMMEDIATE")
                self._insert_version(connection, profile)
                connection.execute(
                    """
                    INSERT INTO profiles
                        (name, scope, current_version, updated_at, description)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT (name) DO UPDATE SET
                        current_version = excluded.current_version,
                        updated_at = excluded.updated_at,
                        description = excluded.description
                    WHERE excluded.current_version >= profiles.current_version
                    """,
                    (
                        profile.name,
                        SCOPE_USER,
                        profile.version,
                        profile.created_at,
                        profile.description,
                    ),
                )
            return True

        return self._attempt(write, False)

    def forget(self, name: str) -> bool:
        """Drop a profile whose files have already been removed."""

        def write(connection: sqlite3.Connection) -> bool:
            with connection:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute("DELETE FROM profile_versions WHERE name = ?", (name,))
                connection.execute("DELETE FROM profiles WHERE name = ?", (name,))
            return True

        return self._attempt(write, False)

    def rebuild(self, profiles: Iterable[Profile]) -> bool:
        """Replace the whole index with what ``profiles`` (read from disk) say.

        Everything is derived from the argument; nothing already in the index is
        consulted, which is what makes it safe to run against a database in any
        state.
        """
        everything = list(profiles)
        newest: dict[str, Profile] = {}
        for profile in everything:
            held = newest.get(profile.name)
            if held is None or profile.version > held.version:
                newest[profile.name] = profile
        current_rows = [
            (p.name, SCOPE_USER, p.version, p.created_at, p.description)
            for p in sorted(newest.values(), key=lambda p: p.name)
        ]

        def write(connection: sqlite3.Connection) -> bool:
            with connection:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute("DELETE FROM profile_versions")
                connection.execute("DELETE FROM profiles")
                for profile in everything:
                    self._insert_version(connection, profile)
                connection.executemany(
                    "INSERT INTO profiles"
                    " (name, scope, current_version, updated_at, description)"
                    " VALUES (?, ?, ?, ?, ?)",
                    current_rows,
                )
            return True

        return self._attempt(write, False)

    @staticmethod
    def _insert_version(connection: sqlite3.Connection, profile: Profile) -> None:
        connection.execute(
            "INSERT OR REPLACE INTO profile_versions"
            " (name, version, digest, source, fetched_at) VALUES (?, ?, ?, ?, ?)",
            (profile.name, profile.version, profile.digest(), SOURCE_FILE, profile.created_at),
        )

    # -- plumbing --------------------------------------------------------

    def _attempt(self, operation: Callable[[sqlite3.Connection], _T], default: _T) -> _T:
        """Run ``operation``, repairing a damaged database once, else give up.

        Returns ``default`` rather than raising for any database fault, so the
        caller's fallback to the files is the only failure path.
        """
        for repair_first in (False, True):
            if repair_first:
                self._repair()
            try:
                connection = self._connect()
            except sqlite3.DatabaseError as error:
                if _is_contention(error):
                    return default
                continue
            except OSError:
                return default
            if connection is None:
                return default
            try:
                return operation(connection)
            except sqlite3.DatabaseError as error:
                if _is_contention(error):
                    return default
            finally:
                connection.close()
        return default

    def _connect(self) -> sqlite3.Connection | None:
        """Open and migrate, or None if the database is from a newer version."""
        ensure_directory(self._path.parent)
        connection = sqlite3.connect(self._path, timeout=_BUSY_TIMEOUT_SECONDS)
        try:
            # WAL so concurrent invocations read while one writes. NORMAL
            # synchronous because losing the last write of a rebuildable index
            # to a power cut is not worth an fsync on every commit.
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("PRAGMA synchronous = NORMAL")
            if migrate(connection) > SCHEMA_VERSION:
                connection.close()
                return None
            if not self._has_profile_tables(connection):
                raise sqlite3.DatabaseError("profile tables missing")
        except BaseException:
            connection.close()
            raise
        return connection

    @staticmethod
    def _has_profile_tables(connection: sqlite3.Connection) -> bool:
        found = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name IN (?, ?)",
                PROFILE_TABLES,
            )
        }
        return found == set(PROFILE_TABLES)

    def _repair(self) -> None:
        """Rebuild the profile tables in place, else discard the database.

        The in-place path leaves the install index's tables alone. Only a file
        that cannot be opened at all is deleted, as ``InstallIndex`` does.
        """
        try:
            connection = sqlite3.connect(self._path, timeout=_BUSY_TIMEOUT_SECONDS)
            try:
                if current_version(connection) > SCHEMA_VERSION:
                    return
                with connection:
                    for table in PROFILE_TABLES:
                        connection.execute(f"DROP TABLE IF EXISTS {table}")
                    connection.execute(f"PRAGMA user_version = {PROFILE_MIGRATION_BASE}")
                migrate(connection)
            finally:
                connection.close()
        except sqlite3.DatabaseError as error:
            if _is_contention(error):
                return
            for suffix in _SIDECAR_SUFFIXES:
                Path(f"{self._path}{suffix}").unlink(missing_ok=True)


def _is_contention(error: sqlite3.DatabaseError) -> bool:
    """A locked database is busy, not broken, and must never trigger a repair."""
    text = str(error).lower()
    return "locked" in text or "busy" in text
