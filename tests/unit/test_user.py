"""Tests for the ``user`` command group: profile and collection."""

from __future__ import annotations

import datetime
from collections.abc import Callable

import pytest
from senscritique import Universe
from senscritique.errors import UserNotFoundError
from senscritique.models import (
    CollectionAction,
    CollectionSort,
    UserCollectionItem,
    UserProfile,
    UserStats,
    WorkSummary,
)
from syrupy.assertion import SnapshotAssertion
from typer.testing import Result

from tests.unit.conftest import FakeSensCritique


def profile(**overrides: object) -> UserProfile:
    fields: dict[str, object] = {
        "id": 42,
        "username": "bbo8",
        "display_name": "Baptiste",
        "url": "https://www.senscritique.com/bbo8",
        "date_created": datetime.datetime(2010, 3, 1, tzinfo=datetime.UTC),
        "stats": UserStats(
            collection_count=1030,
            follower_count=12,
            list_count=3,
            rating_count=900,
            review_count=15,
        ),
        "rating_counts": {"movie": 800, "book": 100},
        "wish_counts": {"movie": 20},
    }
    return UserProfile(**{**fields, **overrides})  # type: ignore[arg-type]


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


def collection_item(**overrides: object) -> UserCollectionItem:
    fields: dict[str, object] = {
        "work": work(),
        "action": CollectionAction.DONE,
        "user_rating": 8,
        "date_done": datetime.date(2020, 5, 1),
        "is_reviewed": True,
    }
    return UserCollectionItem(**{**fields, **overrides})  # type: ignore[arg-type]


# -- user profile -------------------------------------------------------------


def test_profile_renders_as_a_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["user_profile"] = profile()

    result = invoke("user", "profile", "bbo8")

    assert result.exit_code == 0
    assert result.stdout == snapshot
    assert fake.call("user_profile").args[0] == "bbo8"


def test_profile_renders_as_json(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["user_profile"] = profile()

    result = invoke("user", "profile", "bbo8", "-f", "json")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_profile_renders_with_rich_when_a_tty(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    tty: None,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["user_profile"] = profile()

    result = invoke("user", "profile", "bbo8")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_profile_falls_back_to_the_environment_username(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SENSCRITIQUE_USER", "fromenv")
    fake.returns["user_profile"] = profile()

    result = invoke("user", "profile")

    assert result.exit_code == 0
    assert fake.call("user_profile").args[0] == "fromenv"


def test_profile_without_username_or_env_is_a_usage_error(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    result = invoke("user", "profile")

    assert result.exit_code == 2
    assert "user_profile" not in fake.methods


def test_profile_unknown_username_exits_not_found(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["user_profile"] = UserNotFoundError("ghost")

    result = invoke("user", "profile", "ghost")

    assert result.exit_code == 3


# -- user collection ----------------------------------------------------------


def test_collection_renders_as_a_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["collection"] = [collection_item()]

    result = invoke("user", "collection", "bbo8", "-u", "movie")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_collection_renders_a_comic_book_item(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    comic = work(title="Maus", universe=Universe.COMIC_BOOK)
    fake.returns["collection"] = [collection_item(work=comic)]

    result = invoke("user", "collection", "bbo8")

    assert result.exit_code == 0
    assert "Maus" in result.stdout


def test_collection_renders_as_csv(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["collection"] = [collection_item()]

    result = invoke("user", "collection", "bbo8", "-u", "movie", "-f", "csv")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_collection_passes_arguments_to_the_library(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["collection"] = [collection_item()]

    result = invoke(
        "user",
        "collection",
        "bbo8",
        "--universe",
        "book",
        "--action",
        "WISH",
        "--genre-id",
        "7",
        "--year",
        "2019",
        "--keywords",
        "space",
        "--order",
        "MY_RATING_DESC",
        "--agenda",
    )

    assert result.exit_code == 0
    call = fake.call("collection")
    assert call.args[0] == "bbo8"
    assert call.args[1] == Universe.BOOK
    assert call.args[2] == CollectionAction.WISH
    assert call.kwargs["genre_id"] == 7
    assert call.kwargs["year_date_done"] == 2019
    assert call.kwargs["keywords"] == "space"
    assert call.kwargs["order"] == CollectionSort.MY_RATING_DESC
    assert call.kwargs["is_agenda"] is True


def test_collection_defaults_to_the_done_action(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["collection"] = [collection_item()]

    invoke("user", "collection", "bbo8", "-u", "movie")

    call = fake.call("collection")
    assert call.args[2] == CollectionAction.DONE
    assert call.kwargs["is_agenda"] is None


def test_collection_limit_stops_early(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["collection"] = [collection_item(), collection_item()]

    result = invoke("user", "collection", "bbo8", "-u", "movie", "--limit", "1")

    assert result.exit_code == 0
    assert len(result.stdout.splitlines()) == 2  # header + one row


def test_collection_all_fetches_everything(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    items = [collection_item() for _ in range(3)]
    fake.returns["collection"] = items

    result = invoke("user", "collection", "bbo8", "-u", "movie", "--all")

    assert result.exit_code == 0
    assert len(result.stdout.splitlines()) == 4  # header + 3 rows


def test_collection_without_a_universe_falls_back_to_movie(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["collection"] = [collection_item()]

    result = invoke("user", "collection", "bbo8")

    assert result.exit_code == 0
    assert fake.call("collection").args[1] is Universe.MOVIE


def test_collection_unknown_username_exits_not_found(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["collection"] = UserNotFoundError("ghost")

    result = invoke("user", "collection", "ghost", "-u", "movie")

    assert result.exit_code == 3
