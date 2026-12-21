"""User-curated lists of works."""

from __future__ import annotations

from typing import Annotated

import typer

from ..client import build_client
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
    help="User-curated lists of works.",
    no_args_is_help=True,
)

LIST_ID_HELP = "List id or URL."

LIST_COLUMNS: Columns = (
    col("Label", "label"),
    col("Author", "author_username"),
    col("Description", "description"),
    col("Works", "product_count"),
    col("Official", "is_official"),
    col("Ordered", "is_ordered"),
    col("Created", "date_created"),
    col("Last updated", "date_last_update"),
    col("Url", "url"),
)

#: A ``ListItem`` nests its work rather than being one, hence ``nested``.
LIST_ITEM_COLUMNS: Columns = (
    col("#", "position"),
    *nested(WORK_COLUMNS, "work"),
    col("Annotation", "annotation"),
)


@app.command()
def show(
    list_id: Annotated[str, typer.Argument(help=LIST_ID_HELP)],
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """Details about a list: its label, author, description and size."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        summary = sc.list_details(list_id)
    emit_record(summary, LIST_COLUMNS, fmt=fmt, output=output)


@app.command()
def items(
    list_id: Annotated[str, typer.Argument(help=LIST_ID_HELP)],
    limit: LimitOpt = None,
    all_: AllOpt = False,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """The works on a list, in order, with each curator's annotation."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        rows = collect(
            sc.list_items(list_id, strict=strict),
            limit=limit,
            all_=all_,
            label="list items",
        )
    emit_records(rows, LIST_ITEM_COLUMNS, fmt=fmt, output=output)
