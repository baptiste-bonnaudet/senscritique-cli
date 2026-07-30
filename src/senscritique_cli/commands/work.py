"""Details, reviews and shouts of one work."""

from __future__ import annotations

from typing import Annotated

import typer
from senscritique import ReviewFilter, ReviewSort, ShoutSort, WorkDetails

from ..client import build_client, universe_label
from ..options import (
    AllOpt,
    FormatOpt,
    LimitOpt,
    LogJsonOpt,
    OutputOpt,
    StrictOpt,
    VerboseOpt,
    collect,
    start,
)
from ..render import Columns, OutputFormat, col, emit_record, emit_records

app = typer.Typer(
    help="Details, reviews and shouts of one work.",
    no_args_is_help=True,
)

_WORK_HELP = "Work id or URL."


def _duration(work: WorkDetails) -> str | None:
    """``duration_seconds`` as something a human reads, e.g. '2 h 06'."""
    if work.duration_seconds is None:
        return None
    hours, seconds = divmod(work.duration_seconds, 3600)
    minutes = seconds // 60
    if hours:
        return f"{hours} h {minutes:02d}"
    return f"{minutes} min"


DETAILS_COLUMNS: Columns = (
    col("Title", "title"),
    col("Original title", "original_title"),
    col("Year", "year"),
    col("Universe", lambda work: universe_label(work.universe)),
    col("Rating", "rating"),
    col("Rating count", "rating_count"),
    col("Duration", _duration),
    col("Release date", "release_date"),
    col("Genres", "genres"),
    col("Creators", "creators"),
    col("Synopsis", "synopsis"),
    col("Seasons", "number_of_seasons"),
    col("Url", "url"),
)

REVIEW_COLUMNS: Columns = (
    col("Id", "id"),
    col("Title", "title"),
    col("Author", "author_username"),
    col("Rating", "rating"),
    col("Date", "date_created"),
    col("Url", "url"),
)

#: Same listing columns, plus the review's own text: the source (``body_raw``)
#: reads better in a terminal than the rendered HTML (``body_html``).
REVIEW_DETAIL_COLUMNS: Columns = (*REVIEW_COLUMNS, col("Body", "body_raw"))

SHOUT_COLUMNS: Columns = (
    col("Id", "id"),
    col("Author", "author_username"),
    col("Rating", "rating"),
    col("Likes", "like_count"),
    col("Date", "date_created"),
    col("Body", "body"),
    col("Url", "url"),
)


@app.command()
def details(
    work: Annotated[str, typer.Argument(help=_WORK_HELP)],
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """Everything SensCritique knows about one work."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        result = sc.work_details(work)
    emit_record(result, DETAILS_COLUMNS, fmt=fmt, output=output)


@app.command()
def reviews(
    work: Annotated[str, typer.Argument(help=_WORK_HELP)],
    review_filter: Annotated[
        ReviewFilter | None,
        typer.Option("--filter", help="Only reviews matching this filter."),
    ] = None,
    sort_by: Annotated[
        ReviewSort | None,
        typer.Option("--sort-by", help="Sort order for the listing."),
    ] = None,
    limit: LimitOpt = None,
    all_: AllOpt = False,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """Reviews written about a work."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        items = collect(
            sc.work_reviews(work, filter=review_filter, sort_by=sort_by, strict=strict),
            limit=limit,
            all_=all_,
            label="reviews",
        )
    emit_records(items, REVIEW_COLUMNS, fmt=fmt, output=output)


@app.command()
def shouts(
    work: Annotated[str, typer.Argument(help=_WORK_HELP)],
    order: Annotated[
        ShoutSort | None,
        typer.Option("--order", help="Sort order for the listing."),
    ] = None,
    limit: LimitOpt = None,
    all_: AllOpt = False,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """Shouts: short, untitled comments left on a work."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        items = collect(
            sc.work_shouts(work, order=order, strict=strict),
            limit=limit,
            all_=all_,
            label="shouts",
        )
    emit_records(items, SHOUT_COLUMNS, fmt=fmt, output=output)


@app.command()
def review(
    review: Annotated[str, typer.Argument(help="Review id or URL.")],
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """A single review, by id or URL. Shows the raw text, not the rendered HTML."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        result = sc.review(review)
    emit_record(result, REVIEW_DETAIL_COLUMNS, fmt=fmt, output=output)
