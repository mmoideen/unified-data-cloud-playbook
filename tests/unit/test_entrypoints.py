"""Tests for the MCP server entry points."""

from types import ModuleType
from typing import Any
from unittest.mock import MagicMock

import pytest

from mcp_servers.analytics import __main__ as analytics_main
from mcp_servers.employee import __main__ as employee_main
from mcp_servers.finance import __main__ as finance_main


@pytest.mark.parametrize(
    ("module", "port_env", "default_port"),
    [
        (employee_main, "MCP_EMPLOYEE_SERVER_PORT", 8100),
        (finance_main, "MCP_FINANCE_SERVER_PORT", 8101),
        (analytics_main, "MCP_ANALYTICS_SERVER_PORT", 8102),
    ],
)
class TestMain:
    """Each entry point configures logging and serves over stdio."""

    def test_uses_default_port(
        self,
        module: ModuleType,
        port_env: str,
        default_port: int,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Without configuration the documented default port is used."""
        monkeypatch.delenv(port_env, raising=False)
        serve = MagicMock()
        run = MagicMock()
        monkeypatch.setattr(module, "serve", serve)
        monkeypatch.setattr(module.asyncio, "run", lambda coro: run(coro))

        module.main()

        serve.assert_called_once_with(default_port)
        run.assert_called_once()

    def test_honours_port_override(
        self,
        module: ModuleType,
        port_env: str,
        default_port: int,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The port can be overridden from the environment."""
        monkeypatch.setenv(port_env, "9999")
        serve = MagicMock()
        monkeypatch.setattr(module, "serve", serve)
        monkeypatch.setattr(module.asyncio, "run", lambda coro: None)

        module.main()

        serve.assert_called_once_with(9999)

    def test_configures_logging(
        self,
        module: ModuleType,
        port_env: str,
        default_port: int,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Structured logging is set up before serving."""
        setup_logging = MagicMock()
        monkeypatch.setattr(module, "setup_logging", setup_logging)
        monkeypatch.setattr(module, "serve", MagicMock())
        monkeypatch.setattr(module.asyncio, "run", lambda coro: None)

        module.main()

        assert setup_logging.call_count == 1
        assert isinstance(setup_logging.call_args.args[0], str)


def test_serve_coroutine_is_awaited(monkeypatch: pytest.MonkeyPatch) -> None:
    """asyncio.run receives the coroutine returned by serve()."""
    received: list[Any] = []
    monkeypatch.setattr(employee_main.asyncio, "run", received.append)
    monkeypatch.setattr(employee_main, "setup_logging", MagicMock())

    employee_main.main()

    assert len(received) == 1
    received[0].close()
