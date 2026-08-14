"""Analytics MCP server implementation."""

import logging
from typing import Any, Optional

from mcp.server import Server
from mcp.types import Tool
from pydantic import BaseModel, Field

from mcp_servers.common.database import get_database

logger = logging.getLogger(__name__)

app = Server("analytics-mcp-server")


class GetEmployeeInsightsParams(BaseModel):
    """Parameters for get_employee_insights tool."""

    employee_id: Optional[str] = Field(None, description="Filter by employee ID")
    department_id: Optional[str] = Field(None, description="Filter by department ID")
    compensation_band: Optional[str] = Field(None, description="Filter by compensation band")
    skill_assessment: Optional[str] = Field(None, description="Filter by skill assessment")
    limit: int = Field(default=100, ge=1, le=1000)


class GetUnifiedDataParams(BaseModel):
    """Parameters for get_unified_employee_finance tool."""

    employee_id: Optional[str] = Field(None, description="Filter by employee ID")
    department_id: Optional[str] = Field(None, description="Filter by department ID")
    limit: int = Field(default=100, ge=1, le=1000)


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools."""
    return [
        Tool(
            name="get_employee_insights",
            description="Get AI-generated employee insights and assessments",
            inputSchema=GetEmployeeInsightsParams.model_json_schema(),
        ),
        Tool(
            name="get_unified_employee_finance",
            description="Get unified view of employee and financial data",
            inputSchema=GetUnifiedDataParams.model_json_schema(),
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[Any]:
    """Execute an MCP tool."""
    logger.info(f"Calling tool: {name}", arguments=arguments)

    if name == "get_employee_insights":
        return await get_employee_insights(arguments)
    elif name == "get_unified_employee_finance":
        return await get_unified_employee_finance(arguments)
    else:
        raise ValueError(f"Unknown tool: {name}")


async def get_employee_insights(args: dict[str, Any]) -> list[dict[str, Any]]:
    """Get employee insights."""
    params = GetEmployeeInsightsParams(**args)
    db = get_database()

    conditions = ["1=1"]
    sql_params: list[Any] = []

    if params.employee_id:
        conditions.append("employee_id = %s")
        sql_params.append(params.employee_id)

    if params.department_id:
        conditions.append("department_id = %s")
        sql_params.append(params.department_id)

    if params.compensation_band:
        conditions.append("compensation_band = %s")
        sql_params.append(params.compensation_band.upper())

    if params.skill_assessment:
        conditions.append("skill_assessment = %s")
        sql_params.append(params.skill_assessment.upper())

    sql = f"""
        SELECT
            employee_id,
            full_name,
            department_name,
            job_title,
            tenure_days,
            skill_count,
            avg_skill_proficiency,
            salary_vs_dept_avg_pct,
            compensation_band,
            tenure_category,
            skill_assessment,
            generated_at
        FROM ai.employee_insights
        WHERE {' AND '.join(conditions)}
        ORDER BY full_name
        LIMIT %s
    """
    sql_params.append(params.limit)

    results = db.query(sql, tuple(sql_params))
    return results


async def get_unified_employee_finance(args: dict[str, Any]) -> list[dict[str, Any]]:
    """Get unified employee and finance data."""
    params = GetUnifiedDataParams(**args)
    db = get_database()

    conditions = ["1=1"]
    sql_params: list[Any] = []

    if params.employee_id:
        conditions.append("employee_id = %s")
        sql_params.append(params.employee_id)

    if params.department_id:
        conditions.append("department_id = %s")
        sql_params.append(params.department_id)

    sql = f"""
        SELECT
            employee_id,
            full_name,
            email,
            job_title,
            employment_status,
            tenure_days,
            department_name,
            salary,
            currency_code,
            skill_count,
            compensation_band,
            tenure_category,
            skill_assessment,
            dept_budget,
            dept_actual_spend,
            dept_variance_pct,
            dept_budget_status,
            pct_of_dept_budget
        FROM mart.unified_employee_finance
        WHERE {' AND '.join(conditions)}
        ORDER BY full_name
        LIMIT %s
    """
    sql_params.append(params.limit)

    results = db.query(sql, tuple(sql_params))
    return results


async def serve(port: int = 8102) -> None:
    """Start the Analytics MCP server."""
    from mcp.server.stdio import stdio_server

    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())
