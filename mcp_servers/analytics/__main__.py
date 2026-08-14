"""Analytics MCP server entry point."""

import asyncio
import logging
import os

from mcp_servers.common.logging_config import setup_logging
from mcp_servers.analytics.server import serve

logger = logging.getLogger(__name__)


def main() -> None:
    """Start the Analytics MCP server."""
    setup_logging("analytics-mcp-server")
    port = int(os.getenv("MCP_ANALYTICS_SERVER_PORT", "8102"))

    logger.info(f"Starting Analytics MCP server on port {port}")
    asyncio.run(serve(port))


if __name__ == "__main__":
    main()
