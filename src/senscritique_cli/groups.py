"""Typer group classes.

Two behaviours the plain group does not give us: mapping library failures onto
the CLI's exit codes, and letting a group carry a bare positional argument
alongside its subcommands.
"""

from __future__ import annotations

from typing import Any, ClassVar

import typer

# Typer vendors Click as ``typer._click``; its Context is the one the group
# hooks below are handed, and ``click`` itself is not a dependency any more.
from typer._click import Command, Context
from typer.core import TyperGroup

from .errors import is_library_error, report
from .options import report_skips


class RootGroup(TyperGroup):
    """The top-level group: turns any failure into the documented exit code.

    Doing this here rather than in ``main()`` keeps the contract inside the
    Click machinery, so ``CliRunner`` sees the same exit codes a shell does.
    """

    def invoke(self, ctx: Context) -> Any:
        try:
            return super().invoke(ctx)
        except Exception as exc:
            if not is_library_error(exc):
                raise  # usage errors, --help and bugs keep their own handling
            raise typer.Exit(report(exc)) from exc
        finally:
            report_skips()


class DefaultCommandGroup(TyperGroup):
    """A group whose unknown first argument falls through to one command.

    ``search dune`` has to coexist with ``search users dune``, and a group
    otherwise reads ``dune`` as a subcommand name.
    """

    default_command: ClassVar[str] = ""

    def resolve_command(
        self, ctx: Context, args: list[str]
    ) -> tuple[str | None, Command | None, list[str]]:
        if args and self.default_command and args[0] not in self.commands:
            args = [self.default_command, *args]
        return super().resolve_command(ctx, args)


def default_command_group(name: str) -> type[TyperGroup]:
    """A :class:`DefaultCommandGroup` falling through to command ``name``."""

    class _Group(DefaultCommandGroup):
        default_command = name

    return _Group
