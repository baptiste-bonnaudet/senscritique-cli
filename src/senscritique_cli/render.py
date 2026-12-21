"""The four output formats.

``table`` is the default and the only one whose *rendering* adapts to context:
a Rich table when stdout is a terminal, plain tab-separated columns otherwise.
The data never changes shape based on invisible context, so a command written
interactively behaves identically in a pipeline.

``json``/``ndjson`` dump the Pydantic model faithfully: nesting intact,
snake_case, nothing dropped or renamed. ``csv`` flattens that same dump with
dotted keys (``stats.rating``), joins simple lists with ``|`` and omits deeply
nested collections such as a work's cast.

Each command group supplies its own curated column set: a sequence of
:class:`Column`, built with :func:`col`, chosen for readability rather than
completeness.
"""

from __future__ import annotations

import csv
import datetime
import json
import re
import sys
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import IO, Any, Final

from pydantic import BaseModel
from rich.console import Console
from rich.table import Table
from rich.text import Text

from .client import universe_label

LIST_SEPARATOR: Final = "|"

CSV_HELP: Final = (
    "csv flattens nested fields with dotted keys and omits deeply nested "
    "collections such as cast."
)


class OutputFormat(StrEnum):
    """The shape written to stdout (or to ``-o``)."""

    TABLE = "table"
    JSON = "json"
    NDJSON = "ndjson"
    CSV = "csv"


@dataclass(frozen=True)
class Column:
    """One curated table column: a header and how to read it off a record."""

    header: str
    get: Callable[[Any], object]


Columns = Sequence[Column]


def col(header: str, source: str | Callable[[Any], object]) -> Column:
    """A column reading a dotted attribute path, or a callable of the record.

    ``col("Title", "work.title")`` tolerates a ``None`` anywhere along the path.
    """
    if callable(source):
        return Column(header, source)

    path = source.split(".")

    def read(record: Any) -> object:
        value: Any = record
        for part in path:
            if value is None:
                return None
            value = getattr(value, part, None)
        return value

    return Column(header, read)


def nested(columns: Columns, path: str) -> tuple[Column, ...]:
    """The same columns, read through a sub-object.

    A listing that wraps a work rather than being one, such as a list item or
    a top chart entry, reuses the curated set with
    ``nested(WORK_COLUMNS, "work")`` instead of restating it, so the two never
    drift apart.
    """
    reach = col("", path).get

    def rebind(column: Column) -> Column:
        def read(record: Any, column: Column = column) -> object:
            inner = reach(record)
            return None if inner is None else column.get(inner)

        return Column(column.header, read)

    return tuple(rebind(column) for column in columns)


#: Works appear in most listings; the French title and the original title are
#: separate columns rather than collapsed via the library's ``display_title``.
WORK_COLUMNS: Final[Columns] = (
    col("Id", "id"),
    col("Title", "title"),
    col("Original title", "original_title"),
    col("Year", "year"),
    col("Rating", "rating"),
    col("Universe", lambda work: universe_label(work.universe)),
)


def text(value: object) -> str:
    """A value as a table cell or a CSV field."""
    match value:
        case None:
            return ""
        case bool():
            return "true" if value else "false"
        case float():
            return f"{value:g}"
        case datetime.datetime() | datetime.date():
            return value.isoformat()
        case StrEnum():
            return value.value
        case list() | tuple():
            return ", ".join(text(item) for item in value)
        case _:
            return str(value)


def flatten(data: Mapping[str, Any], prefix: str = "") -> dict[str, str]:
    """A model dump as flat dotted keys, ready for a CSV row."""
    flat: dict[str, str] = {}
    for key, value in data.items():
        name = f"{prefix}{key}"
        if isinstance(value, Mapping):
            flat.update(flatten(value, f"{name}."))
        elif isinstance(value, list | tuple):
            if any(isinstance(item, Mapping | list | tuple) for item in value):
                continue  # deeply nested collections are omitted
            flat[name] = LIST_SEPARATOR.join(text(item) for item in value)
        else:
            flat[name] = text(value)
    return flat


