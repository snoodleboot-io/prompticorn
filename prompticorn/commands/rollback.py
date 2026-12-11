"""`prompticorn rollback` (PRO-123).

Wiring and presentation over
:class:`~prompticorn.regenerate.rollback_service.RollbackService`.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import click

from prompticorn.commands.project_context import ProjectContext
from prompticorn.lockfile import ExitCode, LockService
from prompticorn.lockfile.errors import LockError
from prompticorn.regenerate.rollback_service import RollbackService


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@click.command("rollback")
def rollback_command():
    """
    Return to the previous lock and the tree it describes.

    Every time the lock is replaced, the one before it is kept at
    `.prompticorn/prompticorn.lock.prev`. This regenerates from it, exactly as
    `regenerate` does, then makes it the current lock. One step only: the
    previous lock is consumed, so rolling back again has nothing to go to.

    Like `regenerate`, it refuses if the sources no longer match the previous
    lock, and changes nothing. It is atomic and works offline.

    \b
    Exit codes:
        0  rolled back; the tree matches the previous lock
        1  there is nothing to roll back to, or the sources moved so it was refused
        3  the previous lock is unusable
        4  the rebuild did not reproduce the previous lock (a defect)
        5  an artifact the previous lock pins could not be obtained

    \b
    Usage:
        prompticorn rollback
    """
    project = ProjectContext.load(Path("."))
    service = RollbackService(project.root, project.tool, project.config, project.output_paths)

    if not service.has_previous():
        click.secho(
            "\n✗ Nothing to roll back to: there is no previous lock "
            f"({LockService.previous_path(project.root)}). It is kept when an upgrade or "
            "re-lock replaces the lock, and consumed by a rollback.",
            fg="red",
            err=True,
        )
        sys.exit(ExitCode.DRIFT)

    try:
        service.previous_lock()
    except LockError as error:
        click.secho(f"\n✗ The previous lock is unusable: {error}", fg="red", err=True)
        sys.exit(ExitCode.UNUSABLE_LOCK)

    click.secho(f"\n  Rolling {project.tool} configuration back to the previous lock...", bold=True)
    try:
        result = service.roll_back(project.builder, _utc_now())
    except LockError as error:
        click.secho(f"\n✗ {error}", fg="red", err=True)
        sys.exit(ExitCode.DRIFT)

    report = result.report
    if result.rolled_back:
        click.secho(f"\n✓ Rolled back. {report.render()}", fg="green")
        sys.exit(ExitCode.CLEAN)

    if report.refused:
        click.secho(
            "\n✗ Not rolling back: the sources no longer match the previous lock, so "
            "the old tree cannot be reproduced. Nothing was changed.",
            fg="red",
            err=True,
        )
        click.echo("\n" + (report.source_error or report.drift.render()))
    else:
        click.secho(f"\n✗ {report.render()}\n  Nothing was changed.", fg="red", err=True)
    sys.exit(report.exit_code)
