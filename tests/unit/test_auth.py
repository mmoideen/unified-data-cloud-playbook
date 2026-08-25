"""Tests for MCP server authentication helpers."""

import pytest

from mcp_servers.common.auth import AuthMiddleware, verify_api_key


class TestVerifyApiKey:
    """Tests for the verify_api_key helper."""

    def test_returns_true_when_auth_disabled(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Auth bypass is honoured when explicitly disabled."""
        monkeypatch.setenv("MCP_AUTH_ENABLED", "false")
        monkeypatch.delenv("MCP_API_KEY", raising=False)

        assert verify_api_key("anything") is True

    def test_returns_false_when_key_not_configured(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A missing server-side key rejects every request."""
        monkeypatch.setenv("MCP_AUTH_ENABLED", "true")
        monkeypatch.delenv("MCP_API_KEY", raising=False)

        assert verify_api_key("secret") is False

    def test_accepts_matching_key(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A matching key is accepted."""
        monkeypatch.setenv("MCP_AUTH_ENABLED", "true")
        monkeypatch.setenv("MCP_API_KEY", "secret")

        assert verify_api_key("secret") is True

    def test_rejects_mismatched_key(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A mismatched key is rejected."""
        monkeypatch.setenv("MCP_AUTH_ENABLED", "true")
        monkeypatch.setenv("MCP_API_KEY", "secret")

        assert verify_api_key("wrong") is False

    def test_defaults_to_auth_enabled(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Authentication is enabled unless opted out."""
        monkeypatch.delenv("MCP_AUTH_ENABLED", raising=False)
        monkeypatch.setenv("MCP_API_KEY", "secret")

        assert verify_api_key("wrong") is False


class TestAuthMiddleware:
    """Tests for the AuthMiddleware class."""

    def test_verify_returns_true_when_disabled(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Disabled auth short-circuits verification."""
        monkeypatch.setenv("MCP_AUTH_ENABLED", "false")

        assert AuthMiddleware().verify("anything") is True

    def test_verify_requires_configured_key(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Verification fails when no key is configured."""
        monkeypatch.setenv("MCP_AUTH_ENABLED", "true")
        monkeypatch.delenv("MCP_API_KEY", raising=False)

        assert AuthMiddleware().verify("secret") is False

    def test_explicit_key_takes_precedence(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A constructor key overrides the environment."""
        monkeypatch.setenv("MCP_AUTH_ENABLED", "true")
        monkeypatch.setenv("MCP_API_KEY", "from-env")
        middleware = AuthMiddleware(api_key="explicit")

        assert middleware.verify("explicit") is True
        assert middleware.verify("from-env") is False

    def test_reads_key_from_environment(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The environment key is used when none is passed."""
        monkeypatch.setenv("MCP_AUTH_ENABLED", "true")
        monkeypatch.setenv("MCP_API_KEY", "from-env")

        assert AuthMiddleware().verify("from-env") is True
