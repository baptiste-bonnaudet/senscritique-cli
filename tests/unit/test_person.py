"""Tests for the ``person`` command group."""

from __future__ import annotations

import datetime
from collections.abc import Callable

from senscritique import ContactDetails, ContactProductSort, Universe, WorkSummary
from senscritique.errors import ParseError
from typer.testing import Result

from senscritique_cli.errors import ExitCode
from tests.unit.conftest import FakeSensCritique


def person(**overrides: object) -> ContactDetails:
    fields: dict[str, object] = {
        "id": 976,
        "name": "David Lynch",
        "url": "https://www.senscritique.com/contact/David_Lynch/976",
        "professions": ("directors", "actors"),
        "nationalities": ("Américaine",),
        "date_of_birth": datetime.date(1946, 1, 20),
        "date_of_death": datetime.date(2025, 1, 15),
        "place_of_birth": "Missoula, Montana",
        "place_of_death": "Los Angeles, Californie",
        "like_count": 42,
        "product_count": 60,
        "product_counts": {"movie": 45, "tvShow": 15},
        "short_bio": "Réalisateur et artiste américain.",
    }
    return ContactDetails(**{**fields, **overrides})  # type: ignore[arg-type]


def work(**overrides: object) -> WorkSummary:
    fields: dict[str, object] = {
        "id": 451178,
        "title": "L'Aurore",
        "original_title": "Sunrise",
        "year": 1927,
        "rating": 8.1,
        "universe": Universe.MOVIE,
    }
    return WorkSummary(**{**fields, **overrides})  # type: ignore[arg-type]


# -- person show --------------------------------------------------------


def test_show_renders_as_a_field_value_table(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: object
) -> None:
    fake.returns["contact"] = person()

    result = invoke("person", "show", "976")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_show_renders_with_rich_on_a_terminal(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: object,
    tty: None,
) -> None:
    fake.returns["contact"] = person()

    result = invoke("person", "show", "976")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_show_json_is_the_model_dumped_faithfully(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: object
) -> None:
    fake.returns["contact"] = person()

    result = invoke("person", "show", "976", "-f", "json")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_show_passes_the_id_or_url_straight_through(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["contact"] = person()

    invoke("person", "show", "https://www.senscritique.com/contact/David_Lynch/976")

    assert fake.call("contact").args[0] == (
        "https://www.senscritique.com/contact/David_Lynch/976"
    )


def test_show_never_mentions_the_library_word_contact_in_help(
    invoke: Callable[..., Result],
) -> None:
    result = invoke("person", "show", "--help")

    assert "contact" not in result.stdout.lower()


def test_show_unknown_id_is_not_found(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["contact"] = ParseError(
        "no contact in response for id 1 (unknown id?)"
    )

    result = invoke("person", "show", "1")

    assert result.exit_code == ExitCode.NOT_FOUND
    assert "not found" in result.stderr.lower()


# -- person works --------------------------------------------------------


def test_works_renders_the_shared_work_columns(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: object
) -> None:
    fake.returns["contact_products"] = [work()]

    result = invoke("person", "works", "976")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_works_csv_flattens_the_work(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: object
) -> None:
    fake.returns["contact_products"] = [work()]

    result = invoke("person", "works", "976", "-f", "csv")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_works_passes_id_universe_profession_and_order(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["contact_products"] = [work()]

    invoke(
        "person",
        "works",
        "976",
        "--universe",
        "tv-show",
        "--profession",
        "directors",
        "--order",
        "RATING_DESC",
    )

    call = fake.call("contact_products")
    assert call.args[0] == "976"
    assert call.args[1] is Universe.TV_SHOW
    assert call.kwargs["profession"] == "directors"
    assert call.kwargs["order"] == ContactProductSort.RATING_DESC


def test_works_universe_defaults_to_none_not_an_error(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["contact_products"] = [work()]

    result = invoke("person", "works", "976")

    assert result.exit_code == 0
    assert fake.call("contact_products").args[1] is None


def test_works_strict_is_passed_through(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["contact_products"] = [work()]

    invoke("person", "works", "976", "--strict")

    assert fake.call("contact_products").kwargs["strict"] is True


def test_works_limit_stops_early(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["contact_products"] = [work(id=n) for n in range(5)]

    result = invoke("person", "works", "976", "--limit", "2", "-f", "ndjson")

    assert result.exit_code == 0
    assert len(result.stdout.splitlines()) == 2


def test_works_all_fetches_everything(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["contact_products"] = [work(id=n) for n in range(50)]

    result = invoke("person", "works", "976", "--all", "-f", "ndjson")

    assert result.exit_code == 0
    assert len(result.stdout.splitlines()) == 50


def test_works_unknown_id_is_not_found(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["contact_products"] = ParseError(
        "no contact in response for id 1 (unknown id?)"
    )

    result = invoke("person", "works", "1")

    assert result.exit_code == ExitCode.NOT_FOUND
