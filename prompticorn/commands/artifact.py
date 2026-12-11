"""`prompticorn artifact` (PRO-126): init, validate, list, generate.

Wiring and presentation only; behaviour lives in :mod:`prompticorn.publish`.
"""

from __future__ import annotations

from pathlib import Path

import click

from prompticorn.publish.artifact_scaffolder import ArtifactScaffolder
from prompticorn.publish.artifact_validator import ArtifactValidator
from prompticorn.publish.errors import ProviderError, PublishError
from prompticorn.publish.provider_discovery import ProviderDiscovery
from prompticorn.publish.publish_target_resolver import PublishTargetResolver
from prompticorn.publish.trust_level import TrustLevel
from prompticorn.sources.errors import SourceError


@click.group("artifact")
def artifact_group():
    """
    Author, check and list artifacts.

    \b
    An artifact is a versioned bundle of agents, skills and workflows.
    Declarative artifacts are inert data verified by digest. Entry-point
    providers are Python and carry the trust of any installed dependency.

    \b
    Usage:
        prompticorn artifact init acme/house-standards
        prompticorn artifact validate ./house-standards
        prompticorn publish ./house-standards --to git:git@host:org/artifacts.git
    """


@artifact_group.command("init")
@click.argument("name")
@click.option(
    "--dir",
    "directory",
    type=click.Path(path_type=Path),
    default=None,
    help="Where to create it. Defaults to ./<name>.",
)
@click.option("--version", "version", default="0.1.0", show_default=True, help="Initial version.")
def init_command(name: str, directory: Path | None, version: str):
    """Scaffold an artifact: artifact.yaml plus an example of each unit kind."""
    target = directory or Path(name.rsplit("/", 1)[-1])
    try:
        created = ArtifactScaffolder().scaffold(name, target, version)
    except PublishError as error:
        raise click.ClickException(str(error)) from error
    click.echo(f"Created artifact {name}@{version} in {created}")
    click.echo(f"Next: prompticorn artifact validate {created}")


@artifact_group.command("validate")
@click.argument("path", type=click.Path(path_type=Path), default=".")
def validate_command(path: Path):
    """Check an artifact: schema, unit ids, patch targets, IR version, requires, slots."""
    report = ArtifactValidator().validate(path)
    for issue in report.issues:
        click.secho(
            issue.render(), fg="red" if issue.severity.value == "error" else "yellow", err=True
        )
    if not report.ok:
        click.secho(
            f"{len(report.errors)} error(s); {path} is not publishable.", fg="red", err=True
        )
        raise click.exceptions.Exit(1)
    click.secho(f"{path} is valid ({len(report.warnings)} warning(s)).", fg="green")


@artifact_group.command("list")
@click.option(
    "--from",
    "origin",
    default=None,
    help="A source to list artifacts from (git:<url>, dir:<path>, a declared source name, or a path).",
)
def list_command(origin: str | None):
    """List artifacts in a source, and the entry-point providers installed.

    Every line states its trust level. Listing providers reads package
    metadata only; it does not import them.
    """
    for artifact_line in _artifact_lines(origin):
        click.echo(artifact_line)

    providers = ProviderDiscovery().discover()
    click.echo("Providers:")
    if not providers:
        click.echo("  (none installed)")
    for info in providers:
        origin_text = f" from {info.distribution}" if info.distribution else ""
        click.echo(
            f"  {info.name}  {info.target}{origin_text}  [{info.trust.value}: {info.trust.summary}]"
        )


@artifact_group.command("generate")
@click.argument("provider")
@click.option(
    "--out",
    "output",
    type=click.Path(path_type=Path),
    required=True,
    help="Empty or new directory to generate the artifact tree into.",
)
def generate_command(provider: str, output: Path):
    """Run an entry-point provider to generate an artifact tree.

    This imports and runs the provider's Python code with your privileges.
    """
    if output.exists() and any(output.iterdir()):
        raise click.ClickException(f"{output} is not empty; nothing was generated")
    click.secho(f"Running provider {provider!r}: {TrustLevel.CODE.summary}.", fg="yellow", err=True)
    try:
        ProviderDiscovery().generate(provider, output)
    except ProviderError as error:
        raise click.ClickException(str(error)) from error
    click.echo(f"Generated into {output}. Next: prompticorn artifact validate {output}")


def _artifact_lines(origin: str | None) -> list[str]:
    from prompticorn.config_handler import ConfigHandler

    config = ConfigHandler.load_config()
    resolver = PublishTargetResolver(Path.cwd(), config)
    lines = ["Artifacts:"]
    try:
        sources = resolver.read_sources(origin)
    except PublishError as error:
        raise click.ClickException(str(error)) from error
    found = False
    for source in sources:
        try:
            for artifact_id in source.list_artifacts():
                found = True
                lines.append(
                    f"  {artifact_id.render()}  [{TrustLevel.DECLARATIVE.value}: "
                    f"{TrustLevel.DECLARATIVE.summary}]  source: {source.name}"
                )
        except SourceError as error:
            lines.append(f"  source {source.name}: {error}")
    if not found:
        lines.append("  (none)")
    return lines
