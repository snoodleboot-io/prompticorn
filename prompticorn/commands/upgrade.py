"""`prompticorn upgrade` (PRO-122).

Wiring and presentation. Re-resolution, the diff and atomic application are in
:class:`~prompticorn.lockfile.upgrade_service.UpgradeService`.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import click

from prompticorn.commands.project_context import ProjectContext
from prompticorn.lockfile import NO_LOCK_HINT, ExitCode, LockService
from prompticorn.lockfile.errors import LockError, UpgradeError
from prompticorn.lockfile.upgrade_service import UpgradeService


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@click.command("upgrade")
@click.option("--dry-run", is_flag=True, help="Show what would change; write nothing.")
@click.option("--yes", "-y", is_flag=True, help="Apply without asking for confirmation.")
@click.option(
    "--to",
    "to",
    metavar="VERSION",
    help="Resolve to this version (or NAMESPACE/NAME@VERSION) instead of the newest.",
)
def upgrade_command(dry_run: bool, yes: bool, to: str | None):
    """
    Re-resolve the project, show what would change, then apply it atomically.

    The generated tree and the lock move together: if anything fails part way,
    both are restored exactly as they were.

    Unlike `build --frozen`, --dry-run exits 0 when there is drift: it reports,
    it does not gate. Content that changed under an unchanged version is shown
    and never applied; investigate it, then run `prompticorn lock`.

    \b
    Exit codes:
        0  applied, already up to date, or a dry run
        1  suspicious drift was refused, the upgrade was declined, or it failed
           and was rolled back
        3  there is no lock, or it is unusable
        5  a declared source could not supply an artifact

    \b
    Usage:
        prompticorn upgrade --dry-run
        prompticorn upgrade --yes
        prompticorn upgrade --to 1.2.0
    """
    project = ProjectContext.load(Path("."))
    service = UpgradeService(project.root, project.tool, project.config, project.output_paths)

    if not LockService.lock_path(project.root).is_file():
        click.secho(f"\n✗ No lock to upgrade from. {NO_LOCK_HINT}", fg="red", err=True)
        sys.exit(ExitCode.UNUSABLE_LOCK)

    try:
        outcome = service.plan(_utc_now(), to)
    except UpgradeError as error:
        click.secho(f"\n✗ {error}", fg="red", err=True)
        sys.exit(ExitCode.DRIFT)

    if outcome.is_unusable:
        click.secho(f"\n✗ {outcome.unusable_reason}", fg="red", err=True)
        sys.exit(ExitCode.UNUSABLE_LOCK)
    if outcome.is_unavailable:
        click.secho(f"\n✗ {outcome.unavailable_reason}", fg="red", err=True)
        sys.exit(ExitCode.SOURCE_ERROR)

    if outcome.report.is_clean:
        click.secho("\n✓ Already up to date: nothing to upgrade.", fg="green")
        sys.exit(ExitCode.CLEAN)

    click.echo("\n" + outcome.report.render())

    if dry_run:
        click.secho("\n  Dry run: nothing was written.", bold=True)
        sys.exit(ExitCode.CLEAN)

    if outcome.report.has_suspicious_drift:
        click.secho(
            "\n✗ Not upgrading: investigate the finding above, then run "
            "`prompticorn lock` once you trust it.",
            fg="red",
            err=True,
        )
        sys.exit(ExitCode.DRIFT)

    if not yes:
        click.confirm("\nApply this upgrade?", abort=True)

    try:
        result = service.apply(outcome.resolved, project.builder, _utc_now(), to)
    except LockError as error:
        click.secho(f"\n✗ {error}", fg="red", err=True)
        sys.exit(ExitCode.DRIFT)
    except Exception as error:  # noqa: BLE001 - a builder or source fault; state was restored
        click.secho(
            f"\n✗ Upgrade failed and was rolled back; nothing changed: {error}",
            fg="red",
            err=True,
        )
        sys.exit(ExitCode.DRIFT)

    for action in result.actions:
        click.echo(f"    {action}")
    click.secho(f"\n✓ Upgraded; updated {LockService.lock_path(project.root)}", fg="green")
    sys.exit(ExitCode.CLEAN)
