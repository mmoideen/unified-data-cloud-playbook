"""Finance MCP server entry point."""

import asyncio
import logging
import os

from mcp_servers.common.logging_config import setup_logging
from mcp_servers.finance.server import serve

logger = logging.getLogger(__name__)


def main() -> None:
    """Start the Finance MCP server."""
    setup_logging("finance-mcp-server")
    port = int(os.getenv("MCP_FINANCE_SERVER_PORT", "8101"))

    logger.info("Starting %s MCP server over stdio (configured port: %s)", "Finance", port)
    asyncio.run(serve(port))


if __name__ == "__main__":
    main()
