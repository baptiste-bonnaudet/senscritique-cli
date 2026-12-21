"""Public profile and collection of a user."""

from __future__ import annotations

from typing import Annotated

import typer
from senscritique import CollectionAction, CollectionSort

from ..client import build_client, resolve_universe, resolve_user
from ..options import (
    AllOpt,
    FormatOpt,
    LimitOpt,
    LogJsonOpt,
    OutputOpt,
    StrictOpt,
    UniverseOpt,
    VerboseOpt,
    collect,
    start,
)
from ..render import Columns, OutputFormat, col, emit_record, emit_records

app = typer.Typer(
    help="Public profile and collection of a user.",
    no_args_is_help=True,
)

USERNAME_HELP = "Username. Optional: falls back to $SENSCRITIQUE_USER."

PROFILE_COLUMNS: Columns = (
    col("Username", "username"),
    col("Display name", "display_name"),
    col("Member since", "date_created"),
    col("Url", "url"),
    col("Ratings", "stats.rating_count"),
    col("Reviews", "stats.review_count"),
    col("Lists", "stats.list_count"),
    col("Followers", "stats.follower_count"),
    col("Collection", "stats.collection_count"),
)

COLLECTION_COLUMNS: Columns = (
    col("Title", "work.title"),
    col("Original title", "work.original_title"),
    col("Year", "work.year"),
    col("My rating", "user_rating"),
    col("Done on", "date_done"),
    col("Reviewed", "is_reviewed"),
)


@app.command()
def profile(
    username: Annotated[str | None, typer.Argument(help=USERNAME_HELP)] = None,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """A user's public profile: basics and their activity counters."""
    start(fmt, verbose, log_json)
    name = resolve_user(username)
    with build_client() as sc:
        result = sc.user_profile(name)
    emit_record(result, PROFILE_COLUMNS, fmt=fmt, output=output)


@app.command()
def collection(
    username: Annotated[str | None, typer.Argument(help=USERNAME_HELP)] = None,
    universe: UniverseOpt = None,
    action: Annotated[
        CollectionAction | None,
        typer.Option("--action", help="Which action to filter by [done]."),
    ] = None,
    genre_id: Annotated[
        int | None, typer.Option("--genre-id", help="Restrict to this genre id.")
    ] = None,
    year: Annotated[
        int | None,
        typer.Option(
            "--year",
            help=(
                "The year the user marked the work done, not the work's release year."
            ),
        ),
    ] = None,
    keywords: Annotated[
        str | None, typer.Option("--keywords", help="Filter by keywords.")
    ] = None,
    order: Annotated[
        CollectionSort | None, typer.Option("--order", help="Server-side sort order.")
    ] = None,
    agenda: Annotated[
        bool | None,
        typer.Option(
            "--agenda/--no-agenda", help="Restrict to (or exclude) agenda items."
        ),
    ] = None,
    limit: LimitOpt = None,
    all_: AllOpt = False,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """A user's collection: what they marked done, and their rating for each.

    A full collection can run past a thousand items; --all walks every one of
    them under the rate limiter, which for a 1030-item collection takes
    roughly 45 minutes.
    """
    start(fmt, verbose, log_json)
    name = resolve_user(username)
    resolved_universe = resolve_universe(universe)
    with build_client() as sc:
        items = collect(
            sc.collection(
                name,
                resolved_universe,
                action or CollectionAction.DONE,
                genre_id=genre_id,
                year_date_done=year,
                keywords=keywords,
                order=order,
                is_agenda=agenda,
                strict=strict,
            ),
            limit=limit,
            all_=all_,
            label="collection items",
        )
    emit_records(items, COLLECTION_COLUMNS, fmt=fmt, output=output)
