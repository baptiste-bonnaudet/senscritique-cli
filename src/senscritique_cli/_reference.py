"""Render docs/COMMANDS.md. Usage: ``python -m senscritique_cli._reference``."""

from __future__ import annotations

import sys
from collections.abc import Iterator
from enum import Enum
from pathlib import Path
from typing import Any, Final, get_args, get_origin

from typer.main import get_command

from .app import app

#: On every command, so they are documented once instead of 31 times.
SHARED_FLAGS: Final = ("--format", "--output", "--verbose", "--log-json")

#: Typer's own machinery, not part of the command surface.
NOISE_FLAGS: Final = ("--help", "--install-completion", "--show-completion")

HEADER: Final = """# Command reference

Generated from the CLI by `make docs`. Edit the commands, not this file.

Commands take ids or URLs, never titles: `search` is how you find one. Where a
command takes a universe and you omit it, it comes from `SENSCRITIQUE_UNIVERSE`,
falling back to `movie`.

See the [README](../README.md) for the output formats, the environment
variables and the exit codes.
"""


def _is_group(command: Any) -> bool:
    return hasattr(command, "commands")


def _unwrap(annotation: Any) -> Any:
    """``X | None`` and ``list[X]`` both document as ``X``."""
    args = get_args(annotation)
    if type(None) in args:
        (annotation,) = (arg for arg in args if arg is not type(None))
        args = get_args(annotation)
    if get_origin(annotation) is list:
        (annotation,) = args
    return annotation


def _type_label(param: Any) -> str:
    annotation = _unwrap(param.type_descriptor.annotation)
    if isinstance(annotation, type) and issubclass(annotation, Enum):
        return "|".join(str(member.value) for member in annotation)
    return _TYPE_NAMES.get(annotation, getattr(annotation, "__name__", "text"))


#: Python types, in words a reader of the docs recognises.
_TYPE_NAMES: Final[dict[object, str]] = {
    int: "integer",
    str: "text",
    bool: "flag",
    Path: "path",
}


def _default_label(param: Any) -> str:
    default = param.default
    if default is None or default is False or default == ():
        return ""
    value = getattr(default, "value", default)
    return f", default {value}"


def _describe(param: Any) -> str:
    names = ", ".join(
        f"`{opt}`" for opt in [*param.opts, *getattr(param, "secondary_opts", [])]
    )
    facts = [_type_label(param)]
    if getattr(param, "multiple", False):
        facts.append("repeatable")
    detail = f"{', '.join(facts)}{_default_label(param)}"
    help_text = (param.help or "").strip()
    return f"- {names} ({detail}): {help_text}".rstrip(":").rstrip()


def _usage(path: str, command: Any) -> str:
    pieces = [path]
    for param in command.params:
        if param.param_type_name != "argument":
            continue
        pieces.append(f"<{param.name}>" if param.required else f"[{param.name}]")
    return " ".join(pieces)


def _command_section(path: str, command: Any) -> Iterator[str]:
    yield f"### `{_usage(path, command)}`"
    yield ""
    if command.help:
        yield command.help.strip()
        yield ""

    arguments = [p for p in command.params if p.param_type_name == "argument"]
    options = [
        p
        for p in command.params
        if p.param_type_name == "option"
        and not p.hidden
        and p.opts[0] not in SHARED_FLAGS
        and p.opts[0] not in NOISE_FLAGS
    ]
    shared = {p.opts[0] for p in command.params} >= set(SHARED_FLAGS)

    for param in [*arguments, *options]:
        yield _describe(param)
    if shared:
        yield "- Plus the [shared flags](#shared-flags)."
    yield ""


def _group_section(name: str, group: Any) -> Iterator[str]:
    yield f"## {name}"
    yield ""
    if group.help:
        yield group.help.strip()
        yield ""
    for command_name, command in group.commands.items():
        yield from _command_section(f"sc {name} {command_name}", command)


def _shared_section(command: Any) -> Iterator[str]:
    yield "## Shared flags"
    yield ""
    yield "Every command accepts these."
    yield ""
    by_name = {p.opts[0]: p for p in command.params}
    for flag in SHARED_FLAGS:
        param = by_name.get(flag)
        if param is not None:
            yield _describe(param)
    yield ""


def render_reference() -> str:
    """The whole reference, as Markdown."""
    root: Any = get_command(app)
    commands: dict[str, Any] = root.commands
    # Groups first, in registration order, then the top-level commands.
    ordered = sorted(commands.items(), key=lambda item: not _is_group(item[1]))

    lines = [HEADER]
    first_leaf = next(_leaves(command) for _, command in ordered if _is_group(command))
    lines.extend(_shared_section(first_leaf))

    for name, command in ordered:
        if _is_group(command):
            lines.extend(_group_section(name, command))
        else:
            lines.append(f"## {name}")
            lines.append("")
            lines.extend(_command_section(f"sc {name}", command))

    return "\n".join(lines).rstrip() + "\n"


def _leaves(group: Any) -> Any:
    return next(iter(group.commands.values()))


def main() -> None:
    sys.stdout.write(render_reference())


if __name__ == "__main__":
    main()
