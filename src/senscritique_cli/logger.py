"""Keeps the library's logs, which it writes to stdout, off piped data."""

from __future__ import annotations

import logging
import sys
from typing import Final

from senscritique.logger import CustomJsonFormatter

LIBRARY_LOGGER: Final = "senscritique"
_SKIP_PREFIX: Final = "skipping"

_LEVELS: Final[tuple[int, ...]] = (logging.WARNING, logging.INFO, logging.DEBUG)

_logs_enabled = False


class SkipCounter(logging.Filter):
    """Counts skipped-item warnings, swallowing them when logs are off."""

    def __init__(self, *, passthrough: bool) -> None:
        super().__init__()
        self.count = 0
        self._passthrough = passthrough

    def filter(self, record: logging.LogRecord) -> bool:
        if record.getMessage().startswith(_SKIP_PREFIX):
            self.count += 1
            return self._passthrough
        return True


_counter = SkipCounter(passthrough=False)


def configure_logging(verbose: int = 0, log_json: bool = False) -> None:
    """Route the library's logs to stderr at the requested verbosity."""
    global _counter, _logs_enabled

    level = _LEVELS[min(verbose, len(_LEVELS) - 1)]
    _logs_enabled = verbose > 0 or log_json

    handler = logging.StreamHandler(sys.stderr)
    handler.setLevel(level)
    if log_json:
        # The library's own records, untouched, for piping into a log tool.
        handler.setFormatter(
            CustomJsonFormatter("%(timestamp)s %(level)s %(name)s %(message)s")
        )
    else:
        handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
    _counter = SkipCounter(passthrough=_logs_enabled)
    handler.addFilter(_counter)

    for name, existing in list(logging.root.manager.loggerDict.items()):
        if name != LIBRARY_LOGGER and not name.startswith(f"{LIBRARY_LOGGER}."):
            continue
        if isinstance(existing, logging.Logger):
            existing.handlers.clear()
            existing.setLevel(logging.NOTSET)
            existing.propagate = True

    root = logging.getLogger(LIBRARY_LOGGER)
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)
    root.propagate = False


def logs_enabled() -> bool:
    """True when logs are on, which means the progress bar must stay off."""
    return _logs_enabled


def skipped_count() -> int:
    """How many malformed items the library skipped during this run."""
    return _counter.count
