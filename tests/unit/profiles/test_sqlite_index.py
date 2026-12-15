"""The profile SQLite index: derived, never authoritative (PRO-131).

Each acceptance criterion has a test named for it. The load-bearing one is the
delete-and-rebuild test: if a later change makes the index authoritative for any
field, listing output stops being identical with and without ``store.db``.
"""

from __future__ import annotations

import multiprocessing
import sqlite3
from pathlib import Path

import pytest

from prompticorn.profiles import FileProfileStore, ProfileSummary
from prompticorn.profiles import profile_service as service_module
from prompticorn.profiles.sqlite_index import SqliteIndex
from prompticorn.store.install_index import InstallIndex
from prompticorn.store.schema import SCHEMA_VERSION, current_version

NOW = "2026-09-12T12:00:00Z"
LATER = "2026-09-13T12:00:00Z"
PAYLOAD = {"spec": {"language": "python"}, "variant": "verbose"}
DESCRIPTION = "house standard"
SECRET = "very-distinctive-payload-value"


@pytest.fixture
def store(tmp_path: Path) -> FileProfileStore:
    return FileProfileStore(root=tmp_path / "profiles")


@pytest.fixture
def populated(store: FileProfileStore) -> FileProfileStore:
    store.save("backend", PAYLOAD, "", NOW)
    store.save("backend", {**PAYLOAD, "variant": "minimal"}, DESCRIPTION, LATER)
    store.save("frontend", PAYLOAD, "", NOW)
    return store


def _db(store: FileProfileStore) -> Path:
    return store.index_path


def _listing(store: FileProfileStore) -> tuple:
    return (
        store.names(),
        store.summaries(),
        {n: store.current_version(n) for n in store.names()},
        {n: store.versions_of(n) for n in store.names()},
    )


class TestDeleteAndRebuild:
    def test_removing_store_db_between_identical_invocations_changes_nothing(
        self, populated: FileProfileStore
    ):
        first = _listing(populated)
        assert _db(populated).is_file()

        for suffix in ("", "-wal", "-shm"):
            Path(f"{_db(populated)}{suffix}").unlink(missing_ok=True)
        second = _listing(populated)

        assert first == second
        assert second[1][0] == ProfileSummary("backend", 2, LATER, DESCRIPTION)

    def test_index_that_lies_is_not_believed(self, populated: FileProfileStore):
        """An index claiming a version the files lack must not leak out."""
        populated._index().record(  # noqa: SLF001
            populated.load("backend", 2).__class__(
                name="backend", version=9, payload={}, created_at="2099-01-01"
            )
        )

        assert populated.current_version("backend") == 2
        assert populated.summary("backend") == ProfileSummary("backend", 2, LATER, DESCRIPTION)

    def test_index_that_trails_is_caught_up(self, populated: FileProfileStore):
        """A version written by hand, behind the index's back, is still found."""
        (populated.directory_for("backend") / "v3.yaml").write_text(
            "name: backend\nversion: 3\ncreated_at: '2026-10-01'\npayload: {a: 1}\n"
        )

        assert populated.current_version("backend") == 3
        assert populated._index().lookup("backend").current_version == 3  # noqa: SLF001

    def test_deleted_profile_is_forgotten(self, populated: FileProfileStore):
        populated.delete("frontend")

        assert populated.summary("frontend") is None
        assert populated._index().lookup("frontend") is None  # noqa: SLF001

    def test_rebuild_reconstructs_everything_from_files(self, populated: FileProfileStore):
        _db(populated).unlink()

        assert populated.rebuild_index() is True

        connection = sqlite3.connect(_db(populated))
        assert connection.execute(
            "SELECT name, current_version FROM profiles ORDER BY 1"
        ).fetchall() == [
            ("backend", 2),
            ("frontend", 1),
        ]
        assert connection.execute("SELECT COUNT(*) FROM profile_versions").fetchone()[0] == 3
        connection.close()

    def test_rebuild_discards_rows_with_no_file(self, populated: FileProfileStore):
        connection = sqlite3.connect(_db(populated))
        connection.execute("INSERT INTO profiles VALUES ('ghost', 'user', 4, 'x', '')")
        connection.commit()
        connection.close()

        populated.rebuild_index()

        connection = sqlite3.connect(_db(populated))
        assert connection.execute("SELECT 1 FROM profiles WHERE name = 'ghost'").fetchone() is None
        connection.close()


