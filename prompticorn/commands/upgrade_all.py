"""`prompticorn upgrade --all` (PRO-129).

Plans every repository in the install index, shows one combined diff, and applies
on a single confirmation. Each repository is atomic on its own and no repository
can stop the others: see :class:`~prompticorn.commands.repo_upgrader.RepoUpgrader`.

The index is only ever consulted for *where repositories are*. What each one
needs is read from its own lock, as always.
"""

from __future__ import annotations

import fnmatch
import sys
from datetime import datetime, timezone
from pathlib import Path

import click

from prompticorn.commands.repo_upgrader import RepoUpgrader
from prompticorn.lockfile.fleet_report import FleetReport
from prompticorn.lockfile.repo_outcome import RepoOutcome
from prompticorn.lockfile.repo_status import RepoStatus
from prompticorn.store.install_index import InstallIndex

_EMPTY_INDEX = (
    "No repositories in the install index. `prompticorn status` run inside a "
    "repository adds it; a successful `upgrade --all` keeps it current."
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _matches(path: Path, pattern: str | None) -> bool:
    """Whether ``--filter`` admits a repository, by full path or directory name."""
    if pattern is None:
        return True
    return fnmatch.fnmatch(str(path), pattern) or fnmatch.fnmatch(path.name, pattern)


def run_upgrade_all(dry_run: bool, yes: bool, pattern: str | None, output_format: str) -> None:
    """Plan, confirm and apply across the index, then exit with the right code."""
    as_json = output_format == "json"
    # Prompts go to stderr in JSON mode so stdout stays parseable.
    say = (lambda *_a, **_k: None) if as_json else click.echo

    with InstallIndex() as index:
        known = index.repos()
        chosen = [(repo_id, path) for repo_id, path in known if _matches(path, pattern)]
        filtered_out = len(known) - len(chosen)

        if not chosen:
            message = _EMPTY_INDEX if not known else f"No repository matches {pattern!r}."
            if as_json:
                click.echo(FleetReport((), dry_run, filtered_out).to_json())
            else:
                click.echo(f"\n  {message}")
            sys.exit(0)

        upgrader = RepoUpgrader(index)
        planned = [upgrader.plan(repo_id, path, _utc_now()) for repo_id, path in chosen]
        for outcome in planned:
            say(_render_plan(outcome))

        missing = [outcome for outcome in planned if outcome.status is RepoStatus.MISSING]
        pending = [outcome for outcome in planned if outcome.status is RepoStatus.WOULD_UPGRADE]

        if dry_run:
            _finish(FleetReport(tuple(planned), True, filtered_out), as_json, say)

        results = list(planned)
        if pending:
            if not yes:
                click.confirm(f"\nUpgrade {len(pending)} repositories?", abort=True, err=as_json)
            results = [
                upgrader.apply(outcome, _utc_now()) if outcome in pending else outcome
                for outcome in planned
            ]

        pruned: list[str] = []
        if missing and (
            yes
            or click.confirm(
                f"\nRemove {len(missing)} missing repositories from the index?", err=as_json
            )
        ):
            for outcome in missing:
                index.forget_repo(outcome.repo_id)
                pruned.append(outcome.repo_id)

        _finish(FleetReport(tuple(results), False, filtered_out, tuple(pruned)), as_json, say)


def _finish(report: FleetReport, as_json: bool, say) -> None:
    if as_json:
        click.echo(report.to_json())
    else:
        for outcome in report.outcomes:
            if outcome.status in (RepoStatus.UPGRADED, RepoStatus.FAILED):
                say(f"  {_label(outcome)}: {outcome.detail or outcome.status.value}")
        say(report.render_summary())
        if report.dry_run:
            say("\n  Dry run: nothing was written.")
    sys.exit(report.exit_code)


def _label(outcome: RepoOutcome) -> str:
    return f"{outcome.status.value.replace('_', ' ')}  {outcome.path}"


def _render_plan(outcome: RepoOutcome) -> str:
    header = f"\n== {outcome.path}  [{outcome.status.value.replace('_', ' ')}]"
    lines = [header]
    if outcome.detail:
        lines.append(f"   {outcome.detail}")
    if outcome.diff:
        lines.append(outcome.diff)
    return "\n".join(lines)
