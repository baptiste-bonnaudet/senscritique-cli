"""The shared core: formats, exit codes, environment defaults, logging."""

from __future__ import annotations

import json
import logging
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
from senscritique import Universe, WorkSummary
from senscritique.errors import (
    GraphQLError,
    ParseError,
    RateLimitedError,
    TransportError,
    UserNotFoundError,
)
from typer.testing import Result

from senscritique_cli import client, errors, logger, render
from senscritique_cli.client import UniverseChoice
from senscritique_cli.errors import CliError, ExitCode
from senscritique_cli.options import DEFAULT_LIMIT, collect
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


# -- formats ----------------------------------------------------------------


def test_table_is_tab_separated_when_stdout_is_not_a_terminal(
    capsys: pytest.CaptureFixture[str],
) -> None:
    render.emit_records([work()], render.WORK_COLUMNS)

    out = capsys.readouterr().out
    assert out.splitlines()[0] == "Id\tTitle\tOriginal title\tYear\tRating\tUniverse"
    assert out.splitlines()[1] == "451178\tL'Aurore\tSunrise\t1927\t8.1\tmovie"


def test_table_uses_rich_when_stdout_is_a_terminal(
    tty: None, capsys: pytest.CaptureFixture[str]
) -> None:
    render.emit_records([work()], render.WORK_COLUMNS)

    out = capsys.readouterr().out
    assert "\t" not in out
    assert "L'Aurore" in out


def test_json_is_the_model_dumped_faithfully(
    capsys: pytest.CaptureFixture[str],
) -> None:
    render.emit_records(
        [work(universe=Universe.TV_SHOW)],
        render.WORK_COLUMNS,
        fmt=render.OutputFormat.JSON,
    )

    payload = json.loads(capsys.readouterr().out)
    assert payload == [
        {
            "id": 451178,
            "title": "L'Aurore",
            "original_title": "Sunrise",
            "year": 1927,
            "url": None,
            "rating": 8.1,
            "universe": "tvShow",
        }
    ]


def test_ndjson_writes_one_object_per_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    render.emit_records(
        [work(), work(id=2)], render.WORK_COLUMNS, fmt=render.OutputFormat.NDJSON
    )

    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2
    assert json.loads(lines[1])["id"] == 2


def test_csv_flattens_nested_keys_and_joins_simple_lists() -> None:
    flat = render.flatten(
        {
            "id": 1,
            "stats": {"rating": 8.1, "counts": None},
            "genres": ["Drame", "Muet"],
            "cast": [{"name": "Janet Gaynor"}],
        }
    )

    assert flat == {
        "id": "1",
        "stats.rating": "8.1",
        "stats.counts": "",
        "genres": "Drame|Muet",
    }


def test_csv_writes_a_header_and_a_row_per_record(
    capsys: pytest.CaptureFixture[str],
) -> None:
    render.emit_records([work()], render.WORK_COLUMNS, fmt=render.OutputFormat.CSV)

    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("id,title,original_title,year,url,rating,universe")
    assert lines[1].startswith("451178,L'Aurore,Sunrise,1927,,8.1,movie")


def test_output_file_gets_the_plain_rendering(tty: None, tmp_path: Path) -> None:
    target = tmp_path / "works.tsv"

    render.emit_records([work()], render.WORK_COLUMNS, output=target)

    assert target.read_text(encoding="utf-8").splitlines()[1].startswith("451178\t")


def test_single_record_is_a_field_value_table(
    capsys: pytest.CaptureFixture[str],
) -> None:
    render.emit_record(work(), render.WORK_COLUMNS)

    assert capsys.readouterr().out.splitlines()[0] == "Id\t451178"


def test_single_record_json_is_an_object_not_a_list(
    capsys: pytest.CaptureFixture[str],
) -> None:
    render.emit_record(work(), render.WORK_COLUMNS, fmt=render.OutputFormat.JSON)

    assert json.loads(capsys.readouterr().out)["id"] == 451178


