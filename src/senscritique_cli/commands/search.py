"""Find works, users, lists, polls and people."""

from __future__ import annotations

from typing import Annotated

import typer
from senscritique import AutocompleteHit, Universe

from ..client import UniverseChoice, build_client, default_universe, universe_label
from ..groups import default_command_group
from ..options import (
    DEFAULT_LIMIT,
    FormatOpt,
    LogJsonOpt,
    OffsetOpt,
    OutputOpt,
    PlainLimitOpt,
    StrictOpt,
    UniverseOpt,
    VerboseOpt,
    start,
)
from ..render import WORK_COLUMNS, OutputFormat, col, emit_records

app = typer.Typer(
    help=(
        "Find works, users, lists, polls and people. A bare query searches "
        "works, so 'sc search dune' is 'sc search works dune'."
    ),
    no_args_is_help=True,
    cls=default_command_group("works"),
)

USER_COLUMNS = (
    col("Username", "username"),
    col("Display name", "display_name"),
    col("Ratings", "rating_count"),
    col("Followers", "followers_count"),
    col("Url", "url"),
)

LIST_COLUMNS = (
    col("Id", "id"),
    col("Title", "title"),
    col("Author", "author_username"),
    col("Works", "product_count"),
    col("Likes", "like_count"),
)

POLL_COLUMNS = (
    col("Id", "id"),
    col("Title", "title"),
    col("Universe", lambda hit: universe_label(hit.universe)),
    col("Url", "url"),
)

PEOPLE_COLUMNS = (
    col("Id", "id"),
    col("Name", "name"),
    col("Professions", "professions"),
    col("Url", "url"),
)


def _autocomplete_kind(hit: AutocompleteHit) -> str:
    return "work" if hit.work is not None else "person"


def _autocomplete_id(hit: AutocompleteHit) -> int | None:
    if hit.work is not None:
        return hit.work.id
    if hit.contact is not None:
        return hit.contact.id
    return None


def _autocomplete_title(hit: AutocompleteHit) -> str | None:
    if hit.work is not None:
        return hit.work.title
    if hit.contact is not None:
        return hit.contact.name
    return None


def _autocomplete_universe(hit: AutocompleteHit) -> str:
    return universe_label(hit.work.universe) if hit.work is not None else ""


def _autocomplete_url(hit: AutocompleteHit) -> str | None:
    if hit.work is not None:
        return hit.work.url
    if hit.contact is not None:
        return hit.contact.url
    return None


#: AutocompleteHit carries either work or contact, never both: the Kind column
#: says which, and the rest read whichever side is set.
AUTOCOMPLETE_COLUMNS = (
    col("Kind", _autocomplete_kind),
    col("Id", _autocomplete_id),
    col("Title", _autocomplete_title),
    col("Universe", _autocomplete_universe),
    col("Url", _autocomplete_url),
)


def _resolve_optional_universe(universe: UniverseChoice | None) -> Universe | None:
    """The universe to query, or ``None`` to search every universe.

    Unlike :func:`resolve_universe`, no universe is not a usage error here:
    ``search works`` and ``search suggest`` search across all universes by
    default.
    """
    resolved = universe or default_universe()
    return resolved.to_library() if resolved is not None else None


@app.command()
def works(
    query: Annotated[str, typer.Argument(help="What to search for.")],
    universe: UniverseOpt = None,
    limit: PlainLimitOpt = DEFAULT_LIMIT,
    offset: OffsetOpt = 0,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """Search for works, across every universe unless --universe narrows it."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        results = sc.search(
            query,
            universe=_resolve_optional_universe(universe),
            limit=limit,
            offset=offset,
            strict=strict,
        )
    emit_records(results, WORK_COLUMNS, fmt=fmt, output=output)


@app.command()
def users(
    query: Annotated[str, typer.Argument(help="What to search for.")],
    limit: PlainLimitOpt = DEFAULT_LIMIT,
    offset: OffsetOpt = 0,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """Search for users by username or display name."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        results = sc.search_users(query, limit=limit, offset=offset, strict=strict)
    emit_records(results, USER_COLUMNS, fmt=fmt, output=output)


@app.command()
def lists(
    query: Annotated[str, typer.Argument(help="What to search for.")],
    limit: PlainLimitOpt = DEFAULT_LIMIT,
    offset: OffsetOpt = 0,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """Search for lists by title."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        results = sc.search_lists(query, limit=limit, offset=offset, strict=strict)
    emit_records(results, LIST_COLUMNS, fmt=fmt, output=output)


@app.command()
def polls(
    query: Annotated[str, typer.Argument(help="What to search for.")],
    limit: PlainLimitOpt = DEFAULT_LIMIT,
    offset: OffsetOpt = 0,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """Search for polls by title."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        results = sc.search_polls(query, limit=limit, offset=offset, strict=strict)
    emit_records(results, POLL_COLUMNS, fmt=fmt, output=output)


@app.command()
def people(
    query: Annotated[str, typer.Argument(help="What to search for.")],
    limit: PlainLimitOpt = DEFAULT_LIMIT,
    offset: OffsetOpt = 0,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """Search for people: a director, actor, author, or a company such as a \
label or studio."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        results = sc.search_contacts(query, limit=limit, offset=offset, strict=strict)
    emit_records(results, PEOPLE_COLUMNS, fmt=fmt, output=output)


@app.command()
def suggest(
    keywords: Annotated[str, typer.Argument(help="Partial text to autocomplete.")],
    universe: UniverseOpt = None,
    limit: PlainLimitOpt = DEFAULT_LIMIT,
    strict: StrictOpt = False,
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """Autocomplete works and people as you type, across every universe by \
default."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        results = sc.autocomplete(
            keywords,
            universe=_resolve_optional_universe(universe),
            limit=limit,
            strict=strict,
        )
    emit_records(results, AUTOCOMPLETE_COLUMNS, fmt=fmt, output=output)
