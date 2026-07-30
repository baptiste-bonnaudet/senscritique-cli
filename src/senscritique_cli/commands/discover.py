"""The discovery roulette.

Registered as a top-level command rather than under ``browse``, because it is
the entry point people reach for most casually.
"""

from __future__ import annotations

from typing import Annotated

import typer
from senscritique import DiscoveryMood, DiscoveryType

from ..client import build_client, resolve_universe
from ..options import FormatOpt, LogJsonOpt, OutputOpt, UniverseArg, VerboseOpt, start
from ..render import Columns, OutputFormat, col, emit_record

DISCOVER_COLUMNS: Columns = (
    col("Fresh", "fresh.work.title"),
    col("Fresh year", "fresh.work.year"),
    col("Fresh rating", "fresh.work.rating"),
    col("Fresh, similar to", "fresh.similar.title"),
    col("Popular", "popular.work.title"),
    col("Popular year", "popular.work.year"),
    col("Popular rating", "popular.work.rating"),
    col("Popular, similar to", "popular.similar.title"),
)


def discover(
    universe: UniverseArg = None,
    mood: Annotated[
        DiscoveryMood | None, typer.Option("--mood", help="Mood filter.")
    ] = None,
    kind: Annotated[
        DiscoveryType | None,
        typer.Option(
            "--type", help="Quality bucket: banger, dud, mid, or guilty pleasure."
        ),
    ] = None,
    exclude: Annotated[
        list[int] | None,
        typer.Option("--exclude", help="Work id to exclude, repeatable."),
    ] = None,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """Draw suggestions from the site's discovery roulette."""
    start(fmt, verbose, log_json)
    resolved_universe = resolve_universe(universe)
    with build_client() as sc:
        result = sc.discover_products(
            resolved_universe,
            mood=mood,
            type=kind,
            excluded_ids=exclude,
        )
    emit_record(result, DISCOVER_COLUMNS, fmt=fmt, output=output)
