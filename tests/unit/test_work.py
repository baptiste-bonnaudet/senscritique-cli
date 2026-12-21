"""Tests for the ``work`` command group."""

from __future__ import annotations

import datetime
from collections.abc import Callable

import pytest
from senscritique import Review, ShoutSummary, Universe, WorkDetails
from senscritique.errors import ParseError
from syrupy.assertion import SnapshotAssertion
from typer.testing import Result

from tests.unit.conftest import FakeSensCritique

WORK_URL = "https://www.senscritique.com/film/l_aurore/451178"


def work_details(**overrides: object) -> WorkDetails:
    fields: dict[str, object] = {
        "id": 451178,
        "title": "L'Aurore",
        "original_title": "Sunrise",
        "year": 1927,
        "url": WORK_URL,
        "universe": Universe.MOVIE,
        "rating": 8.1,
        "rating_count": 12345,
        "synopsis": "A farmer falls under the spell of a woman from the city.",
        "duration_seconds": 7560,
        "release_date": datetime.date(1927, 9, 23),
        "genres": ("Drame", "Muet"),
        "creators": ("F.W. Murnau",),
        "number_of_seasons": None,
    }
    return WorkDetails(**{**fields, **overrides})  # type: ignore[arg-type]


def review(**overrides: object) -> Review:
    fields: dict[str, object] = {
        "id": 1,
        "url": "https://www.senscritique.com/film/l_aurore/critique/1",
        "title": "Un chef-d'oeuvre muet",
        "body_html": "<p><strong>Formidable</strong>, vraiment.</p>",
        "body_raw": "**Formidable**, vraiment.",
        "rating": 9,
        "author_username": "bbo8",
        "date_created": datetime.datetime(2020, 1, 1, 12, 0),
    }
    return Review(**{**fields, **overrides})  # type: ignore[arg-type]


def shout(**overrides: object) -> ShoutSummary:
    fields: dict[str, object] = {
        "id": 1,
        "body": "Trop bien.",
        "rating": 8,
        "like_count": 3,
        "url": "https://www.senscritique.com/film/l_aurore/shout/1",
        "author_username": "bbo8",
        "date_created": datetime.datetime(2020, 1, 1, 12, 0),
    }
    return ShoutSummary(**{**fields, **overrides})  # type: ignore[arg-type]


# -- work details -------------------------------------------------------


