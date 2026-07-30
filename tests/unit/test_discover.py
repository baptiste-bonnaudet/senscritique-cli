"""Tests for the top-level ``discover`` command."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from senscritique import Universe, WorkSummary
from senscritique.models import Discovery, DiscoveryMood, DiscoveryPick, DiscoveryType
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


def discovery(**overrides: object) -> Discovery:
    fields: dict[str, object] = {
        "fresh": DiscoveryPick(work=work(), similar=work(id=1, title="Nosferatu")),
        "popular": DiscoveryPick(work=work(id=2, title="Metropolis")),
    }
    return Discovery(**{**fields, **overrides})  # type: ignore[arg-type]


# -- discover -------------------------------------------------------------------


def test_discover_renders_as_a_field_value_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["discover_products"] = discovery()

    result = invoke("discover", "movie")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_discover_renders_with_rich_on_a_terminal(
    tty: None,
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["discover_products"] = discovery()

    result = invoke("discover", "movie")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_discover_json_is_the_model_dumped_faithfully(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["discover_products"] = discovery()

    result = invoke("discover", "movie", "-f", "json")

    assert result.exit_code == 0
    payload: dict[str, Any] = json.loads(result.stdout)
    assert payload == snapshot


def test_discover_table_tolerates_a_missing_pick(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["discover_products"] = discovery(popular=None)

    result = invoke("discover", "movie")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_discover_passes_universe_mood_type_and_excludes(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["discover_products"] = discovery()

    invoke(
        "discover",
        "movie",
        "--mood",
        "GOOD_VIBES",
        "--type",
        "BANGER",
        "--exclude",
        "1",
        "--exclude",
        "2",
    )

    call = fake.call("discover_products")
    assert call.args[0] == Universe.MOVIE
    assert call.kwargs["mood"] == DiscoveryMood.GOOD_VIBES
    assert call.kwargs["type"] == DiscoveryType.BANGER
    assert call.kwargs["excluded_ids"] == [1, 2]


def test_discover_without_a_universe_falls_back_to_movie(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["discover_products"] = discovery()

    result = invoke("discover")

    assert result.exit_code == 0
    assert fake.call("discover_products").args[0] is Universe.MOVIE
