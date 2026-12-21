"""``sc search``: works, users, lists, polls, people and autocomplete."""

from __future__ import annotations

from collections.abc import Callable

import pytest
from senscritique import (
    AutocompleteHit,
    ContactSearchHit,
    ContactSummary,
    ListSearchHit,
    PollSearchHit,
    Universe,
    UserSearchHit,
    WorkSummary,
)
from senscritique.errors import TransportError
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


def user_hit(**overrides: object) -> UserSearchHit:
    fields: dict[str, object] = {
        "id": 1,
        "username": "bbo8",
        "display_name": "Baptiste",
        "url": "https://senscritique.com/bbo8",
        "followers_count": 42,
        "rating_count": 1030,
    }
    return UserSearchHit(**{**fields, **overrides})  # type: ignore[arg-type]


def list_hit(**overrides: object) -> ListSearchHit:
    fields: dict[str, object] = {
        "id": 7,
        "title": "Best of 2024",
        "url": "https://senscritique.com/liste/7",
        "author_username": "bbo8",
        "product_count": 12,
        "like_count": 3,
    }
    return ListSearchHit(**{**fields, **overrides})  # type: ignore[arg-type]


def poll_hit(**overrides: object) -> PollSearchHit:
    fields: dict[str, object] = {
        "id": 9,
        "title": "Best film of the decade",
        "url": "https://senscritique.com/sondage/9",
        "universe": "movie",
    }
    return PollSearchHit(**{**fields, **overrides})  # type: ignore[arg-type]


def person_hit(**overrides: object) -> ContactSearchHit:
    fields: dict[str, object] = {
        "id": 12,
        "name": "David Lynch",
        "url": "https://senscritique.com/david-lynch",
        "professions": ("directors", "actors"),
    }
    return ContactSearchHit(**{**fields, **overrides})  # type: ignore[arg-type]


def autocomplete_work(**overrides: object) -> AutocompleteHit:
    return AutocompleteHit(work=work(**overrides))


def autocomplete_person(**overrides: object) -> AutocompleteHit:
    fields: dict[str, object] = {
        "id": 12,
        "name": "David Lynch",
        "url": "https://senscritique.com/david-lynch",
    }
    return AutocompleteHit(contact=ContactSummary(**{**fields, **overrides}))  # type: ignore[arg-type]


# -- works --------------------------------------------------------------------


def test_works_render_as_a_table(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: SnapshotAssertion
) -> None:
    fake.returns["search"] = [work()]

    result = invoke("search", "works", "dune")

    assert result.exit_code == 0
    assert result.stdout == snapshot
    call = fake.call("search")
    assert call.args == ("dune",)
    assert call.kwargs == {
        "universe": None,
        "limit": 20,
        "offset": 0,
        "strict": False,
    }