def test_details_render_as_a_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["work_details"] = work_details()

    result = invoke("work", "details", "451178")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_details_render_with_rich_on_a_tty(
    tty: None,
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["work_details"] = work_details()

    result = invoke("work", "details", "451178")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_details_json_is_the_model_dumped_faithfully(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["work_details"] = work_details()

    result = invoke("work", "details", "451178", "-f", "json")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_details_duration_is_rendered_as_hours_and_minutes(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["work_details"] = work_details(duration_seconds=7560)

    result = invoke("work", "details", "451178")

    assert "2 h 06" in result.stdout


def test_details_passes_the_id_or_url_straight_through(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["work_details"] = work_details()

    invoke("work", "details", WORK_URL)

    assert fake.call("work_details").args[0] == WORK_URL


def test_details_unknown_id_exits_not_found(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["work_details"] = ParseError(
        "no product in response for id 999999 (unknown id?)"
    )

    result = invoke("work", "details", "999999")

    assert result.exit_code == 3
    assert "not found" in result.stderr.lower()


# -- work reviews ---------------------------------------------------------


def test_reviews_render_as_a_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["work_reviews"] = [review(id=1), review(id=2, title="Autre avis")]

    result = invoke("work", "reviews", "451178")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_reviews_render_with_rich_on_a_tty(
    tty: None,
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["work_reviews"] = [review()]

    result = invoke("work", "reviews", "451178")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_reviews_json_is_the_model_dumped_faithfully(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["work_reviews"] = [review()]

    result = invoke("work", "reviews", "451178", "-f", "json")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_reviews_passes_the_work_filter_sort_and_strict(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["work_reviews"] = [review()]

    invoke(
        "work",
        "reviews",
        "451178",
        "--filter",
        "POSITIVE",
        "--sort-by",
        "DATE_DESC",
        "--strict",
    )

    call = fake.call("work_reviews")
    assert call.args[0] == "451178"
    assert call.kwargs["filter"] == "POSITIVE"
    assert call.kwargs["sort_by"] == "DATE_DESC"
    assert call.kwargs["strict"] is True


def test_reviews_limit_defaults_to_twenty(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["work_reviews"] = iter(review(id=i) for i in range(50))

    result = invoke("work", "reviews", "451178", "-f", "ndjson")

    assert len(result.stdout.splitlines()) == 20


def test_reviews_limit_flag_overrides_the_default(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["work_reviews"] = iter(review(id=i) for i in range(50))

    result = invoke("work", "reviews", "451178", "--limit", "3", "-f", "ndjson")

    assert len(result.stdout.splitlines()) == 3


def test_reviews_all_walks_every_page(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["work_reviews"] = iter(review(id=i) for i in range(50))

    result = invoke("work", "reviews", "451178", "--all", "-f", "ndjson")

    assert len(result.stdout.splitlines()) == 50


def test_reviews_unknown_work_id_exits_not_found(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["work_reviews"] = ParseError(
        "no product in response for id 999999 (unknown id?)"
    )

    result = invoke("work", "reviews", "999999")

    assert result.exit_code == 3


# -- work shouts ------------------------------------------------------------


def test_shouts_render_as_a_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["work_shouts"] = [shout(id=1), shout(id=2, body="Bof.")]

    result = invoke("work", "shouts", "451178")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_shouts_csv_flattens_the_listing(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["work_shouts"] = [shout()]

    result = invoke("work", "shouts", "451178", "-f", "csv")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_shouts_passes_order_and_strict(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["work_shouts"] = [shout()]

    invoke("work", "shouts", "451178", "--order", "DATE_ASC", "--strict")

    call = fake.call("work_shouts")
    assert call.args[0] == "451178"
    assert call.kwargs["order"] == "DATE_ASC"
    assert call.kwargs["strict"] is True


def test_shouts_limit_and_all(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["work_shouts"] = iter(shout(id=i) for i in range(50))
    limited = invoke("work", "shouts", "451178", "--limit", "5", "-f", "ndjson")

    fake.returns["work_shouts"] = iter(shout(id=i) for i in range(50))
    everything = invoke("work", "shouts", "451178", "--all", "-f", "ndjson")

    assert len(limited.stdout.splitlines()) == 5
    assert len(everything.stdout.splitlines()) == 50


# -- work review --------------------------------------------------------


def test_review_renders_as_a_table(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["review"] = review()

    result = invoke("work", "review", "1")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_review_shows_the_raw_body_not_the_rendered_html(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["review"] = review()

    result = invoke("work", "review", "1")

    assert "**Formidable**, vraiment." in result.stdout
    assert "<strong>" not in result.stdout


def test_review_json_is_the_model_dumped_faithfully(
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
    snapshot: SnapshotAssertion,
) -> None:
    fake.returns["review"] = review()

    result = invoke("work", "review", "1", "-f", "json")

    assert result.exit_code == 0
    assert result.stdout == snapshot


def test_review_accepts_a_review_url(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["review"] = review()
    url = "https://www.senscritique.com/film/l_aurore/critique/1"

    invoke("work", "review", url)

    assert fake.call("review").args[0] == url


def test_review_unknown_id_exits_not_found(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["review"] = ParseError(
        "no review in response for id 999999 (unknown id?)"
    )

    result = invoke("work", "review", "999999")

    assert result.exit_code == 3


HOSTILE = "[link=https://evil.example]Dune[/link] \x1b]0;pwned\x07 \x1b[2J [/oops]"


def test_remote_text_cannot_inject_markup_or_escapes_on_a_tty(
    tty: None, invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["work_reviews"] = [review(title=HOSTILE)]

    result = invoke("work", "reviews", "451178", "-f", "table")

    assert result.exit_code == 0
    assert "\x1b]" not in result.stdout
    assert "\x1b[2J" not in result.stdout


def test_remote_text_cannot_inject_escapes_in_plain_output(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["work_reviews"] = [review(title=HOSTILE)]

    result = invoke("work", "reviews", "451178")

    assert result.exit_code == 0
    assert "\x1b" not in result.stdout
    assert "\x07" not in result.stdout


def test_detail_on_a_tty_keeps_paragraphs_but_drops_escapes(
    tty: None, invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["work_details"] = work_details(synopsis="First.\n\x1b[2JSecond.")

    result = invoke("work", "details", "451178")

    assert result.exit_code == 0
    assert "\x1b[2J" not in result.stdout
    lines = result.stdout.splitlines()
    assert any("First." in line and "Second." not in line for line in lines)
    assert any("Second." in line for line in lines)


BIDI = "\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"


@pytest.mark.parametrize("tty_mode", [True, False])
def test_remote_text_cannot_inject_bidi_controls(
    tty_mode: bool,
    request: pytest.FixtureRequest,
    invoke: Callable[..., Result],
    fake: FakeSensCritique,
) -> None:
    if tty_mode:
        request.getfixturevalue("tty")
    fake.returns["work_reviews"] = [review(title=f"evil{BIDI}txt.exe")]
    fake.returns["work_details"] = work_details(synopsis=f"First.\n{BIDI}Second.")

    reviews = invoke("work", "reviews", "451178", "-f", "table")
    details = invoke("work", "details", "451178")

    for result in (reviews, details):
        assert result.exit_code == 0
        assert not set(BIDI) & set(result.stdout)
    assert "evil" in reviews.stdout
    assert "txt.exe" in reviews.stdout
    assert "Second." in details.stdout
