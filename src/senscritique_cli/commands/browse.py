"""Walk the catalogue by genre, release date, franchise or provider."""

from __future__ import annotations

from typing import Annotated

import typer
from senscritique import GenreSort, GroupSort, ReleaseSort, StreamingSort

from ..client import build_client, default_universe, resolve_universe
from ..options import (
    AllOpt,
    FormatOpt,
    LimitOpt,
    LogJsonOpt,
    OutputOpt,
    StrictOpt,
    UniverseArg,
    UniverseOpt,
    VerboseOpt,
    collect,
    start,
)
from ..render import WORK_COLUMNS, OutputFormat, col, emit_records

app = typer.Typer(
    help="Walk the catalogue by genre, release date, franchise or provider.",
    no_args_is_help=True,
)

GENRE_LIST_COLUMNS = (col("Id", "id"), col("Label", "label"))
PROVIDER_COLUMNS = (col("Id", "id"), col("Name", "name"))


@app.command()
def genres(
    universe: UniverseArg = None,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """List a universe's genres.

    Genre ids, never labels, are what 'browse genre' and a collection's genre
    filter expect, and ids differ from one universe to another.
    """
    start(fmt, verbose, log_json)
    with build_client() as sc:
        items = sc.genres(resolve_universe(universe), strict=strict)
    emit_records(items, GENRE_LIST_COLUMNS, fmt=fmt, output=output)


@app.command()
def genre(
    universe: UniverseArg = None,
    genre_id: Annotated[
        int | None,
        typer.Argument(
            help="A genre id from 'browse genres'. Omit for the whole universe."
        ),
    ] = None,
    order: Annotated[
        GenreSort | None,
        typer.Option(
            "--order",
            help=(
                "Server-side sort order. The per-user orders need a session "
                "and do nothing here."
            ),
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
    """Browse a universe's works, optionally narrowed to one genre.

    A universe holds six figures of works, so --all here can mean a very long,
    rate-limited walk when no genre id narrows it down.
    """
    start(fmt, verbose, log_json)
    with build_client() as sc:
        works = collect(
            sc.genre_products(
                resolve_universe(universe), genre_id, order=order, strict=strict
            ),
            limit=limit,
            all_=all_,
            label="works",
        )
    emit_records(works, WORK_COLUMNS, fmt=fmt, output=output)


@app.command()
def release(
    universe: UniverseArg = None,
    year: Annotated[
        int | None, typer.Option("--year", help="Narrow to one release year.")
    ] = None,
    sort_by: Annotated[
        ReleaseSort | None,
        typer.Option("--sort-by", help="Server-side sort order."),
    ] = None,
    limit: LimitOpt = None,
    all_: AllOpt = False,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """Browse a universe by release, most recent releases first."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        works = collect(
            sc.products_by_release(
                resolve_universe(universe), year=year, sort_by=sort_by, strict=strict
            ),
            limit=limit,
            all_=all_,
            label="works",
        )
    emit_records(works, WORK_COLUMNS, fmt=fmt, output=output)


@app.command()
def month(
    year: Annotated[int, typer.Argument(help="Release year, e.g. 2025.")],
    month: Annotated[int, typer.Argument(help="Release month, 1 to 12.")],
    universe: UniverseOpt = None,
    limit: LimitOpt = None,
    all_: AllOpt = False,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """Browse the works released in one calendar month."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        works = collect(
            sc.products_by_month(
                year, month, resolve_universe(universe), strict=strict
            ),
            limit=limit,
            all_=all_,
            label="works",
        )
    emit_records(works, WORK_COLUMNS, fmt=fmt, output=output)


@app.command()
def day(
    year: Annotated[int, typer.Argument(help="Release year, e.g. 2025.")],
    month: Annotated[int, typer.Argument(help="Release month, 1 to 12.")],
    day: Annotated[int, typer.Argument(help="Release day of the month.")],
    universe: UniverseOpt = None,
    limit: LimitOpt = None,
    all_: AllOpt = False,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """Browse the works released on one date.

    Backed by the API's misnamed 'productsByWeek' field, which really returns
    the works released on one date, not a week. Most French releases land on
    Wednesdays.
    """
    start(fmt, verbose, log_json)
    with build_client() as sc:
        works = collect(
            sc.products_by_day(
                year, month, day, resolve_universe(universe), strict=strict
            ),
            limit=limit,
            all_=all_,
            label="works",
        )
    emit_records(works, WORK_COLUMNS, fmt=fmt, output=output)


@app.command()
def franchise(
    franchise_id: Annotated[
        int,
        typer.Argument(
            help="Franchise id: the /groupe/ URL segment, also Franchise.id "
            "on work details."
        ),
    ],
    universe: UniverseOpt = None,
    order: Annotated[
        GroupSort | None,
        typer.Option(
            "--order",
            help=(
                "Server-side sort order. The per-user orders need a session "
                "and do nothing here."
            ),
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
    """List the works of a franchise, such as a film series.

    A franchise can span universes. Without --universe, works of universes
    the library does not map yet are skipped leniently.
    """
    start(fmt, verbose, log_json)
    chosen = universe or default_universe()
    library_universe = chosen.to_library() if chosen is not None else None
    with build_client() as sc:
        works = collect(
            sc.group_products(
                franchise_id, library_universe, order=order, strict=strict
            ),
            limit=limit,
            all_=all_,
            label="works",
        )
    emit_records(works, WORK_COLUMNS, fmt=fmt, output=output)


@app.command()
def providers(
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """List the streaming services SensCritique knows about.

    Provider ids feed 'browse streaming'.
    """
    start(fmt, verbose, log_json)
    with build_client() as sc:
        items = sc.providers(strict=strict)
    emit_records(items, PROVIDER_COLUMNS, fmt=fmt, output=output)


@app.command()
def streaming(
    universe: UniverseArg = None,
    provider: Annotated[
        list[int] | None,
        typer.Option("--provider", help="Provider id from 'browse providers'."),
    ] = None,
    genre_id: Annotated[
        list[int] | None,
        typer.Option("--genre", help="Genre id from 'browse genres'."),
    ] = None,
    year: Annotated[
        list[int] | None,
        typer.Option(
            "--year",
            help="Inclusive release year bounds, lowest then highest (pass twice).",
        ),
    ] = None,
    rating: Annotated[
        list[int] | None,
        typer.Option(
            "--rating",
            help="Inclusive rating bounds, lowest then highest (pass twice).",
        ),
    ] = None,
    country: Annotated[
        list[int] | None, typer.Option("--country", help="Country id.")
    ] = None,
    popular: Annotated[
        bool | None,
        typer.Option(
            "--popular/--no-popular", help="Only popular works, or exclude them."
        ),
    ] = None,
    order: Annotated[
        StreamingSort | None,
        typer.Option("--order", help="Server-side sort order."),
    ] = None,
    limit: LimitOpt = None,
    all_: AllOpt = False,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """Browse what is streaming, filtered like the site's streaming explorer."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        works = collect(
            sc.streaming_explorer(
                resolve_universe(universe),
                provider_ids=provider,
                genre_ids=genre_id,
                years=year,
                ratings=rating,
                country_ids=country,
                only_popular=popular,
                order=order,
                strict=strict,
            ),
            limit=limit,
            all_=all_,
            label="works",
        )
    emit_records(works, WORK_COLUMNS, fmt=fmt, output=output)
