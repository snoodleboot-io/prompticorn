"""`prompticorn upgrade --all` (PRO-129).

Several repositories on one machine, one shared local-directory registry, and
the install index that tells `upgrade --all` where they are. Building a locked
repository is slow, so three are built once per module and copied for each test.
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import pytest

from prompticorn.lockfile import ExitCode, LockReader
from prompticorn.prompt_builder import PromptBuilder
from prompticorn.store import InstallIndex, store_paths
from prompticorn.store.install_recorder import InstallRecorder
from tests.unit.upgrade_support import (
    COORDINATE,
    corrupt_a_unit_digest,
    lock_path,
    publish,
    run,
    snapshot,
    write_manifest,
)

NAMES = ("alpha", "bravo", "charlie")


@pytest.fixture(scope="module")
def template(tmp_path_factory) -> Path:
    """Three repositories built and locked at 1.0.0."""
    base = tmp_path_factory.mktemp("fleet-template")
    registry = base / "registry"
    registry.mkdir()
    publish(registry, "1.0.0")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv(store_paths.HOME_VARIABLE, str(base / "store"))
        for name in NAMES:
            repo = base / name
            repo.mkdir()
            write_manifest(repo, registry, ">=1.0.0")
            patch.chdir(repo)
            run("build")
            run("lock")
    return base


@pytest.fixture
def fleet(template: Path, tmp_path: Path, monkeypatch) -> dict[str, Path]:
    """A private copy of the template, with every repository in a fresh index."""
    registry = tmp_path / "registry"
    shutil.copytree(template / "registry", registry)
    monkeypatch.setenv(store_paths.HOME_VARIABLE, str(tmp_path / "store"))
    repos = {}
    for name in NAMES:
        repo = tmp_path / name
        shutil.copytree(template / name, repo)
        write_manifest(repo, registry, ">=1.0.0")
        monkeypatch.chdir(repo)
        # The manifest moved, so the lock's manifest digest is stale: re-lock.
        run("lock")
        # What `status` should record: the absolute path (see TestIndexPaths).
        with InstallIndex() as index:
            InstallRecorder(index=index).record(repo.resolve(), "2026-01-01T00:00:00Z")
        repos[name] = repo
    monkeypatch.chdir(tmp_path)
    publish(registry, "2.0.0", "# Three\n")
    return repos


def everything(repos: dict[str, Path]) -> dict[str, dict[str, bytes]]:
    return {name: snapshot(path) for name, path in repos.items()}


def version_in(repo: Path) -> str:
    lock = LockReader.read(lock_path(repo))
    return next(a for a in lock.artifacts if a.identity.coordinate == COORDINATE).identity.render()


def report(result) -> dict:
    return json.loads(result.stdout)


class TestDryRun:
    def test_shows_a_per_repo_diff_and_writes_nothing(self, fleet) -> None:
        before = everything(fleet)

        result = run("upgrade", "--all", "--dry-run")

        assert result.exit_code == ExitCode.CLEAN, result.output
        for name in NAMES:
            assert str(fleet[name]) in result.output
        assert result.output.count(COORDINATE) >= len(NAMES)
        assert everything(fleet) == before

    def test_json_dry_run_is_machine_readable(self, fleet) -> None:
        result = run("upgrade", "--all", "--dry-run", "--format", "json")

        data = report(result)
        assert data["dry_run"] is True
        assert data["summary"]["would_upgrade"] == len(NAMES)
        assert {repo["status"] for repo in data["repos"]} == {"would_upgrade"}
        assert all(COORDINATE in repo["diff"] for repo in data["repos"])


class TestApply:
    def test_upgrades_every_repo_after_one_confirmation(self, fleet) -> None:
        result = run("upgrade", "--all", input="y\n")

        assert result.exit_code == ExitCode.CLEAN, result.output
        for repo in fleet.values():
            assert version_in(repo).endswith("2.0.0")

    def test_declining_changes_nothing(self, fleet) -> None:
        before = everything(fleet)

        result = run("upgrade", "--all", input="n\n")

        assert result.exit_code != ExitCode.CLEAN
        assert everything(fleet) == before

    def test_yes_skips_the_prompt(self, fleet) -> None:
        result = run("upgrade", "--all", "--yes")

        assert result.exit_code == ExitCode.CLEAN, result.output
        assert all(version_in(repo).endswith("2.0.0") for repo in fleet.values())

    def test_a_repo_already_current_is_reported_as_such(self, fleet) -> None:
        run("upgrade", "--all", "--yes")

        data = report(run("upgrade", "--all", "--yes", "--format", "json"))

        assert data["summary"]["up_to_date"] == len(NAMES)

    def test_the_working_directory_is_left_where_it_was(self, fleet, tmp_path: Path) -> None:
        run("upgrade", "--all", "--yes")

        assert Path.cwd() == tmp_path

    def test_filter_selects_by_name_or_path(self, fleet) -> None:
        result = run("upgrade", "--all", "--yes", "--filter", "b*", "--format", "json")

        data = report(result)
        assert [Path(repo["path"]).name for repo in data["repos"]] == ["bravo"]
        assert data["filtered_out"] == 2
        assert version_in(fleet["bravo"]).endswith("2.0.0")
        assert version_in(fleet["alpha"]).endswith("1.0.0")


class TestFailureIsolation:
    def test_an_unusable_lock_is_reported_and_the_rest_upgrade(self, fleet) -> None:
        lock_path(fleet["bravo"]).write_text("not: [valid", encoding="utf-8")
        before = snapshot(fleet["bravo"])

        result = run("upgrade", "--all", "--yes", "--format", "json")

        data = report(result)
        statuses = {Path(repo["path"]).name: repo["status"] for repo in data["repos"]}
        assert statuses == {"alpha": "upgraded", "bravo": "failed", "charlie": "upgraded"}
        assert result.exit_code == 1
        assert snapshot(fleet["bravo"]) == before

    def test_a_repo_that_dies_mid_apply_is_restored_and_the_rest_upgrade(
        self, fleet, monkeypatch
    ) -> None:
        before = snapshot(fleet["bravo"])
        real = PromptBuilder.build

        def die_in_bravo(self, root, *args, **kwargs):
            actions = real(self, root, *args, **kwargs)
            if Path.cwd().name == "bravo":
                (Path.cwd() / "CLAUDE.md").write_text("half-written", encoding="utf-8")
                raise RuntimeError("boom")
            return actions

        monkeypatch.setattr(PromptBuilder, "build", die_in_bravo)

        result = run("upgrade", "--all", "--yes", "--format", "json")

        data = report(result)
        statuses = {Path(repo["path"]).name: repo["status"] for repo in data["repos"]}
        assert statuses == {"alpha": "upgraded", "bravo": "failed", "charlie": "upgraded"}
        assert "rolled back" in next(r for r in data["repos"] if "bravo" in r["path"])["detail"]
        assert result.exit_code == 1
        assert snapshot(fleet["bravo"]) == before
        assert version_in(fleet["alpha"]).endswith("2.0.0")
        assert version_in(fleet["charlie"]).endswith("2.0.0")

    def test_suspicious_drift_is_a_failure_for_that_repo_only(self, fleet) -> None:
        # alpha's artifact would also move, which hides unit drift; pin its
        # range so only the unit digest differs.
        write_manifest(fleet["alpha"], fleet["alpha"].parent / "registry", "==1.0.0")
        run_in = os.getcwd()
        os.chdir(fleet["alpha"])
        try:
            run("lock")
            corrupt_a_unit_digest(fleet["alpha"])
        finally:
            os.chdir(run_in)

        data = report(run("upgrade", "--all", "--yes", "--format", "json"))

        statuses = {Path(repo["path"]).name: repo["status"] for repo in data["repos"]}
        assert statuses["alpha"] == "failed"
        assert statuses["bravo"] == "upgraded"

    def test_a_repo_with_no_lock_is_skipped_not_failed(self, fleet) -> None:
        lock_path(fleet["charlie"]).unlink()

        result = run("upgrade", "--all", "--yes", "--format", "json")

        data = report(result)
        statuses = {Path(repo["path"]).name: repo["status"] for repo in data["repos"]}
        assert statuses["charlie"] == "skipped"
        assert result.exit_code == ExitCode.CLEAN


class TestMissingRepos:
    def test_reported_and_not_pruned_on_a_dry_run(self, fleet) -> None:
        shutil.rmtree(fleet["charlie"])

        data = report(run("upgrade", "--all", "--dry-run", "--format", "json"))

        assert data["summary"]["missing"] == 1
        assert data["pruned"] == []
        assert len(InstallIndex().repos()) == len(NAMES)

    def test_pruned_from_the_index_on_confirmation(self, fleet) -> None:
        shutil.rmtree(fleet["charlie"])

        result = run("upgrade", "--all", "--yes", "--format", "json")

        data = report(result)
        assert len(data["pruned"]) == 1
        assert result.exit_code == ExitCode.CLEAN, "a missing repo is reported, not a failure"
        assert {path.name for _, path in InstallIndex().repos()} == {"alpha", "bravo"}

    def test_kept_when_the_prune_is_declined(self, fleet) -> None:
        shutil.rmtree(fleet["charlie"])

        result = run("upgrade", "--all", input="y\nn\n")

        assert "charlie" in result.output
        assert len(InstallIndex().repos()) == len(NAMES)


class TestExitCodeAndFormat:
    def test_exit_is_zero_when_nothing_failed(self, fleet) -> None:
        assert run("upgrade", "--all", "--yes").exit_code == ExitCode.CLEAN

    def test_json_output_is_only_json(self, fleet) -> None:
        result = run("upgrade", "--all", "--yes", "--format", "json")

        data = report(result)
        assert set(data) == {"dry_run", "summary", "filtered_out", "pruned", "repos"}
        assert data["summary"]["upgraded"] == len(NAMES)

    def test_an_empty_index_says_how_to_fill_it(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.setenv(store_paths.HOME_VARIABLE, str(tmp_path / "store"))
        monkeypatch.chdir(tmp_path)

        result = run("upgrade", "--all", "--dry-run")

        assert result.exit_code == ExitCode.CLEAN
        assert "prompticorn status" in result.output


class TestOptionValidation:
    def test_to_cannot_be_combined_with_all(self, fleet) -> None:
        assert run("upgrade", "--all", "--to", "1.0.0").exit_code == 2

    def test_filter_needs_all(self, fleet) -> None:
        assert run("upgrade", "--filter", "x*").exit_code == 2

    def test_format_needs_all(self, fleet) -> None:
        assert run("upgrade", "--format", "json").exit_code == 2


class TestIndexPaths:
    def test_a_relative_path_in_the_index_is_skipped_with_guidance(self, fleet) -> None:
        # Indexes written before the recorder resolved paths hold "." for any
        # repo `prompticorn status` ran in. Seed one such legacy entry.
        from prompticorn.store import InstallIndex

        with InstallIndex() as index:
            index.record_repo(_repo_id(fleet["alpha"]), Path("."), "2026-01-01T00:00:00Z")
        os.chdir(fleet["alpha"].parent)

        data = report(run("upgrade", "--all", "--dry-run", "--format", "json"))

        entry = next(repo for repo in data["repos"] if repo["repo_id"] == _repo_id(fleet["alpha"]))
        assert entry["status"] == "skipped"
        assert "relative path" in entry["detail"]


def _repo_id(repo: Path) -> str:
    from prompticorn.store.repo_identity import repo_id

    return repo_id(repo)
