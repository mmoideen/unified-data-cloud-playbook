"""Employee MCP server entry point."""

import asyncio
import logging
import os

from mcp_servers.common.logging_config import setup_logging
from mcp_servers.employee.server import serve

logger = logging.getLogger(__name__)


def main() -> None:
    """Start the Employee MCP server."""
    setup_logging("employee-mcp-server")
    port = int(os.getenv("MCP_EMPLOYEE_SERVER_PORT", "8100"))

    logger.info("Starting %s MCP server over stdio (configured port: %s)", "Employee", port)
    asyncio.run(serve(port))


if __name__ == "__main__":
    main()
