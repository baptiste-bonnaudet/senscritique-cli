"""Shared unit-test fixtures.

The suite is offline: commands run through Typer's ``CliRunner`` against a
fake library client returning real model objects, so a failure points at CLI
code rather than at the library's transport or parsing.

A typical test::

    def test_search_table(invoke, fake, snapshot):
        fake.returns["search"] = [work(id=1, title="Dune")]
        result = invoke("search", "dune")
        assert result.exit_code == 0
        assert result.stdout == snapshot
        assert fake.call("search").kwargs["limit"] == 20
"""

from __future__ import annotations

import inspect
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

import pytest
from senscritique import SensCritiqueSync
from typer.testing import CliRunner, Result

from senscritique_cli import client as client_module
from senscritique_cli import logger as logger_module
from senscritique_cli import render as render_module
from senscritique_cli.app import app

ENV_VARS = ("SENSCRITIQUE_USER", "SENSCRITIQUE_UNIVERSE", "SENSCRITIQUE_RATE_LIMIT")


@dataclass(frozen=True)
class Call:
    """One recorded call on the fake client."""

    method: str
    args: tuple[Any, ...] = ()
    kwargs: dict[str, Any] = field(default_factory=dict)


class FakeSensCritique:
    """Stand-in for :class:`SensCritiqueSync`.

    Every library method is available; queue what it should return in
    ``returns``, keyed by method name. Queue an exception instance to have the
    call raise it. Calls are recorded in ``calls``.
    """

    def __init__(self) -> None:
        self.returns: dict[str, Any] = {}
        self.calls: list[Call] = []

    def __enter__(self) -> FakeSensCritique:
        return self

    def __exit__(self, *exc_info: object) -> None:
        return None

    def __getattr__(self, name: str) -> Callable[..., Any]:
        if name.startswith("_"):
            raise AttributeError(name)
        if not hasattr(SensCritiqueSync, name):
            raise AttributeError(f"the library has no method {name!r}")

        signature = inspect.signature(getattr(SensCritiqueSync, name))

        def call(*args: Any, **kwargs: Any) -> Any:
            signature.bind(None, *args, **kwargs)
            self.calls.append(Call(name, args, kwargs))
            if name not in self.returns:
                raise AssertionError(
                    f"the command called {name}() but the test queued no "
                    f"result: set fake.returns[{name!r}]"
                )
            result = self.returns[name]
            if isinstance(result, BaseException):
                raise result
            return result

        return call

    def call(self, method: str) -> Call:
        """The first recorded call to ``method``."""
        for recorded in self.calls:
            if recorded.method == method:
                return recorded
        raise AssertionError(f"{method}() was never called")

    @property
    def methods(self) -> list[str]:
        return [recorded.method for recorded in self.calls]


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """No ambient SENSCRITIQUE_* configuration leaks into a test."""
    for name in ENV_VARS:
        monkeypatch.delenv(name, raising=False)


@pytest.fixture(autouse=True)
def quiet_logging() -> Iterator[None]:
    """Reset the library log wiring between tests."""
    logger_module.configure_logging()
    yield
    logger_module.configure_logging()


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> FakeSensCritique:
    """Replace the real client everywhere a command might reach for it."""
    fake_client = FakeSensCritique()

    def build_client() -> FakeSensCritique:
        return fake_client

    monkeypatch.setattr(client_module, "build_client", build_client)
    for name, module in list(sys.modules.items()):
        if name.startswith("senscritique_cli.") and hasattr(module, "build_client"):
            monkeypatch.setattr(module, "build_client", build_client)
    return fake_client


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


@pytest.fixture
def invoke(runner: CliRunner) -> Callable[..., Result]:
    """Run the real CLI: ``invoke("search", "dune", "-f", "json")``."""

    def run(*args: str) -> Result:
        return runner.invoke(app, list(args))

    return run


@pytest.fixture
def tty(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pretend stdout is a terminal, so tables render with Rich."""
    monkeypatch.setattr(render_module, "_is_tty", lambda stream: True)
    monkeypatch.setenv("COLUMNS", "100")