def test_columns_read_dotted_paths_through_none() -> None:
    column = render.col("Title", "work.title")

    assert column.get(None) is None


# -- exit codes -------------------------------------------------------------


@pytest.mark.parametrize(
    ("exc", "code"),
    [
        (UserNotFoundError("nobody"), ExitCode.NOT_FOUND),
        (
            ParseError("no product in response for id 1 (unknown id?)"),
            ExitCode.NOT_FOUND,
        ),
        (RateLimitedError("429"), ExitCode.RATE_LIMITED),
        (TransportError("boom", status_code=500), ExitCode.TRANSPORT),
        (ParseError("unparseable date"), ExitCode.BAD_SHAPE),
        (GraphQLError("bad query", errors=[]), ExitCode.BAD_SHAPE),
        (ValueError("invalid universe"), ExitCode.USAGE),
        (CliError("no universe given"), ExitCode.USAGE),
    ],
)
def test_every_failure_maps_to_its_documented_code(
    exc: Exception, code: ExitCode
) -> None:
    assert errors.classify(exc) == code


def test_errors_are_a_human_sentence_on_stderr(
    capsys: pytest.CaptureFixture[str],
) -> None:
    errors.set_json_errors(False)

    assert errors.report(UserNotFoundError("nobody")) == ExitCode.NOT_FOUND
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("senscritique: SensCritique user not found")


def test_json_format_adds_a_structured_error_object(
    capsys: pytest.CaptureFixture[str],
) -> None:
    errors.set_json_errors(True)
    try:
        errors.report(RateLimitedError("429"))
    finally:
        errors.set_json_errors(False)

    payload = json.loads(capsys.readouterr().err.splitlines()[1])
    assert payload == {
        "error": {
            "code": 4,
            "kind": "rate_limited",
            "message": "Rate limited by SensCritique; try again later.",
        }
    }


def test_unknown_command_is_a_usage_error(invoke: Callable[..., Result]) -> None:
    assert invoke("nonsense").exit_code == ExitCode.USAGE


