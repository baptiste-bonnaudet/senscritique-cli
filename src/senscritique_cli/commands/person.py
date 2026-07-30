"""People, companies and labels credited on works."""

from __future__ import annotations

from typing import Annotated

import typer
from senscritique import ContactDetails, ContactProductSort, Universe

from ..client import UniverseChoice, build_client, default_universe, universe_label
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
from ..render import WORK_COLUMNS, OutputFormat, col, emit_record, emit_records

app = typer.Typer(
    help="People, companies and labels credited on works.",
    no_args_is_help=True,
)


def _product_counts(person: ContactDetails) -> str | None:
    """``product_counts`` rendered compactly: one 'universe: count' per entry."""
    if not person.product_counts:
        return None
    parts = []
    for universe, count in person.product_counts.items():
        try:
            label = universe_label(universe)
        except ValueError:
            label = universe
        parts.append(f"{label}: {count}")
    return ", ".join(parts)


PERSON_COLUMNS = (
    col("Name", "name"),
    col("Professions", "professions"),
    col("Nationalities", "nationalities"),
    col("Born", "date_of_birth"),
    col("Born in", "place_of_birth"),
    col("Died", "date_of_death"),
    col("Died in", "place_of_death"),
    col("Works", "product_count"),
    col("By universe", _product_counts),
    col("Likes", "like_count"),
    col("Bio", "short_bio"),
    col("Url", "url"),
)


def _resolve_optional_universe(universe: UniverseChoice | None) -> Universe | None:
    """The universe to filter to, or ``None`` to keep every universe.

    A person's credits legitimately span universes, so unlike most commands
    this one never errors when no universe is given; it just does not narrow.
    """
    resolved = universe or default_universe()
    return resolved.to_library() if resolved is not None else None


@app.command()
def show(
    person: Annotated[str, typer.Argument(help="Person id or URL.")],
    fmt: FormatOpt = OutputFormat.TABLE,
    output: OutputOpt = None,
    verbose: VerboseOpt = 0,
    log_json: LogJsonOpt = False,
) -> None:
    """A person's public profile: bio, professions, nationalities and dates.

    Also covers companies, labels and studios, which SensCritique credits the
    same way as people.
    """
    start(fmt, verbose, log_json)
    with build_client() as sc:
        details = sc.contact(person)
    emit_record(details, PERSON_COLUMNS, fmt=fmt, output=output)


@app.command()
def works(
    person: Annotated[str, typer.Argument(help="Person id or URL.")],
    universe: UniverseOpt = None,
    profession: Annotated[
        str | None,
        typer.Option(
            "--profession",
            help=(
                "Filter to one credit, e.g. 'directors' or 'actors'. "
                "See 'person show' for this person's valid tags."
            ),
        ),
    ] = None,
    order: Annotated[
        ContactProductSort | None,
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
    """Works credited to a person, company, label or studio."""
    start(fmt, verbose, log_json)
    with build_client() as sc:
        results = collect(
            sc.contact_products(
                person,
                _resolve_optional_universe(universe),
                profession=profession,
                order=order,
                strict=strict,
            ),
            limit=limit,
            all_=all_,
            label="works",
        )
    emit_records(results, WORK_COLUMNS, fmt=fmt, output=output)
