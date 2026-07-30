"""Tests for the ``list`` command group."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from senscritique import Universe, WorkSummary
from senscritique.errors import ParseError
from senscritique.models import ListItem, ListSummary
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


def list_summary(**overrides: object) -> ListSummary:
    fields: dict[str, object] = {
        "id": 12345,
        "label": "Essential silent films",
        "description": "A tour of cinema before sound.",
        "url": "https://www.senscritique.com/liste/essential_silent_films/12345",
        "universe_id": 1,
        "is_official": False,
        "is_ordered": True,
        "product_count": 42,
        "author_username": "bbo8",
        "date_created": "2020-01-01T00:00:00Z",
        "date_last_update": "2020-06-15T00:00:00Z",
    }
    return ListSummary(**{**fields, **overrides})  # type: ignore[arg-type]


def list_item(**overrides: object) -> ListItem:
    fields: dict[str, object] = {
        "work": work(),
        "position": 1,
        "annotation": "The film that started it all.",
    }
    return ListItem(**{**fields, **overrides})  # type: ignore[arg-type]


# -- list show ----------------------------------------------------------------


def test_show_renders_as_a_field_value_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["list_details"] = list_summary()

    result = invoke("list", "show", "12345")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_show_renders_with_rich_on_a_terminal(
    tty: None,
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["list_details"] = list_summary()

    result = invoke("list", "show", "12345")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_show_json_is_the_model_dumped_faithfully(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["list_details"] = list_summary()

    result = invoke("list", "show", "12345", "-f", "json")

    assert result.exit_code == 0
    payload: dict[str, Any] = json.loads(result.stdout)
    assert payload == snapshot


def test_show_passes_the_id_straight_through(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["list_details"] = list_summary()

    invoke("list", "show", "https://www.senscritique.com/liste/x/12345")

    assert fake.call("list_details").args[0] == (
        "https://www.senscritique.com/liste/x/12345"
    )


def test_show_unknown_id_exits_not_found(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["list_details"] = ParseError(
        "no product in response for id 1 (unknown id?)"
    )

    result = invoke("list", "show", "999999999")

    assert result.exit_code == 3
    assert "senscritique:" in result.stderr


# -- list items -----------------------------------------------------------------


def test_items_render_as_a_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["list_items"] = [list_item()]

    result = invoke("list", "items", "12345")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_items_csv_flattens_the_work_and_the_annotation(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["list_items"] = [list_item()]

    result = invoke("list", "items", "12345", "-f", "csv")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_items_passes_the_id_and_strict_flag(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["list_items"] = [list_item()]

    invoke("list", "items", "12345", "--strict")

    call = fake.call("list_items")
    assert call.args[0] == "12345"
    assert call.kwargs["strict"] is True


def test_items_limit_stops_early(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["list_items"] = [list_item(position=n) for n in range(1, 51)]

    result = invoke("list", "items", "12345", "--limit", "2")

    assert result.exit_code == 0
    assert len(result.stdout.splitlines()) == 3  # header + 2 rows


def test_items_all_fetches_everything(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["list_items"] = [list_item(position=n) for n in range(1, 51)]

    result = invoke("list", "items", "12345", "--all")

    assert result.exit_code == 0
    assert len(result.stdout.splitlines()) == 51  # header + 50 rows


def test_items_unknown_id_exits_not_found(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["list_items"] = ParseError(
        "no product in response for id 1 (unknown id?)"
    )

    result = invoke("list", "items", "999999999")

    assert result.exit_code == 3
