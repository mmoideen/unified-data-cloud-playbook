"""Finance MCP server implementation."""

import logging
from typing import Any, Optional

from mcp.server import Server
from mcp.types import Tool
from pydantic import BaseModel, Field

from mcp_servers.common.database import get_database

logger = logging.getLogger(__name__)

app = Server("finance-mcp-server")


class GetBudgetVarianceParams(BaseModel):
    """Parameters for get_budget_variance tool."""

    department_id: Optional[str] = Field(None, description="Filter by department ID")
    fiscal_year: Optional[int] = Field(None, description="Filter by fiscal year")
    status: Optional[str] = Field(None, description="Filter by budget status")


class GetTransactionsParams(BaseModel):
    """Parameters for get_transactions tool."""

    department_id: Optional[str] = Field(None, description="Filter by department ID")
    fiscal_year: Optional[int] = Field(None, description="Filter by fiscal year")
    transaction_type: Optional[str] = Field(None, description="Filter by transaction type")
    limit: int = Field(default=100, ge=1, le=1000)


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools."""
    return [
        Tool(
            name="get_budget_variance",
            description="Get budget vs actual variance analysis by department",
            inputSchema=GetBudgetVarianceParams.model_json_schema(),
        ),
        Tool(
            name="get_transactions",
            description="Query financial transactions with filters",
            inputSchema=GetTransactionsParams.model_json_schema(),
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[Any]:
    """Execute an MCP tool."""
    logger.info(f"Calling tool: {name}", arguments=arguments)

    if name == "get_budget_variance":
        return await get_budget_variance(arguments)
    elif name == "get_transactions":
        return await get_transactions(arguments)
    else:
        raise ValueError(f"Unknown tool: {name}")


async def get_budget_variance(args: dict[str, Any]) -> list[dict[str, Any]]:
    """Get budget variance analysis."""
    params = GetBudgetVarianceParams(**args)
    db = get_database()

    conditions = ["1=1"]
    sql_params: list[Any] = []

    if params.department_id:
        conditions.append("department_id = %s")
        sql_params.append(params.department_id)

    if params.fiscal_year:
        conditions.append("fiscal_year = %s")
        sql_params.append(params.fiscal_year)

    if params.status:
        conditions.append("budget_status = %s")
        sql_params.append(params.status.upper())

    sql = f"""
        SELECT
            department_id,
            department_name,
            department_code,
            fiscal_year,
            budget_amount,
            actual_amount,
            variance_amount,
            variance_percent,
            budget_status
        FROM finance.budget_variance
        WHERE {' AND '.join(conditions)}
        ORDER BY fiscal_year DESC, department_name
    """

    results = db.query(sql, tuple(sql_params) if sql_params else None)
    return results


async def get_transactions(args: dict[str, Any]) -> list[dict[str, Any]]:
    """Get financial transactions."""
    params = GetTransactionsParams(**args)
    db = get_database()

    conditions = ["1=1"]
    sql_params: list[Any] = []

    if params.department_id:
        conditions.append("department_id = %s")
        sql_params.append(params.department_id)

    if params.fiscal_year:
        conditions.append("fiscal_year = %s")
        sql_params.append(params.fiscal_year)

    if params.transaction_type:
        conditions.append("transaction_type = %s")
        sql_params.append(params.transaction_type.upper())

    sql = f"""
        SELECT
            transaction_id,
            transaction_date,
            transaction_type,
            department_name,
            net_amount,
            currency_code,
            description,
            posting_status,
            fiscal_year,
            fiscal_period
        FROM finance.transactions
        WHERE {' AND '.join(conditions)}
        ORDER BY transaction_date DESC
        LIMIT %s
    """
    sql_params.append(params.limit)

    results = db.query(sql, tuple(sql_params))
    return results


async def serve(port: int = 8101) -> None:
    """Start the Finance MCP server."""
    from mcp.server.stdio import stdio_server

    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())