class TestDamagedDatabases:
    @pytest.mark.parametrize("keep_bytes", [0, 10, 200])
    def test_truncated_database_degrades_to_a_rebuild(
        self, populated: FileProfileStore, keep_bytes: int
    ):
        expected = _listing(populated)
        database = _db(populated)
        populated._index()  # noqa: SLF001
        for suffix in ("-wal", "-shm"):
            Path(f"{database}{suffix}").unlink(missing_ok=True)
        database.write_bytes(database.read_bytes()[:keep_bytes])

        assert _listing(populated) == expected
        populated.save("backend", PAYLOAD, "", LATER)
        assert populated.current_version("backend") == 3

    def test_garbage_file_degrades_to_a_rebuild(self, populated: FileProfileStore):
        expected = _listing(populated)
        _db(populated).write_bytes(b"this is not sqlite" * 100)

        assert _listing(populated) == expected
        assert populated._index().lookup("backend").current_version == 2  # noqa: SLF001

    def test_newer_schema_version_is_left_alone_and_not_used(self, populated: FileProfileStore):
        expected = _listing(populated)
        connection = sqlite3.connect(_db(populated))
        connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 5}")
        connection.close()

        assert _listing(populated) == expected
        populated.save("frontend", PAYLOAD, "", LATER)
        assert populated.current_version("frontend") == 2
        connection = sqlite3.connect(_db(populated))
        assert current_version(connection) == SCHEMA_VERSION + 5
        connection.close()

    def test_missing_profile_tables_at_current_version_are_recreated(
        self, populated: FileProfileStore
    ):
        expected = _listing(populated)
        connection = sqlite3.connect(_db(populated))
        connection.execute("DROP TABLE profiles")
        connection.commit()
        connection.close()

        assert _listing(populated) == expected
        assert populated._index().lookup("backend") is not None  # noqa: SLF001

    def test_old_schema_version_is_migrated_and_install_data_kept(self, tmp_path: Path):
        database = tmp_path / "store.db"
        with InstallIndex(database) as installs:
            installs.record_repo("r1", tmp_path, NOW)
        connection = sqlite3.connect(database)
        connection.execute("DROP TABLE profiles")
        connection.execute("DROP TABLE profile_versions")
        connection.execute("PRAGMA user_version = 1")
        connection.commit()
        connection.close()
        store = FileProfileStore(root=tmp_path / "profiles")

        store.save("backend", PAYLOAD, "", NOW)

        assert store.summary("backend") == ProfileSummary("backend", 1, NOW, "")
        with InstallIndex(database) as installs:
            assert installs.repos() == (("r1", tmp_path),)

    def test_v2_database_migrates_to_v3_and_descriptions_are_refreshed(self, tmp_path: Path):
        database = tmp_path / "store.db"
        with InstallIndex(database) as installs:
            installs.record_repo("r1", tmp_path, NOW)
        store = FileProfileStore(root=tmp_path / "profiles")
        store.save("backend", PAYLOAD, DESCRIPTION, NOW)
        connection = sqlite3.connect(database)
        connection.execute("ALTER TABLE profiles DROP COLUMN description")
        connection.execute("PRAGMA user_version = 2")
        connection.commit()
        connection.close()

        summary = store.summary("backend")

        assert summary == ProfileSummary("backend", 1, NOW, DESCRIPTION)
        connection = sqlite3.connect(database)
        assert current_version(connection) == 3
        assert connection.execute(
            "SELECT description FROM profiles WHERE name = 'backend'"
        ).fetchone() == (DESCRIPTION,)
        connection.close()
        with InstallIndex(database) as installs:
            assert installs.repos() == (("r1", tmp_path),)

    def test_repair_keeps_the_install_index(self, populated: FileProfileStore, tmp_path: Path):
        with InstallIndex(_db(populated)) as installs:
            installs.record_repo("r1", tmp_path, NOW)
        connection = sqlite3.connect(_db(populated))
        connection.execute("DROP TABLE profile_versions")
        connection.commit()
        connection.close()

        populated.current_version("backend")

        with InstallIndex(_db(populated)) as installs:
            assert installs.repos() == (("r1", tmp_path),)