def test_works_label_universes_the_cli_cannot_choose(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["search"] = [work(universe=Universe.COMIC_BOOK)]

    result = invoke("search", "works", "maus")

    assert result.exit_code == 0
    assert "comic-book" in result.stdout


def test_bare_search_falls_through_to_works(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["search"] = [work()]

    result = invoke("search", "dune")

    assert result.exit_code == 0
    assert fake.call("search").args == ("dune",)


def test_works_render_as_json(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: SnapshotAssertion
) -> None:
    fake.returns["search"] = [work()]

    result = invoke("search", "works", "dune", "-f", "json")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_works_render_with_rich_when_stdout_is_a_terminal(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    tty: None,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["search"] = [work()]

    result = invoke("search", "works", "dune")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_works_universe_narrows_the_search(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["search"] = []

    invoke("search", "works", "dune", "--universe", "book")

    assert fake.call("search").kwargs["universe"] is Universe.BOOK


def test_works_limit_and_offset_are_passed_through(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["search"] = []

    invoke("search", "works", "dune", "--limit", "5", "--offset", "10")

    call = fake.call("search")
    assert call.kwargs["limit"] == 5
    assert call.kwargs["offset"] == 10


def test_works_strict_is_passed_through(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["search"] = []

    invoke("search", "works", "dune", "--strict")

    assert fake.call("search").kwargs["strict"] is True


def test_works_failure_maps_to_its_exit_code(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["search"] = TransportError("boom", status_code=502)

    result = invoke("search", "works", "dune")

    assert result.exit_code == 5
    assert "senscritique:" in result.stderr


# -- users --------------------------------------------------------------------


def test_users_render_as_a_table(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: SnapshotAssertion
) -> None:
    fake.returns["search_users"] = [user_hit()]

    result = invoke("search", "users", "bbo8")

    assert result.exit_code == 0
    assert result.stdout == snapshot
    call = fake.call("search_users")
    assert call.args == ("bbo8",)
    assert call.kwargs == {"limit": 20, "offset": 0, "strict": False}


def test_users_render_as_csv(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: SnapshotAssertion
) -> None:
    fake.returns["search_users"] = [user_hit()]

    result = invoke("search", "users", "bbo8", "-f", "csv")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_users_limit_and_offset_are_passed_through(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["search_users"] = []

    invoke("search", "users", "bbo8", "--limit", "3", "--offset", "6")

    call = fake.call("search_users")
    assert call.kwargs["limit"] == 3
    assert call.kwargs["offset"] == 6


# -- lists ----------------------------------------------------------------


def test_lists_render_as_a_table(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: SnapshotAssertion
) -> None:
    fake.returns["search_lists"] = [list_hit()]

    result = invoke("search", "lists", "best of")

    assert result.exit_code == 0
    assert result.stdout == snapshot
    call = fake.call("search_lists")
    assert call.args == ("best of",)
    assert call.kwargs == {"limit": 20, "offset": 0, "strict": False}


def test_lists_render_as_json(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: SnapshotAssertion
) -> None:
    fake.returns["search_lists"] = [list_hit()]

    result = invoke("search", "lists", "best of", "-f", "json")

    assert result.exit_code == 0
    assert result.stdout == snapshot


# -- polls ----------------------------------------------------------------


def test_polls_render_as_a_table(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: SnapshotAssertion
) -> None:
    fake.returns["search_polls"] = [poll_hit()]

    result = invoke("search", "polls", "best film")

    assert result.exit_code == 0
    assert result.stdout == snapshot
    call = fake.call("search_polls")
    assert call.args == ("best film",)
    assert call.kwargs == {"limit": 20, "offset": 0, "strict": False}


def test_polls_render_as_json(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: SnapshotAssertion
) -> None:
    fake.returns["search_polls"] = [poll_hit()]

    result = invoke("search", "polls", "best film", "-f", "json")

    assert result.exit_code == 0
    assert result.stdout == snapshot


# -- people -----------------------------------------------------------------


def test_people_render_as_a_table(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: SnapshotAssertion
) -> None:
    fake.returns["search_contacts"] = [person_hit()]

    result = invoke("search", "people", "lynch")

    assert result.exit_code == 0
    assert result.stdout == snapshot
    call = fake.call("search_contacts")
    assert call.args == ("lynch",)
    assert call.kwargs == {"limit": 20, "offset": 0, "strict": False}


def test_people_render_as_json(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: SnapshotAssertion
) -> None:
    fake.returns["search_contacts"] = [person_hit()]

    result = invoke("search", "people", "lynch", "-f", "json")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_people_help_says_a_person_may_be_a_company(
    invoke: Callable[..., Result],
) -> None:
    result = invoke("search", "people", "--help")

    assert "company" in result.stdout


# -- suggest ------------------------------------------------------------------


def test_suggest_renders_a_work_and_a_person_as_a_table(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: SnapshotAssertion
) -> None:
    fake.returns["autocomplete"] = [autocomplete_work(), autocomplete_person()]

    result = invoke("search", "suggest", "dun")

    assert result.exit_code == 0
    assert result.stdout == snapshot
    call = fake.call("autocomplete")
    assert call.args == ("dun",)
    assert call.kwargs == {"universe": None, "limit": 20, "strict": False}


def test_suggest_renders_as_json(
    invoke: Callable[..., Result], fake: FakeSensCritique, snapshot: SnapshotAssertion
) -> None:
    fake.returns["autocomplete"] = [autocomplete_work(), autocomplete_person()]

    result = invoke("search", "suggest", "dun", "-f", "json")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_suggest_universe_narrows_the_search(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["autocomplete"] = []

    invoke("search", "suggest", "dun", "--universe", "tv-show")

    assert fake.call("autocomplete").kwargs["universe"] is Universe.TV_SHOW


def test_suggest_universe_falls_back_to_the_environment(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SENSCRITIQUE_UNIVERSE", "book")
    fake.returns["autocomplete"] = []

    invoke("search", "suggest", "dun")

    assert fake.call("autocomplete").kwargs["universe"] is Universe.BOOK


def test_a_query_that_names_a_subcommand_resolves_to_the_subcommand(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    """The cost of the bare form: 'users' is a subcommand before it is a query.

    It fails loudly rather than quietly searching for the wrong thing, and
    'search works users' is the way to mean the word.
    """
    result = invoke("search", "users")

    assert result.exit_code == 2
    assert fake.calls == []


def test_the_explicit_form_searches_for_a_colliding_title(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["search"] = [work()]

    result = invoke("search", "works", "users")

    assert result.exit_code == 0
    assert fake.call("search").args == ("users",)
