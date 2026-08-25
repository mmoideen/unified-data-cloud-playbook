"""Tests for structured logging configuration."""

import logging

import pytest

from mcp_servers.common.logging_config import _resolve_level, setup_logging


class TestResolveLevel:
    """Tests for log level resolution."""

    @pytest.mark.parametrize(
        ("name", "expected"),
        [
            ("debug", logging.DEBUG),
            ("INFO", logging.INFO),
            ("warning", logging.WARNING),
            ("ERROR", logging.ERROR),
            ("CRITICAL", logging.CRITICAL),
        ],
    )
    def test_known_levels(self, name: str, expected: int) -> None:
        """Known level names map to their numeric value."""
        assert _resolve_level(name) == expected

    def test_unknown_level_falls_back_to_info(self) -> None:
        """An unknown level name does not raise."""
        assert _resolve_level("not-a-level") == logging.INFO


class TestSetupLogging:
    """Tests for setup_logging."""

    def test_json_format_sets_root_level(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The root logger level follows LOG_LEVEL."""
        monkeypatch.setenv("LOG_LEVEL", "DEBUG")
        monkeypatch.setenv("LOG_FORMAT", "json")

        setup_logging("test-service")

        assert logging.getLogger().level == logging.DEBUG

    def test_console_format_and_explicit_level(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """An explicit level argument wins over the environment."""
        monkeypatch.setenv("LOG_LEVEL", "DEBUG")
        monkeypatch.setenv("LOG_FORMAT", "console")

        setup_logging("test-service", log_level="WARNING")

        assert logging.getLogger().level == logging.WARNING

    def test_invalid_level_defaults_to_info(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """An invalid LOG_LEVEL does not crash startup."""
        monkeypatch.setenv("LOG_LEVEL", "LOUD")

        setup_logging("test-service")

        assert logging.getLogger().level == logging.INFO
