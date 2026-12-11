"""`prompticorn why <unit>` — explain how a unit resolved (PRO-121).

Answers from the same :class:`TraceBuilder` that writes
``.prompticorn/resolution.json``, over the layer stack installed for this
command, so the text, the JSON and the file can never disagree.
"""

from __future__ import annotations

import difflib
import json

import click

from prompticorn.artifact.package_version import bundled_version
from prompticorn.content.content_resolver import default_resolver
from prompticorn.content.errors import InvalidUnitIdError
from prompticorn.content.unit_id import UnitId
from prompticorn.trace import LayerDigest, TraceBuilder, UnitTrace

#: How many near misses to offer for an unknown unit.
_SUGGESTION_LIMIT = 5
_SUGGESTION_CUTOFF = 0.5
_DIGEST_PREVIEW = 12
_LAYER_WIDTH = 8


def _digest(item: LayerDigest) -> str:
    return f"sha256:{item.digest[:_DIGEST_PREVIEW]}…"


def _suggestions(raw: str) -> list[str]:
    known = [unit.id.render() for unit in default_resolver().units()]
    return difflib.get_close_matches(raw, known, n=_SUGGESTION_LIMIT, cutoff=_SUGGESTION_CUTOFF)


def _unknown_unit_message(raw: str, reason: str | None) -> str:
    lines = [f"Unknown unit {raw!r}." if reason is None else f"{raw!r} is not a unit id: {reason}"]
    near = _suggestions(raw)
    if near:
        lines.append("Did you mean:")
        lines.extend(f"  {name}" for name in near)
    else:
        lines.append("No similar units found; `prompticorn list` shows what is available.")
    return "\n".join(lines)


def _patch_target(operation: str, heading: str | None, content: str) -> str:
    """What a patch touched: the section it replaced, else what it inserted."""
    if operation == "replace_section" and heading:
        return f'"{heading.lstrip("#").strip()}"'
    stripped = content.strip()
    return f'"{stripped.splitlines()[0] if stripped else ""}"'


def render_text(trace: UnitTrace) -> str:
    """The human-readable explanation."""
    lines = [
        f"resolved: layer={trace.winner.layer}  {trace.version}  {_digest(trace.winner)}",
    ]
    if trace.shadowed:
        for item in trace.shadowed:
            lines.append(f"shadowed: layer={item.layer}  {_digest(item)}")
    else:
        lines.append("shadowed: none")

    if trace.patches:
        lines.append("patches applied:")
        for patch in trace.patches:
            target = _patch_target(patch.operation, patch.heading, patch.content)
            lines.append(
                f"  {patch.order}. {patch.layer:<{_LAYER_WIDTH}} {patch.operation:<16}→ {target}"
            )
    else:
        lines.append("patches applied: none")

    if trace.slots:
        lines.append("slots filled:")
        for fill in trace.slots:
            if fill.value is None:
                lines.append(f"  {fill.name} = (unfilled)")
            else:
                lines.append(f'  {fill.name} = "{fill.value}"   ({fill.source})')
    else:
        lines.append("slots filled: none")
    return "\n".join(lines)


@click.command("why")
@click.argument("unit")
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["text", "json"]),
    default="text",
    show_default=True,
    help="Output format. json is the resolution.json record for this unit.",
)
def why_command(unit: str, output_format: str) -> None:
    """Explain how UNIT resolved: winner, shadowed layers, patches, slot fills.

    UNIT is a unit id such as agent/security/minimal or skill/code-review-practices/minimal.
    """
    try:
        unit_id = UnitId.parse(unit)
    except InvalidUnitIdError as error:
        raise click.ClickException(_unknown_unit_message(unit, str(error))) from error

    builder = TraceBuilder(default_resolver(), bundled_version().render())
    trace = builder.trace_unit(unit_id)
    if trace is None:
        raise click.ClickException(_unknown_unit_message(unit_id.render(), None))

    if output_format == "json":
        click.echo(json.dumps(trace.to_mapping(), indent=2, sort_keys=True))
    else:
        click.echo(render_text(trace))