def _save_many(root: str, label: str, count: int) -> None:
    store = FileProfileStore(root=Path(root))
    for _ in range(count):
        store.save(label, PAYLOAD, "", NOW)


class TestConcurrency:
    def test_database_is_in_wal_mode(self, populated: FileProfileStore):
        connection = sqlite3.connect(_db(populated))
        assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        connection.close()

    def test_reader_is_not_blocked_by_an_open_writer(self, populated: FileProfileStore):
        writer = sqlite3.connect(_db(populated))
        writer.execute("BEGIN IMMEDIATE")
        writer.execute("INSERT INTO profiles VALUES ('pending', 'user', 1, 'x', '')")
        try:
            assert populated._index().lookup("backend") is not None  # noqa: SLF001
            assert populated.current_version("backend") == 2
        finally:
            writer.rollback()
            writer.close()

    def test_two_processes_saving_concurrently_leave_a_consistent_index(self, tmp_path: Path):
        root = tmp_path / "profiles"
        context = multiprocessing.get_context("spawn")
        workers = [
            context.Process(target=_save_many, args=(str(root), label, 8))
            for label in ("alpha", "beta", "alpha", "beta")
        ]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(timeout=120)
            assert worker.exitcode == 0

        store = FileProfileStore(root=root)
        indexed = {n: store._index().lookup(n) for n in ("alpha", "beta")}  # noqa: SLF001
        assert store.versions_of("alpha") == tuple(range(1, 17))
        assert store.current_version("alpha") == 16
        assert indexed["alpha"] is not None and indexed["alpha"].current_version == 16
        assert indexed["beta"] is not None and indexed["beta"].current_version == 16


class TestIndexHoldsNoContent:
    def test_no_payload_text_is_stored(self, store: FileProfileStore):
        store.save("backend", {"note": SECRET}, "a description", NOW)

        raw = b"".join(p.read_bytes() for p in _db(store).parent.glob("store.db*") if p.is_file())

        assert SECRET.encode() not in raw

    def test_only_rebuildable_columns_exist(self, populated: FileProfileStore):
        connection = sqlite3.connect(_db(populated))
        profiles = [r[1] for r in connection.execute("PRAGMA table_info(profiles)")]
        versions = [r[1] for r in connection.execute("PRAGMA table_info(profile_versions)")]
        connection.close()

        assert profiles == ["name", "scope", "current_version", "updated_at", "description"]
        assert versions == ["name", "version", "digest", "source", "fetched_at"]

    def test_digest_matches_the_profile(self, populated: FileProfileStore):
        connection = sqlite3.connect(_db(populated))
        digest = connection.execute(
            "SELECT digest FROM profile_versions WHERE name = 'backend' AND version = 2"
        ).fetchone()[0]
        connection.close()

        assert digest == populated.load("backend", 2).digest()


class TestStructure:
    def test_service_layer_never_touches_the_index(self):
        source = Path(service_module.__file__).read_text(encoding="utf-8")

        assert "sqlite_index" not in source
        assert "SqliteIndex" not in source

    def test_listing_does_not_depend_on_the_clock(self, populated: FileProfileStore):
        assert populated.summary("backend").updated_at == LATER  # type: ignore[union-attr]


class TestSecurity:
    @pytest.mark.parametrize(
        "name", ["../evil", "a/b", "x'; DROP TABLE profiles;--", ".hidden", ""]
    )
    def test_hostile_names_are_refused_before_the_index_sees_them(
        self, store: FileProfileStore, name: str
    ):
        from prompticorn.profiles import InvalidProfileNameError

        with pytest.raises(InvalidProfileNameError):
            store.summary(name)
        with pytest.raises(InvalidProfileNameError):
            store.save(name, PAYLOAD, "", NOW)

    def test_names_are_bound_as_parameters(self, tmp_path: Path):
        index = SqliteIndex(tmp_path / "store.db")

        assert index.lookup("x' OR '1'='1") is None
        connection = sqlite3.connect(tmp_path / "store.db")
        assert connection.execute("SELECT COUNT(*) FROM profiles").fetchone()[0] == 0
        connection.close()
