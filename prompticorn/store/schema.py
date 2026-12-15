"""The install index's schema, and how it moves forward (PRO-128).

This is mutable state living outside git, so it needs a version and a migration
path **from the first commit**. Retrofitting one after real users have data is
the migration nobody wants to run, and the cost of doing it now is a table with
one row in it.

Migrations are a list, applied in order from whatever version the database is
at. Each is idempotent enough to survive being interrupted, because a CLI can be
killed between statements.

**Two tables the ticket lists are deliberately absent.** ``blobs`` would record
what the content-addressed store already knows authoritatively (PRO-127), and a
second record of the same thing is exactly the index-disagreeing-with-the-truth
problem this file exists to avoid. ``sources`` arrives with the ticket that
configures sources, through the migration path established here — which also
proves the path works, rather than asserting that it does.
"""

from __future__ import annotations

import sqlite3

SCHEMA_VERSION = 3

# Every statement runs inside one transaction per migration step, so a killed
# process leaves the database at the previous version rather than half-migrated.
_MIGRATIONS: tuple[tuple[int, tuple[str, ...]], ...] = (
    (
        1,
        (
            """
            CREATE TABLE IF NOT EXISTS repos (
                repo_id       TEXT PRIMARY KEY,
                path          TEXT NOT NULL,
                last_seen_at  TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS installs (
                repo_id       TEXT NOT NULL,
                artifact_id   TEXT NOT NULL,
                version       TEXT NOT NULL,
                digest        TEXT NOT NULL,
                source        TEXT,
                installed_at  TEXT NOT NULL,
                PRIMARY KEY (repo_id, artifact_id),
                FOREIGN KEY (repo_id) REFERENCES repos (repo_id) ON DELETE CASCADE
            )
            """,
            "CREATE INDEX IF NOT EXISTS installs_by_artifact ON installs (artifact_id)",
        ),
    ),
    (
        # PRO-131: a derived index over the profile files. Metadata and digests
        # only, never a profile's content, so every row can be rebuilt from
        # ``profiles/<name>/v<N>.yaml``.
        2,
        (
            """
            CREATE TABLE IF NOT EXISTS profiles (
                name             TEXT PRIMARY KEY,
                scope            TEXT NOT NULL,
                current_version  INTEGER NOT NULL,
                updated_at       TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS profile_versions (
                name        TEXT NOT NULL,
                version     INTEGER NOT NULL,
                digest      TEXT NOT NULL,
                source      TEXT NOT NULL,
                fetched_at  TEXT NOT NULL,
                PRIMARY KEY (name, version)
            )
            """,
        ),
    ),
    (
        # PRO-208: ``profile list`` shows each profile's description, which comes
        # from the profile file and so stays rebuildable. Existing rows were
        # written without it, so they are dropped here; the next read misses and
        # refreshes them from the files rather than believing an empty column.
        3,
        (
            "ALTER TABLE profiles ADD COLUMN description TEXT NOT NULL DEFAULT ''",
            "DELETE FROM profiles",
        ),
    ),
)

# The tables the profile index owns, so it can be repaired without touching the
# install index's. The base is the schema version just before they appeared.
PROFILE_TABLES = ("profile_versions", "profiles")
PROFILE_MIGRATION_BASE = 1


def current_version(connection: sqlite3.Connection) -> int:
    """The schema version this database is at.

    Uses SQLite's own ``user_version`` rather than a table of our own: it needs
    no schema to read, so a database at version 0 answers correctly instead of
    failing on a missing table.
    """
    return int(connection.execute("PRAGMA user_version").fetchone()[0])


def migrate(connection: sqlite3.Connection) -> int:
    """Bring the database up to :data:`SCHEMA_VERSION`. Returns the version.

    A database from a *newer* prompticorn is left alone and reported, not
    downgraded. Rewriting a schema this version does not understand would lose
    data that the version which wrote it can still use.
    """
    version = current_version(connection)
    if version > SCHEMA_VERSION:
        return version

    for target, statements in _MIGRATIONS:
        if target <= version:
            continue
        # Take the write lock *before* re-reading the version. Two processes
        # opening a fresh database both see version 0; without this, both run
        # every step, and a step that is not idempotent (PRO-208's ALTER TABLE)
        # fails in the second process, whose repair then wipes rows the first
        # had already written.
        connection.execute("BEGIN IMMEDIATE")
        try:
            version = current_version(connection)
            if target > version:
                for statement in statements:
                    connection.execute(statement)
                connection.execute(f"PRAGMA user_version = {target}")
                version = target
            connection.execute("COMMIT")
        except BaseException:
            connection.execute("ROLLBACK")
            raise
    return version
