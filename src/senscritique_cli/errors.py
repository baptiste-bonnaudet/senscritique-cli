"""The exit-code contract and how failures reach the user.

Errors always print a short human sentence on stderr. Under ``--format json``
the same failure is additionally emitted as a JSON object, so pipelines get a
structured failure instead of prose.

The codes are a documented contract (see ``docs/DESIGN.md``); do not reshuffle
them casually.
"""

from __future__ import annotations

import json
import sys
from enum import IntEnum
from typing import Final

from senscritique.errors import (
    GraphQLError,
    ParseError,
    RateLimitedError,
    SensCritiqueError,
    TransportError,
    UserNotFoundError,
)


class ExitCode(IntEnum):
    """Process exit codes, one per class of failure."""

    OK = 0
    USAGE = 2
    NOT_FOUND = 3
    RATE_LIMITED = 4
    TRANSPORT = 5
    BAD_SHAPE = 6


KIND: Final[dict[ExitCode, str]] = {
    ExitCode.OK: "ok",
    ExitCode.USAGE: "usage",
    ExitCode.NOT_FOUND: "not_found",
    ExitCode.RATE_LIMITED: "rate_limited",
    ExitCode.TRANSPORT: "transport",
    ExitCode.BAD_SHAPE: "bad_shape",
}

# The library raises ParseError both for genuinely unexpected payloads and for
# a missing root object, which in practice means the id does not exist. It
# tags the latter with this marker, which is the only signal available.
_UNKNOWN_ID_MARKER: Final = "(unknown id?)"

_json_errors = False


class CliError(Exception):
    """A failure raised by the CLI itself rather than by the library."""

    def __init__(self, message: str, code: ExitCode = ExitCode.USAGE) -> None:
        super().__init__(message)
        self.code = code


def set_json_errors(enabled: bool) -> None:
    """Turn the structured stderr error object on or off."""
    global _json_errors
    _json_errors = enabled


def classify(exc: BaseException) -> ExitCode:
    """Map an exception onto its exit code."""
    match exc:
        case CliError():
            return exc.code
        case UserNotFoundError():
            return ExitCode.NOT_FOUND
        case RateLimitedError():
            return ExitCode.RATE_LIMITED
        case TransportError():
            return ExitCode.TRANSPORT
        case ParseError() if _UNKNOWN_ID_MARKER in str(exc):
            return ExitCode.NOT_FOUND
        case ParseError() | GraphQLError():
            return ExitCode.BAD_SHAPE
        case ValueError():
            # coerce_universe() and extract_numeric_id() reject bad input.
            return ExitCode.USAGE
        case _:
            return ExitCode.BAD_SHAPE


def message_for(exc: BaseException) -> str:
    """A short human sentence describing the failure."""
    match exc:
        case RateLimitedError():
            return "Rate limited by SensCritique; try again later."
        case TransportError() if exc.status_code is not None:
            return f"SensCritique request failed (HTTP {exc.status_code})."
        case TransportError():
            return f"Could not reach SensCritique: {exc}"
        case ParseError() if _UNKNOWN_ID_MARKER in str(exc):
            return "Not found on SensCritique (unknown id?)."
        case GraphQLError():
            return f"SensCritique rejected the query: {exc}"
        case _:
            return str(exc)


def report(exc: BaseException) -> ExitCode:
    """Print ``exc`` on stderr in the configured shape and return its code."""
    code = classify(exc)
    message = message_for(exc)
    print(f"senscritique: {message}", file=sys.stderr)
    if _json_errors:
        payload = {"error": {"code": int(code), "kind": KIND[code], "message": message}}
        print(json.dumps(payload, ensure_ascii=False), file=sys.stderr)
    return code


def is_library_error(exc: BaseException) -> bool:
    """True for anything the error mapping knows how to describe."""
    return isinstance(exc, SensCritiqueError | CliError | ValueError)