def test_library_failures_reach_the_shell_as_exit_codes(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["search"] = TransportError("boom", status_code=502)

    result = invoke("search", "dune")

    assert result.exit_code == ExitCode.TRANSPORT
    assert "senscritique: SensCritique request failed (HTTP 502)." in result.stderr


def test_a_closed_pipe_exits_cleanly(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["search"] = BrokenPipeError()

    result = invoke("search", "dune")

    assert result.exit_code == ExitCode.OK
    assert result.stderr == ""


def test_silencing_stdout_points_its_descriptor_at_devnull(tmp_path: Path) -> None:
    out = tmp_path / "out"
    script = (
        "import sys\n"
        "from senscritique_cli.groups import _silence_stdout\n"
        "_silence_stdout()\n"
        "print('after')\n"
    )

    with out.open("w") as handle:
        subprocess.run([sys.executable, "-c", script], stdout=handle, check=True)

    assert out.read_text() == ""


def test_an_interrupt_says_so_and_exits_130(
    invoke: Callable[..., Result], fake: FakeSensCritique
) -> None:
    fake.returns["search"] = KeyboardInterrupt()

    result = invoke("search", "dune")

    assert result.exit_code == 130
    assert "Interrupted." in result.stderr


def test_a_bad_rate_limit_is_a_usage_error_through_the_cli(
    invoke: Callable[..., Result], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(client.ENV_RATE_LIMIT, "soon")

    result = invoke("search", "dune")

    assert result.exit_code == ExitCode.USAGE
    assert client.ENV_RATE_LIMIT in result.stderr


def test_build_client_applies_the_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(client.ENV_RATE_LIMIT, "4")
    built: dict[str, object] = {}

    def capture(**kwargs: object) -> object:
        built.update(kwargs)
        return object()

    monkeypatch.setattr(client, "SensCritiqueSync", capture)
    client.build_client()

    assert built == {"rate_limit": client.rate_limit()}


# -- environment defaults ---------------------------------------------------


def test_universe_is_translated_at_the_boundary() -> None:
    assert UniverseChoice.TV_SHOW.to_library() is Universe.TV_SHOW
    assert client.universe_label(Universe.TV_SHOW) == "tv-show"
    assert client.resolve_universe(UniverseChoice.BOOK) is Universe.BOOK


@pytest.mark.parametrize(
    ("value", "label"),
    [
        (Universe.COMIC_BOOK, "comic-book"),
        (Universe.MUSIC_ALBUM, "music-album"),
        (Universe.MUSIC_TRACK, "music-track"),
        (Universe.GAME, "game"),
        ("comicBook", "comic-book"),
        ("tvShow", "tv-show"),
        ("movie", "movie"),
        (None, ""),
    ],
)
def test_universe_label_spells_every_universe(
    value: Universe | str | None, label: str
) -> None:
    assert client.universe_label(value) == label


def test_universe_falls_back_to_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(client.ENV_UNIVERSE, "tv-show")

    assert client.resolve_universe(None) is Universe.TV_SHOW


def test_missing_universe_falls_back_to_movie() -> None:
    assert client.resolve_universe(None) is Universe.MOVIE


def test_an_optional_universe_spans_every_universe_when_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert client.resolve_universe_optional(None) is None
    assert client.resolve_universe_optional(UniverseChoice.BOOK) is Universe.BOOK
    monkeypatch.setenv(client.ENV_UNIVERSE, "tv-show")
    assert client.resolve_universe_optional(None) is Universe.TV_SHOW


def test_an_unusable_environment_universe_is_a_usage_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(client.ENV_UNIVERSE, "game")

    with pytest.raises(CliError) as caught:
        client.resolve_universe(None)

    assert caught.value.code == ExitCode.USAGE


def test_user_falls_back_to_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(client.ENV_USER, "bbo8")

    assert client.resolve_user(None) == "bbo8"
    assert client.resolve_user("someone") == "someone"


def test_rate_limit_comes_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert client.rate_limit() is None

    monkeypatch.setenv(client.ENV_RATE_LIMIT, "0")
    limit = client.rate_limit()
    assert limit is not None and limit.min_interval == 0

    monkeypatch.setenv(client.ENV_RATE_LIMIT, "soon")
    with pytest.raises(CliError):
        client.rate_limit()


# -- pagination and logging -------------------------------------------------


def test_collect_stops_at_the_default_limit() -> None:
    assert len(collect(iter(range(1000)))) == DEFAULT_LIMIT


def test_limit_and_all_override_the_default() -> None:
    assert collect(iter(range(1000)), limit=3) == [0, 1, 2]
    assert len(collect(iter(range(50)), all_=True)) == 50


def test_all_announces_itself_on_stderr(capsys: pytest.CaptureFixture[str]) -> None:
    collect(iter(range(2)), all_=True, label="works")

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "Fetching all works" in captured.err


def test_library_logs_are_quiet_and_land_on_stderr(
    capsys: pytest.CaptureFixture[str],
) -> None:
    library = logging.getLogger("senscritique.client")

    logger.configure_logging()
    library.info("fetching page")
    assert capsys.readouterr() == ("", "")

    logger.configure_logging(verbose=1)
    library.info("fetching page")
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "fetching page" in captured.err


def test_skipped_items_are_counted_not_printed(
    capsys: pytest.CaptureFixture[str],
) -> None:
    library = logging.getLogger("senscritique.client")

    logger.configure_logging()
    library.warning("skipping malformed collection item")
    library.warning("skipping malformed collection item")

    assert capsys.readouterr().err == ""
    assert logger.skipped_count() == 2


def test_the_fake_rejects_calls_the_library_would_reject() -> None:
    fake = FakeSensCritique()
    fake.returns["search"] = []

    with pytest.raises(TypeError):
        fake.search("dune", bogus=1)
