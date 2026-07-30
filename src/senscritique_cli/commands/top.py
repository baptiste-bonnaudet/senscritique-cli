"""SensCritique's own rankings."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Final

import typer

from ..client import build_client, resolve_universe
from ..options import (
    DEFAULT_LIMIT,
    FormatOpt,
    LogJsonOpt,
    OffsetOpt,
    OutputOpt,
    PlainLimitOpt,
    StrictOpt,
    UniverseArg,
    VerboseOpt,
    start,
)
from ..render import (
    WORK_COLUMNS,
    Columns,
    OutputFormat,
    col,
    emit_record,
    emit_records,
    nested,
)

app = typer.Typer(
    help="SensCritique's own rankings.",
    no_args_is_help=True,
)


class TopSubtype(StrEnum):
    """A top chart flavor, spelled the CLI's way rather than the API's.

    The library takes the API's raw ``TopSubtype`` string and does not expose
    an enum of its own, so the CLI keeps its own kebab-case spelling here and
    translates it at the boundary.
    """

    TOP_111 = "top-111"
    TOP_111_ANIME = "top-111-anime"
    TOP_100_OF_TOP_10 = "top-100-of-top-10"

    def to_library(self) -> str:
        return _TO_LIBRARY[self]


_TO_LIBRARY: Final[dict[TopSubtype, str]] = {
    TopSubtype.TOP_111: "TOP_111",
    TopSubtype.TOP_111_ANIME: "TOP_111_ANIME",
    TopSubtype.TOP_100_OF_TOP_10: "TOP_100_OUT_OF_TOP_10",
}

#: A ``TopChartEntry`` nests its work rather than being one, hence ``nested``.
CHART_COLUMNS: Columns = (col("#", "position"), *nested(WORK_COLUMNS, "work"))

LIST_COLUMNS: Columns = (
    col("Label", "label"),
    col("Author", "author_username"),
    col("Description", "description"),
    col("Works", "product_count"),
    col("Url", "url"),
)


@app.command()
def chart(
    universe: UniverseArg = None,
    subtype: Annotated[
        TopSubtype, typer.Option("--subtype", help="Which top chart to fetch.")
    ] = TopSubtype.TOP_111,
    limit: PlainLimitOpt = DEFAULT_LIMIT,
    offset: OffsetOpt = 0,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """SensCritique's own top chart for a universe, such as the Top 111."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        entries = sc.topchart(
            resolve_universe(universe),
            subtype.to_library(),
            limit=limit,
            offset=offset,
            strict=strict,
        )
    emit_records(entries, CHART_COLUMNS, fmt=fmt, output=output)


@app.command()
def ten(
    universe: UniverseArg = None,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """The Top 100 of Top 10s list itself, not its entries: see list items <id>."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        summary = sc.top10_list(resolve_universe(universe))
    emit_record(summary, LIST_COLUMNS, fmt=fmt, output=output)
