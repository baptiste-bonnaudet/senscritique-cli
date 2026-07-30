"""The flags every command shares, and the stderr progress helper.

Commands declare the shared flags by annotating their parameters with the
aliases below, then call :func:`start` first thing so that logging and error
rendering match what the user asked for.

stdout carries data and nothing else: notices, progress and errors all go to
stderr, and the progress bar only appears when stderr is a terminal and logs
are off, so the two never fight over it.
"""

from __future__ import annotations

import sys
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated, Final

import typer
from rich.console import Console
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn

from .client import UniverseChoice
from .errors import set_json_errors
from .logger import configure_logging, logs_enabled, skipped_count
from .render import CSV_HELP, OutputFormat

#: Paginated commands stay cheap by default; --limit and --all cost requests.
DEFAULT_LIMIT: Final = 20

#: What the library does per request, used for the --all estimate.
PAGE_SIZE: Final = 30
SECONDS_PER_PAGE: Final = 2.5

FormatOpt = Annotated[
    OutputFormat,
    typer.Option("--format", "-f", help=f"Output format. {CSV_HELP}"),
]
OutputOpt = Annotated[
    Path | None,
    typer.Option(
        "--output",
        "-o",
        help="Write to this file instead of stdout.",
        dir_okay=False,
        writable=True,
    ),
]
LimitOpt = Annotated[
    int | None,
    typer.Option("--limit", min=1, help=f"How many items to fetch [{DEFAULT_LIMIT}]."),
]
#: For the commands the library does not paginate: they take a plain limit and
#: offset, so they get a real default here and never an --all.
PlainLimitOpt = Annotated[
    int, typer.Option("--limit", min=1, help="How many items to fetch.")
]
OffsetOpt = Annotated[
    int, typer.Option("--offset", min=0, help="How many items to skip first.")
]
AllOpt = Annotated[
    bool,
    typer.Option("--all", help="Fetch every item. Slow: the API is rate limited."),
]
StrictOpt = Annotated[
    bool,
    typer.Option("--strict", help="Exit 6 instead of skipping a malformed item."),
]
VerboseOpt = Annotated[
    int,
    typer.Option(
        "--verbose",
        "-v",
        count=True,
        help="Show the library's logs on stderr: -v for INFO, -vv for DEBUG.",
    ),
]
LogJsonOpt = Annotated[
    bool,
    typer.Option("--log-json", help="Emit the library's JSON log records on stderr."),
]

_UNIVERSE_HELP: Final = "movie, tv-show or book [$SENSCRITIQUE_UNIVERSE, else movie]"

UniverseArg = Annotated[UniverseChoice | None, typer.Argument(help=_UNIVERSE_HELP)]
UniverseOpt = Annotated[
    UniverseChoice | None, typer.Option("--universe", "-u", help=_UNIVERSE_HELP)
]


def start(
    fmt: OutputFormat = OutputFormat.TABLE,
    verbose: int = 0,
    log_json: bool = False,
) -> None:
    """Wire up logging and error rendering. Every command calls this first."""
    set_json_errors(fmt is OutputFormat.JSON)
    configure_logging(verbose, log_json)


def note(message: str) -> None:
    """A short human line on stderr, never on stdout."""
    print(message, file=sys.stderr)


def report_skips() -> None:
    """Tell the user how many malformed items the library skipped."""
    skipped = skipped_count()
    if skipped:
        plural = "s" if skipped > 1 else ""
        note(f"{skipped} malformed item{plural} skipped (--strict to fail instead).")


def _progress_visible() -> bool:
    return sys.stderr.isatty() and not logs_enabled()


@contextmanager
def progress(description: str, total: int | None = None) -> Iterator[Progress | None]:
    """A stderr progress bar, or nothing when stderr is not a terminal."""
    if not _progress_visible():
        yield None
        return
    columns = [
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn() if total else TextColumn("{task.completed} items"),
    ]
    with Progress(*columns, console=Console(file=sys.stderr), transient=True) as bar:
        bar.add_task(description, total=total)
        yield bar


def collect[T](
    items: Iterable[T],
    *,
    limit: int | None = None,
    all_: bool = False,
    label: str = "items",
) -> list[T]:
    """Materialise a paginated listing, with progress on stderr.

    ``--all`` is its own confirmation: it prints what it is about to do and
    then walks the whole listing. Otherwise at most ``--limit`` items are
    pulled, so an interactive command never triggers a long rate-limited run.
    """
    ceiling = None if all_ else (limit or DEFAULT_LIMIT)
    if all_:
        note(
            f"Fetching all {label}: the API allows about {PAGE_SIZE} every "
            f"{SECONDS_PER_PAGE:g} s, so this can take a while."
        )

    collected: list[T] = []
    with progress(f"Fetching {label}", total=ceiling) as bar:
        for item in items:
            collected.append(item)
            if bar is not None:
                bar.advance(bar.task_ids[0])
            if ceiling is not None and len(collected) >= ceiling:
                break
    return collected
