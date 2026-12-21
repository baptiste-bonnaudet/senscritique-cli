"""The command reference is generated, so it must not be edited by hand."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

from typer.main import get_command

from senscritique_cli._reference import NOISE_FLAGS, render_reference
from senscritique_cli.app import app

REFERENCE = Path(__file__).parents[2] / "docs" / "COMMANDS.md"


def _parameters() -> Iterator[tuple[str, Any]]:
    def walk(path: str, command: Any) -> Iterator[tuple[str, Any]]:
        if hasattr(command, "commands"):
            for name, child in command.commands.items():
                yield from walk(f"{path} {name}", child)
            return
        for param in command.params:
            if param.opts[0] not in NOISE_FLAGS:
                yield path, param

    yield from walk("sc", get_command(app))


def _leaf_commands() -> Iterator[str]:
    def walk(path: str, command: Any) -> Iterator[str]:
        if hasattr(command, "commands"):
            for name, child in command.commands.items():
                yield from walk(f"{path} {name}", child)
        else:
            yield path

    yield from walk("sc", get_command(app))


def test_the_committed_reference_matches_the_cli() -> None:
    assert REFERENCE.read_text(encoding="utf-8") == render_reference(), (
        "docs/COMMANDS.md is stale: run 'make docs'"
    )


def test_every_option_and_argument_documents_itself() -> None:
    undocumented = [
        f"{path} {param.opts}"
        for path, param in _parameters()
        if not (param.help or "").strip()
    ]

    assert undocumented == []


def test_every_command_documents_itself() -> None:
    reference = render_reference()

    assert reference.count("### ") == sum(1 for _ in _leaf_commands())
    assert "sc search works <query>" in reference
    assert "sc discover [universe]" in reference
