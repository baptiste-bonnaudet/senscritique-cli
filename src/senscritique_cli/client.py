"""The boundary with the ``senscritique`` library.

The CLI owns no state (see ADR 0001): every default comes from a
``SENSCRITIQUE_*`` environment variable and flags override it. This module also
holds the universe spelling translation, since kebab-case is a CLI word and
``tvShow`` is an API word.
"""

from __future__ import annotations

import os
from enum import StrEnum
from typing import Final

from senscritique import RateLimit, SensCritiqueSync, Universe

from .errors import CliError, ExitCode

ENV_USER: Final = "SENSCRITIQUE_USER"
ENV_UNIVERSE: Final = "SENSCRITIQUE_UNIVERSE"
ENV_RATE_LIMIT: Final = "SENSCRITIQUE_RATE_LIMIT"


class UniverseChoice(StrEnum):
    """A universe as the CLI spells it, kebab-case rather than the API's camel.

    Mirrors the library's :class:`~senscritique.Universe`; the four universes
    the library does not map yet appear here automatically when it grows.
    """

    MOVIE = "movie"
    TV_SHOW = "tv-show"
    BOOK = "book"

    def to_library(self) -> Universe:
        return Universe(_TO_LIBRARY[self])

    @classmethod
    def from_library(cls, universe: Universe | str) -> UniverseChoice:
        return cls(_FROM_LIBRARY.get(str(universe), str(universe)))


_TO_LIBRARY: Final[dict[UniverseChoice, str]] = {
    UniverseChoice.MOVIE: Universe.MOVIE.value,
    UniverseChoice.TV_SHOW: Universe.TV_SHOW.value,
    UniverseChoice.BOOK: Universe.BOOK.value,
}

_FROM_LIBRARY: Final[dict[str, str]] = {v: k.value for k, v in _TO_LIBRARY.items()}


def universe_label(universe: Universe | str | None) -> str:
    """The CLI spelling of a universe, for display."""
    if universe is None:
        return ""
    return UniverseChoice.from_library(universe).value


def default_universe() -> UniverseChoice | None:
    """The universe from ``SENSCRITIQUE_UNIVERSE``, when set."""
    raw = os.getenv(ENV_UNIVERSE)
    if not raw:
        return None
    try:
        return UniverseChoice(raw.strip())
    except ValueError as exc:
        valid = ", ".join(u.value for u in UniverseChoice)
        raise CliError(
            f"{ENV_UNIVERSE} is {raw!r}, expected one of: {valid}", ExitCode.USAGE
        ) from exc


def resolve_universe(value: UniverseChoice | None) -> Universe:
    """The universe to query: the flag, else the environment, else movie.

    The library's own operations default to movie, and the CLI follows that
    rather than making every ranking and listing command carry a flag.
    """
    resolved = value or default_universe()
    if resolved is None:
        return Universe.MOVIE
    return resolved.to_library()


def default_user() -> str | None:
    """The username from ``SENSCRITIQUE_USER``, when set."""
    return os.getenv(ENV_USER) or None


def resolve_user(value: str | None) -> str:
    """The username to query: the argument, else the environment, else error."""
    resolved = value or default_user()
    if resolved is None:
        raise CliError(f"no username given; pass one or set {ENV_USER}", ExitCode.USAGE)
    return resolved


def rate_limit() -> RateLimit | None:
    """``SENSCRITIQUE_RATE_LIMIT`` as seconds between requests, 0 to disable."""
    raw = os.getenv(ENV_RATE_LIMIT)
    if raw is None or not raw.strip():
        return None
    try:
        interval = float(raw)
    except ValueError as exc:
        raise CliError(
            f"{ENV_RATE_LIMIT} is {raw!r}, expected a number of seconds",
            ExitCode.USAGE,
        ) from exc
    if interval < 0:
        raise CliError(
            f"{ENV_RATE_LIMIT} is {raw!r}, expected zero or more seconds",
            ExitCode.USAGE,
        )
    return RateLimit(min_interval=interval)


def build_client() -> SensCritiqueSync:
    """A configured client, to be used as a context manager."""
    return SensCritiqueSync(rate_limit=rate_limit())
