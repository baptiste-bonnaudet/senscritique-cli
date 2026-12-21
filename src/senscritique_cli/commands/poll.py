"""SensCritique polls and their ranked works."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Final

import typer

from ..client import build_client, default_universe
from ..options import (
    DEFAULT_LIMIT,
    AllOpt,
    FormatOpt,
    LimitOpt,
    LogJsonOpt,
    OffsetOpt,
    OutputOpt,
    PlainLimitOpt,
    StrictOpt,
    UniverseOpt,
    VerboseOpt,
    collect,
    start,
)
from ..render import WORK_COLUMNS, OutputFormat, col, emit_record, emit_records

app = typer.Typer(
    help="SensCritique polls and their ranked works.",
    no_args_is_help=True,
)

#: Shared by poll show, poll browse and poll top: all three render a
#: PollSummary. universe_id is the API's raw numeric universe id, with no
#: label to translate it to, so it is left out of the curated columns.
POLL_COLUMNS: Final = (
    col("Id", "id"),
    col("Label", "label"),
    col("Description", "description"),
    col("Answers", "answers_count"),
    col("Participants", "participation_count"),
    col("Url", "url"),
)


class PollSortBy(StrEnum):
    """How to order a poll browse, mirroring the API's raw ``PollSortBy``."""

    ALL = "ALL"
    NEW = "NEW"
    COMPLETE = "COMPLETE"
    INCOMPLETE = "INCOMPLETE"
    NOT_STARTED = "NOT_STARTED"


@app.command()
def show(
    id_or_url: Annotated[str, typer.Argument(help="Poll id or URL.")],
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """A poll's label, description, answers and participants."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        result = sc.poll(id_or_url)
    emit_record(result, POLL_COLUMNS, fmt=fmt, output=output)


@app.command()
def works(
    id_or_url: Annotated[str, typer.Argument(help="Poll id or URL.")],
    limit: LimitOpt = None,
    all_: AllOpt = False,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """The works ranked in a poll, in order."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        results = collect(
            sc.poll_works(id_or_url, strict=strict),
            limit=limit,
            all_=all_,
            label="works",
        )
    emit_records(results, WORK_COLUMNS, fmt=fmt, output=output)


@app.command()
def browse(
    universe: UniverseOpt = None,
    sort_by: Annotated[
        PollSortBy | None,
        typer.Option(
            "--sort-by",
            help=(
                "How to order the polls. COMPLETE, INCOMPLETE and NOT_STARTED "
                "are meaningless without authentication."
            ),
        ),
    ] = None,
    limit: PlainLimitOpt = DEFAULT_LIMIT,
    offset: OffsetOpt = 0,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """Browse polls, across every universe unless one is given."""
    start(fmt, verbose, log_json)
    resolved = universe or default_universe()
    lib_universe = resolved.to_library() if resolved is not None else None
    with build_client() as sc:
        results = sc.polls(
            lib_universe,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            strict=strict,
        )
    emit_records(results, POLL_COLUMNS, fmt=fmt, output=output)


@app.command()
def top(
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """The polls SensCritique is currently featuring."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        results = sc.top_polls(strict=strict)
    emit_records(results, POLL_COLUMNS, fmt=fmt, output=output)
