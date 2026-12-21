"""Tests for the poll command group."""

from __future__ import annotations

from collections.abc import Callable

import pytest
from senscritique import PollSummary, Universe, WorkSummary
from senscritique.errors import ParseError
from typer.testing import Result

from tests.unit.conftest import FakeSensCritique


def poll(**overrides: object) -> PollSummary:
    fields: dict[str, object] = {
        "id": 42,
        "label": "Best films of the 1920s",
        "description": "A vote on the decade's finest films.",
        "url": "https://www.senscritique.com/sondage/42",
        "universe_id": 1,
        "answers_count": 137,
        "participation_count": 412,
    }
    return PollSummary(**{**fields, **overrides})  # type: ignore[arg-type]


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


# -- poll show ----------------------------------------------------------


def test_show_renders_as_a_table(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: object
) -> None:
    fake.returns["poll"] = poll()

    result = invoke("poll", "show", "42")

    assert result.exit_code == 0
    assert result.stdout == snapshot
    assert fake.call("poll").args[0] == "42"


def test_show_renders_with_rich_when_a_terminal(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    tty: None,
    snapshot: object,
) -> None:
    fake.returns["poll"] = poll()

    result = invoke("poll", "show", "42")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_show_json_dumps_the_model_faithfully(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: object
) -> None:
    fake.returns["poll"] = poll()

    result = invoke("poll", "show", "42", "-f", "json")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_show_accepts_a_url(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["poll"] = poll()

    result = invoke("poll", "show", "https://www.senscritique.com/sondage/42")

    assert result.exit_code == 0
    assert fake.call("poll").args[0] == "https://www.senscritique.com/sondage/42"


def test_show_unknown_id_is_not_found(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["poll"] = ParseError("no poll in response for id 1 (unknown id?)")

    result = invoke("poll", "show", "1")

    assert result.exit_code == 3
    assert "senscritique:" in result.stderr


# -- poll works -----------------------------------------------------------


def test_works_renders_as_a_table(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: object
) -> None:
    fake.returns["poll_works"] = [work(id=1, title="First"), work(id=2, title="Second")]

    result = invoke("poll", "works", "42")

    assert result.exit_code == 0
    assert result.stdout == snapshot
    call = fake.call("poll_works")
    assert call.args[0] == "42"
    assert call.kwargs["strict"] is False


def test_works_csv(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: object
) -> None:
    fake.returns["poll_works"] = [work()]

    result = invoke("poll", "works", "42", "-f", "csv")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_works_limit_stops_pagination(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["poll_works"] = [work(id=i) for i in range(50)]

    result = invoke("poll", "works", "42", "--limit", "3")

    assert result.exit_code == 0
    assert len(result.stdout.splitlines()) == 4  # header + 3 rows


def test_works_all_fetches_everything(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["poll_works"] = [work(id=i) for i in range(50)]

    result = invoke("poll", "works", "42", "--all")

    assert result.exit_code == 0
    assert len(result.stdout.splitlines()) == 51  # header + 50 rows


def test_works_strict_is_forwarded(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["poll_works"] = [work()]

    result = invoke("poll", "works", "42", "--strict")

    assert result.exit_code == 0
    assert fake.call("poll_works").kwargs["strict"] is True


# -- poll browse ------------------------------------------------------------


def test_browse_renders_as_a_table(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: object
) -> None:
    fake.returns["polls"] = [poll()]

    result = invoke("poll", "browse")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_browse_defaults_to_no_universe_and_default_limit(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["polls"] = [poll()]

    result = invoke("poll", "browse")

    assert result.exit_code == 0
    call = fake.call("polls")
    assert call.args[0] is None
    assert call.kwargs["limit"] == 20
    assert call.kwargs["offset"] == 0
    assert call.kwargs["sort_by"] is None


def test_browse_universe_is_translated_to_the_library_spelling(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["polls"] = [poll()]

    result = invoke("poll", "browse", "-u", "tv-show")

    assert result.exit_code == 0
    assert fake.call("polls").args[0] is Universe.TV_SHOW


def test_browse_universe_falls_back_to_the_environment(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake.returns["polls"] = [poll()]
    monkeypatch.setenv("SENSCRITIQUE_UNIVERSE", "book")

    result = invoke("poll", "browse")

    assert result.exit_code == 0
    assert fake.call("polls").args[0] is Universe.BOOK


def test_browse_limit_offset_and_sort_by_are_forwarded(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["polls"] = [poll()]

    result = invoke(
        "poll", "browse", "--limit", "5", "--offset", "10", "--sort-by", "NEW"
    )

    assert result.exit_code == 0
    call = fake.call("polls")
    assert call.kwargs["limit"] == 5
    assert call.kwargs["offset"] == 10
    assert call.kwargs["sort_by"] == "NEW"


def test_browse_rejects_an_unknown_sort_by(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    result = invoke("poll", "browse", "--sort-by", "NONSENSE")

    assert result.exit_code == 2


def test_browse_has_no_all_flag(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["polls"] = [poll()]

    result = invoke("poll", "browse", "--all")

    assert result.exit_code == 2


# -- poll top -----------------------------------------------------------


def test_top_renders_as_a_table(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: object
) -> None:
    fake.returns["top_polls"] = [poll()]

    result = invoke("poll", "top")

    assert result.exit_code == 0
    assert result.stdout == snapshot
    assert fake.call("top_polls").kwargs["strict"] is False


def test_top_strict_is_forwarded(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["top_polls"] = [poll()]

    result = invoke("poll", "top", "--strict")

    assert result.exit_code == 0
    assert fake.call("top_polls").kwargs["strict"] is True
