"""Tests for the ``browse`` command group."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from senscritique import Genre, StreamingProvider, Universe, WorkSummary
from senscritique.errors import ParseError
from syrupy.assertion import SnapshotAssertion
from typer.testing import Result

from tests.unit.conftest import FakeSensCritique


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


def genre_model(**overrides: object) -> Genre:
    fields: dict[str, object] = {"id": 2, "label": "Drama"}
    return Genre(**{**fields, **overrides})  # type: ignore[arg-type]


def provider(**overrides: object) -> StreamingProvider:
    fields: dict[str, object] = {"id": 8, "name": "Netflix"}
    return StreamingProvider(**{**fields, **overrides})  # type: ignore[arg-type]


# -- browse genres ------------------------------------------------------------


def test_genres_render_as_a_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["genres"] = [genre_model()]

    result = invoke("browse", "genres", "movie")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_genres_json_is_the_model_dumped_faithfully(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["genres"] = [genre_model()]

    result = invoke("browse", "genres", "movie", "-f", "json")

    assert result.exit_code == 0
    payload: dict[str, Any] = json.loads(result.stdout)
    assert payload == snapshot


def test_genres_passes_universe_and_strict(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["genres"] = [genre_model()]

    invoke("browse", "genres", "tv-show", "--strict")

    call = fake.call("genres")
    assert call.args[0] is Universe.TV_SHOW
    assert call.kwargs["strict"] is True


def test_genres_without_a_universe_falls_back_to_movie(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["genres"] = [Genre(id=1, label="Drame")]

    result = invoke("browse", "genres")

    assert result.exit_code == 0
    assert fake.call("genres").args[0] is Universe.MOVIE


# -- browse genre ---------------------------------------------------------------


def test_genre_renders_as_a_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["genre_products"] = [work()]

    result = invoke("browse", "genre", "movie", "2")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_genre_renders_with_rich_on_a_terminal(
    tty: None,
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["genre_products"] = [work()]

    result = invoke("browse", "genre", "movie", "2")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_genre_csv_output(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["genre_products"] = [work()]

    result = invoke("browse", "genre", "movie", "2", "-f", "csv")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_genre_id_is_optional_and_browses_the_whole_universe(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["genre_products"] = [work()]

    invoke("browse", "genre", "movie")

    call = fake.call("genre_products")
    assert call.args[0] is Universe.MOVIE
    assert call.args[1] is None


def test_genre_passes_id_order_and_strict(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["genre_products"] = [work()]

    invoke("browse", "genre", "movie", "2", "--order", "RATING_DESC", "--strict")

    call = fake.call("genre_products")
    assert call.args[1] == 2
    assert call.kwargs["order"] == "RATING_DESC"
    assert call.kwargs["strict"] is True


def test_genre_limit_stops_early(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["genre_products"] = [work(id=n) for n in range(1, 51)]

    result = invoke("browse", "genre", "movie", "--limit", "2")

    assert result.exit_code == 0
    assert len(result.stdout.splitlines()) == 3  # header + 2 rows


def test_genre_all_fetches_everything(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["genre_products"] = [work(id=n) for n in range(1, 51)]

    result = invoke("browse", "genre", "movie", "--all")

    assert result.exit_code == 0
    assert len(result.stdout.splitlines()) == 51  # header + 50 rows


def test_genre_unknown_id_exits_not_found(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["genre_products"] = ParseError(
        "no product in response for id 1 (unknown id?)"
    )

    result = invoke("browse", "genre", "movie", "999999999")

    assert result.exit_code == 3
    assert "senscritique:" in result.stderr


# -- browse release ---------------------------------------------------------------


def test_release_renders_as_a_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["products_by_release"] = [work()]

    result = invoke("browse", "release", "movie")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_release_passes_year_and_sort_by(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["products_by_release"] = [work()]

    invoke("browse", "release", "movie", "--year", "2024", "--sort-by", "RATING")

    call = fake.call("products_by_release")
    assert call.args[0] is Universe.MOVIE
    assert call.kwargs["year"] == 2024
    assert call.kwargs["sort_by"] == "RATING"


def test_release_limit_stops_early(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["products_by_release"] = [work(id=n) for n in range(1, 51)]

    result = invoke("browse", "release", "movie", "--limit", "3")

    assert result.exit_code == 0
    assert len(result.stdout.splitlines()) == 4  # header + 3 rows


# -- browse month ---------------------------------------------------------------


def test_month_renders_as_a_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["products_by_month"] = [work()]

    result = invoke("browse", "month", "2024", "6", "--universe", "movie")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_month_without_a_universe_falls_back_to_movie(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["products_by_month"] = [work()]

    result = invoke("browse", "month", "2024", "6")

    assert result.exit_code == 0
    assert fake.call("products_by_month").args[2] is Universe.MOVIE


def test_month_universe_option_overrides_the_default(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["products_by_month"] = [work()]

    invoke("browse", "month", "2024", "6", "--universe", "book")

    call = fake.call("products_by_month")
    assert call.args == (2024, 6, Universe.BOOK)


def test_month_falls_back_to_the_environment_universe(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    monkeypatch: Any,
) -> None:
    monkeypatch.setenv("SENSCRITIQUE_UNIVERSE", "tv-show")
    fake.returns["products_by_month"] = [work()]

    invoke("browse", "month", "2024", "6")

    call = fake.call("products_by_month")
    assert call.args == (2024, 6, Universe.TV_SHOW)


def test_month_all_fetches_everything(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["products_by_month"] = [work(id=n) for n in range(1, 51)]

    result = invoke("browse", "month", "2024", "6", "--universe", "movie", "--all")

    assert result.exit_code == 0
    assert len(result.stdout.splitlines()) == 51  # header + 50 rows


# -- browse day ---------------------------------------------------------------


def test_day_renders_as_a_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["products_by_day"] = [work()]

    result = invoke("browse", "day", "2025", "6", "4", "--universe", "movie")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_day_without_a_universe_falls_back_to_movie(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["products_by_day"] = [work()]

    result = invoke("browse", "day", "2025", "6", "4")

    assert result.exit_code == 0
    assert fake.call("products_by_day").args[3] is Universe.MOVIE


def test_day_passes_year_month_day_and_universe(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["products_by_day"] = [work()]

    invoke("browse", "day", "2025", "6", "4", "--universe", "tv-show")

    call = fake.call("products_by_day")
    assert call.args == (2025, 6, 4, Universe.TV_SHOW)


def test_day_limit_stops_early(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["products_by_day"] = [work(id=n) for n in range(1, 51)]

    result = invoke(
        "browse", "day", "2025", "6", "4", "--universe", "movie", "--limit", "1"
    )

    assert result.exit_code == 0
    assert len(result.stdout.splitlines()) == 2  # header + 1 row


# -- browse franchise ---------------------------------------------------------------


def test_franchise_renders_as_a_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["group_products"] = [work()]

    result = invoke("browse", "franchise", "12345")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_franchise_universe_is_optional_and_defaults_to_none(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["group_products"] = [work()]

    invoke("browse", "franchise", "12345")

    call = fake.call("group_products")
    assert call.args == (12345, None)


def test_franchise_passes_the_universe_and_order_when_given(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["group_products"] = [work()]

    invoke(
        "browse",
        "franchise",
        "12345",
        "--universe",
        "movie",
        "--order",
        "TITLE_ASC",
    )

    call = fake.call("group_products")
    assert call.args == (12345, Universe.MOVIE)
    assert call.kwargs["order"] == "TITLE_ASC"


def test_franchise_falls_back_to_the_environment_universe(
    invoke: Callable[..., Result], fake: FakeSensCritique, monkeypatch: Any
) -> None:
    monkeypatch.setenv("SENSCRITIQUE_UNIVERSE", "book")
    fake.returns["group_products"] = [work()]

    invoke("browse", "franchise", "12345")

    call = fake.call("group_products")
    assert call.args == (12345, Universe.BOOK)


def test_franchise_all_fetches_everything(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["group_products"] = [work(id=n) for n in range(1, 51)]

    result = invoke("browse", "franchise", "12345", "--all")

    assert result.exit_code == 0
    assert len(result.stdout.splitlines()) == 51  # header + 50 rows


# -- browse providers ---------------------------------------------------------------


def test_providers_render_as_a_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["providers"] = [provider()]

    result = invoke("browse", "providers")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_providers_json_is_the_model_dumped_faithfully(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["providers"] = [provider()]

    result = invoke("browse", "providers", "-f", "json")

    assert result.exit_code == 0
    payload: dict[str, Any] = json.loads(result.stdout)
    assert payload == snapshot


def test_providers_passes_strict(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["providers"] = [provider()]

    invoke("browse", "providers", "--strict")

    assert fake.call("providers").kwargs["strict"] is True


# -- browse streaming ---------------------------------------------------------------


def test_streaming_renders_as_a_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["streaming_explorer"] = [work()]

    result = invoke("browse", "streaming", "movie")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_streaming_passes_the_repeatable_filters(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["streaming_explorer"] = [work()]

    invoke(
        "browse",
        "streaming",
        "movie",
        "--provider",
        "8",
        "--provider",
        "119",
        "--genre",
        "2",
        "--year",
        "2020",
        "--year",
        "2024",
        "--rating",
        "5",
        "--rating",
        "10",
        "--country",
        "1",
        "--popular",
        "--order",
        "RATING_DESC",
    )

    call = fake.call("streaming_explorer")
    assert call.args[0] is Universe.MOVIE
    assert call.kwargs["provider_ids"] == [8, 119]
    assert call.kwargs["genre_ids"] == [2]
    assert call.kwargs["years"] == [2020, 2024]
    assert call.kwargs["ratings"] == [5, 10]
    assert call.kwargs["country_ids"] == [1]
    assert call.kwargs["only_popular"] is True
    assert call.kwargs["order"] == "RATING_DESC"


def test_streaming_no_popular_flag(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["streaming_explorer"] = [work()]

    invoke("browse", "streaming", "movie", "--no-popular")

    assert fake.call("streaming_explorer").kwargs["only_popular"] is False


def test_streaming_without_filters_leaves_them_none(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["streaming_explorer"] = [work()]

    invoke("browse", "streaming", "movie")

    call = fake.call("streaming_explorer")
    assert call.kwargs["provider_ids"] is None
    assert call.kwargs["genre_ids"] is None
    assert call.kwargs["years"] is None
    assert call.kwargs["ratings"] is None
    assert call.kwargs["country_ids"] is None
    assert call.kwargs["only_popular"] is None


def test_streaming_limit_stops_early(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["streaming_explorer"] = [work(id=n) for n in range(1, 51)]

    result = invoke("browse", "streaming", "movie", "--limit", "5")

    assert result.exit_code == 0
    assert len(result.stdout.splitlines()) == 6  # header + 5 rows


def test_streaming_all_fetches_everything(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["streaming_explorer"] = [work(id=n) for n in range(1, 51)]

    result = invoke("browse", "streaming", "movie", "--all")

    assert result.exit_code == 0
    assert len(result.stdout.splitlines()) == 51  # header + 50 rows
