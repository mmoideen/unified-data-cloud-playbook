"""Authentication and authorization utilities."""

import hmac
import logging
import os

logger = logging.getLogger(__name__)


def verify_api_key(api_key: str) -> bool:
    """
    Verify an API key against the configured key.

    Args:
        api_key: API key to verify

    Returns:
        True if valid, False otherwise
    """
    auth_enabled = os.getenv("MCP_AUTH_ENABLED", "true").lower() == "true"

    if not auth_enabled:
        logger.warning("API key authentication is disabled")
        return True

    expected_key = os.getenv("MCP_API_KEY")
    if not expected_key:
        logger.error("MCP_API_KEY environment variable not set")
        return False

    is_valid = hmac.compare_digest(api_key, expected_key)
    if not is_valid:
        logger.warning("Invalid API key provided")

    return is_valid


class AuthMiddleware:
    """Middleware for MCP server authentication."""

    def __init__(self, api_key: str | None = None) -> None:
        """
        Initialize auth middleware.

        Args:
            api_key: Expected API key (defaults to MCP_API_KEY env var)
        """
        self.auth_enabled = os.getenv("MCP_AUTH_ENABLED", "true").lower() == "true"
        self.api_key = api_key or os.getenv("MCP_API_KEY")

    def verify(self, provided_key: str) -> bool:
        """
        Verify a provided API key.

        Args:
            provided_key: API key to verify

        Returns:
            True if valid or auth disabled, False otherwise
        """
        if not self.auth_enabled:
            return True

        if not self.api_key:
            logger.error("API key not configured")
            return False

        return hmac.compare_digest(provided_key, self.api_key)
