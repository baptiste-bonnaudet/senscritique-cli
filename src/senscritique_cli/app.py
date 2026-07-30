"""The command tree.

Groups are domain nouns, one level deep, so the top-level help fits on a
screen. Each group lives in its own module under ``commands/`` and is wired in
here once; adding a command to a group never touches this file.
"""

from __future__ import annotations

import os
import sys
from typing import Annotated

import typer

from . import __version__
from .commands import browse, discover, lists, person, poll, search, top, user, work
from .errors import ExitCode
from .groups import RootGroup
from .logger import configure_logging
from .options import note

app = typer.Typer(
    cls=RootGroup,
    name="senscritique",
    help=(
        "Browse, search and export SensCritique from the terminal. "
        "Commands take ids or URLs, never titles: use 'search' to find one."
    ),
    no_args_is_help=True,
    pretty_exceptions_show_locals=False,
)

app.add_typer(search.app, name="search")
app.add_typer(work.app, name="work")
app.add_typer(user.app, name="user")
app.add_typer(lists.app, name="list")
app.add_typer(poll.app, name="poll")
app.add_typer(person.app, name="person")
app.add_typer(top.app, name="top")
app.add_typer(browse.app, name="browse")
app.command("discover")(discover.discover)


def _show_version(value: bool) -> None:
    if value:
        typer.echo(f"senscritique-cli {__version__}")
        raise typer.Exit


@app.callback()
def root(
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            callback=_show_version,
            is_eager=True,
            help="Show the version and exit.",
        ),
    ] = False,
) -> None:
    """Defaults come from SENSCRITIQUE_USER, _UNIVERSE and _RATE_LIMIT."""
    # A safe baseline: the library logs JSON to stdout unless told otherwise,
    # and every command reconfigures this from its own -v/--log-json flags.
    configure_logging()


def main() -> None:
    """Console-script entry point for both ``senscritique`` and ``sc``."""
    try:
        app()
    except KeyboardInterrupt:
        note("Interrupted.")
        raise SystemExit(130) from None
    except BrokenPipeError:
        # Downstream closed the pipe (`| head`); say nothing and succeed.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        raise SystemExit(ExitCode.OK) from None
