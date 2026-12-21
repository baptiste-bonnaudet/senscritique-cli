"""Tests for the ``top`` command group."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from senscritique import Universe, WorkSummary
from senscritique.models import ListSummary, TopChartEntry
from syrupy.assertion import SnapshotAssertion
from typer.testing import Result

from senscritique_cli.options import DEFAULT_LIMIT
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


def top_chart_entry(**overrides: object) -> TopChartEntry:
    fields: dict[str, object] = {"position": 1, "work": work()}
    return TopChartEntry(**{**fields, **overrides})  # type: ignore[arg-type]


def list_summary(**overrides: object) -> ListSummary:
    fields: dict[str, object] = {
        "id": 999,
        "label": "Top 100 of Top 10s",
        "description": "The aggregated ranking of every user's Top 10.",
        "url": "https://www.senscritique.com/liste/top_100_of_top_10/999",
        "universe_id": 1,
        "is_official": True,
        "is_ordered": True,
        "product_count": 100,
        "author_username": "bbo8-dev",
    }
    return ListSummary(**{**fields, **overrides})  # type: ignore[arg-type]


# -- top chart ------------------------------------------------------------


def test_chart_renders_as_a_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["topchart"] = [top_chart_entry()]

    result = invoke("top", "chart", "movie")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_chart_renders_with_rich_on_a_terminal(
    tty: None,
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["topchart"] = [top_chart_entry()]

    result = invoke("top", "chart", "movie")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_chart_json_is_the_model_dumped_faithfully(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["topchart"] = [top_chart_entry()]

    result = invoke("top", "chart", "movie", "-f", "json")

    assert result.exit_code == 0
    payload: dict[str, Any] = json.loads(result.stdout)
    assert payload == snapshot


def test_chart_csv_flattens_the_position_and_the_work(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["topchart"] = [top_chart_entry()]

    result = invoke("top", "chart", "movie", "-f", "csv")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_chart_passes_universe_and_defaults_the_rest(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["topchart"] = [top_chart_entry()]

    invoke("top", "chart", "movie")

    call = fake.call("topchart")
    assert call.args[0] is Universe.MOVIE
    assert call.args[1] == "TOP_111"
    assert call.kwargs["limit"] == DEFAULT_LIMIT
    assert call.kwargs["offset"] == 0
    assert call.kwargs["strict"] is False


def test_chart_passes_subtype_offset_limit_and_strict(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["topchart"] = [top_chart_entry()]

    invoke(
        "top",
        "chart",
        "movie",
        "--subtype",
        "top-111-anime",
        "--offset",
        "10",
        "--limit",
        "5",
        "--strict",
    )

    call = fake.call("topchart")
    assert call.args[1] == "TOP_111_ANIME"
    assert call.kwargs["offset"] == 10
    assert call.kwargs["limit"] == 5
    assert call.kwargs["strict"] is True


def test_chart_top_100_of_top_10_maps_to_the_api_spelling(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["topchart"] = [top_chart_entry()]

    invoke("top", "chart", "movie", "--subtype", "top-100-of-top-10")

    assert fake.call("topchart").args[1] == "TOP_100_OUT_OF_TOP_10"


def test_chart_uses_the_universe_from_the_environment(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    monkeypatch: Any,
) -> None:
    fake.returns["topchart"] = [top_chart_entry()]
    monkeypatch.setenv("SENSCRITIQUE_UNIVERSE", "tv-show")

    result = invoke("top", "chart")

    assert result.exit_code == 0
    assert fake.call("topchart").args[0] is Universe.TV_SHOW


def test_chart_without_a_universe_falls_back_to_movie(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["topchart"] = [top_chart_entry()]

    result = invoke("top", "chart")

    assert result.exit_code == 0
    assert fake.call("topchart").args[0] is Universe.MOVIE


# -- top ten ----------------------------------------------------------------


def test_ten_renders_as_a_field_value_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["top10_list"] = list_summary()

    result = invoke("top", "ten", "movie")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_ten_renders_with_rich_on_a_terminal(
    tty: None,
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["top10_list"] = list_summary()

    result = invoke("top", "ten", "movie")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_ten_json_is_the_model_dumped_faithfully(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["top10_list"] = list_summary()

    result = invoke("top", "ten", "movie", "-f", "json")

    assert result.exit_code == 0
    payload: dict[str, Any] = json.loads(result.stdout)
    assert payload == snapshot


def test_ten_passes_the_universe_straight_through(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["top10_list"] = list_summary()

    invoke("top", "ten", "tv-show")

    assert fake.call("top10_list").args[0] is Universe.TV_SHOW


def test_ten_help_points_to_list_items_for_the_entries(
    invoke: Callable[..., Result],
) -> None:
    result = invoke("top", "ten", "--help")

    assert "list items" in result.stdout


def test_ten_without_a_universe_falls_back_to_movie(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["top10_list"] = list_summary()

    result = invoke("top", "ten")

    assert result.exit_code == 0
    assert fake.call("top10_list").args[0] is Universe.MOVIE
