"""Typer group classes."""

from __future__ import annotations

import os
import sys
from typing import Any, ClassVar

import typer

# Typer vendors Click as ``typer._click``; its Context is the one the group
# hooks below are handed, and ``click`` itself is not a dependency any more.
from typer._click import Command, Context
from typer.core import TyperGroup

from .errors import ExitCode, is_library_error, report
from .options import note, report_skips


def _silence_stdout() -> None:
    # Downstream closed the pipe (`| head`); keep the final flush from failing.
    try:
        fd = sys.stdout.fileno()
    except (AttributeError, OSError, ValueError):
        return
    os.dup2(os.open(os.devnull, os.O_WRONLY), fd)


class RootGroup(TyperGroup):
    """Maps failures onto exit codes inside Click, so ``CliRunner`` sees them."""

    def invoke(self, ctx: Context) -> Any:
        try:
            return super().invoke(ctx)
        except KeyboardInterrupt:
            note("Interrupted.")
            raise typer.Exit(130) from None
        except BrokenPipeError:
            _silence_stdout()
            raise typer.Exit(ExitCode.OK) from None
        except Exception as exc:
            if not is_library_error(exc):
                raise  # usage errors, --help and bugs keep their own handling
            raise typer.Exit(report(exc)) from exc
        finally:
            report_skips()


class DefaultCommandGroup(TyperGroup):
    """Lets ``search dune`` coexist with ``search users dune``."""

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