def emit_records(
    records: Sequence[BaseModel],
    columns: Columns,
    *,
    fmt: OutputFormat = OutputFormat.TABLE,
    output: Path | None = None,
) -> None:
    """Write a listing in ``fmt``, one row per record."""
    with _destination(output) as (stream, tty):
        match fmt:
            case OutputFormat.TABLE:
                _write_table(stream, tty, columns, records)
            case OutputFormat.JSON:
                _write_json(stream, [_dump(record) for record in records])
            case OutputFormat.NDJSON:
                _write_ndjson(stream, (_dump(record) for record in records))
            case OutputFormat.CSV:
                _write_csv(stream, [_dump(record) for record in records])


def emit_record(
    record: BaseModel,
    columns: Columns,
    *,
    fmt: OutputFormat = OutputFormat.TABLE,
    output: Path | None = None,
) -> None:
    """Write a single record: a field/value table, or one JSON object."""
    with _destination(output) as (stream, tty):
        match fmt:
            case OutputFormat.TABLE:
                _write_detail(stream, tty, columns, record)
            case OutputFormat.JSON:
                _write_json(stream, _dump(record))
            case OutputFormat.NDJSON:
                _write_ndjson(stream, [_dump(record)])
            case OutputFormat.CSV:
                _write_csv(stream, [_dump(record)])


def _dump(record: BaseModel) -> dict[str, Any]:
    return record.model_dump(mode="json")


def _is_tty(stream: IO[str]) -> bool:
    return stream.isatty()


@contextmanager
def _destination(output: Path | None) -> Iterator[tuple[IO[str], bool]]:
    """The stream to write to, and whether it deserves Rich rendering."""
    if output is None:
        yield sys.stdout, _is_tty(sys.stdout)
        return
    with output.open("w", encoding="utf-8", newline="") as handle:
        yield handle, False


def _console(stream: IO[str]) -> Console:
    return Console(file=stream, highlight=False, soft_wrap=False)


# Remote text is user-authored, so terminal control codes are never passed on.
_CONTROL: Final = re.compile(r"[\x00-\x1f\x7f-\x9f]")


def _plain(value: str) -> str:
    return _CONTROL.sub(" ", value)


def _cell(value: object) -> Text:
    return Text(_plain(text(value)))


def _write_table(
    stream: IO[str], tty: bool, columns: Columns, records: Sequence[BaseModel]
) -> None:
    if not tty:
        rows = [[_plain(text(column.get(r))) for column in columns] for r in records]
        for row in [[column.header for column in columns], *rows]:
            stream.write("\t".join(row) + "\n")
        return

    table = Table(header_style="bold", show_edge=False, pad_edge=False)
    for column in columns:
        table.add_column(column.header, overflow="ellipsis", no_wrap=True)
    for record in records:
        table.add_row(*(_cell(column.get(record)) for column in columns))
    _console(stream).print(table)


def _write_detail(
    stream: IO[str], tty: bool, columns: Columns, record: BaseModel
) -> None:
    if not tty:
        for column in columns:
            stream.write(f"{column.header}\t{_plain(text(column.get(record)))}\n")
        return

    table = Table(show_header=False, show_edge=False, pad_edge=False, box=None)
    table.add_column(style="bold", no_wrap=True)
    table.add_column(overflow="fold")
    for column in columns:
        table.add_row(column.header, _cell(column.get(record)))
    _console(stream).print(table)


def _write_json(stream: IO[str], payload: object) -> None:
    stream.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def _write_ndjson(stream: IO[str], payloads: Any) -> None:
    for payload in payloads:
        stream.write(json.dumps(payload, ensure_ascii=False) + "\n")


def _write_csv(stream: IO[str], payloads: Sequence[Mapping[str, Any]]) -> None:
    rows = [flatten(payload) for payload in payloads]
    fields: dict[str, None] = {}
    for row in rows:
        fields.update(dict.fromkeys(row))
    writer = csv.DictWriter(
        stream, fieldnames=list(fields), lineterminator="\n", restval=""
    )
    writer.writeheader()
    writer.writerows(rows)
