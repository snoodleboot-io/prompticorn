"""`prompticorn publish` (PRO-126).

Wiring and presentation only; behaviour lives in :mod:`prompticorn.publish`.
"""

from __future__ import annotations

from pathlib import Path

import click

from prompticorn.publish.artifact_publisher import ArtifactPublisher
from prompticorn.publish.errors import PublishError
from prompticorn.publish.publish_target_resolver import PublishTargetResolver


@click.command("publish")
@click.argument("path", type=click.Path(path_type=Path), default=".")
@click.option(
    "--to",
    "target",
    default=None,
    help="Where to publish: git:<url>, dir:<path>, a source declared in the "
    "manifest, or a path to a directory or git repository.",
)
@click.option(
    "--force",
    is_flag=True,
    help="Overwrite an already-published version. Versions are immutable "
    "by default; consumers pinned to the old digest will fail verification.",
)
def publish_command(path: Path, target: str | None, force: bool):
    """Validate an artifact, then write and tag it in a git or local-directory source.

    Publishing is refused if validation fails.
    """
    from prompticorn.config_handler import ConfigHandler

    try:
        resolver = PublishTargetResolver(Path.cwd(), ConfigHandler.load_config())
        publisher = resolver.resolve(target)
        result = ArtifactPublisher().publish(path, publisher, force=force)
    except PublishError as error:
        raise click.ClickException(str(error)) from error
    click.secho(f"Published {result.artifact_id.render()} to {result.destination}", fg="green")
    click.echo(f"digest: {result.digest}")
