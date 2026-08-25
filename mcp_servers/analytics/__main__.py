"""Analytics MCP server entry point."""

import asyncio
import logging
import os

from mcp_servers.analytics.server import serve
from mcp_servers.common.logging_config import setup_logging

logger = logging.getLogger(__name__)


def main() -> None:
    """Start the Analytics MCP server."""
    setup_logging("analytics-mcp-server")
    port = int(os.getenv("MCP_ANALYTICS_SERVER_PORT", "8102"))

    logger.info("Starting %s MCP server over stdio (configured port: %s)", "Analytics", port)
    asyncio.run(serve(port))


if __name__ == "__main__":
    main()
