"""Employee MCP server implementation."""

import logging
from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from mcp.server import Server
from mcp.types import Tool
from pydantic import BaseModel, Field

from mcp_servers.common.database import get_database
from packages.schemas.employee import Employee

logger = logging.getLogger(__name__)

app = Server("employee-mcp-server")


class GetEmployeeParams(BaseModel):
    """Parameters for get_employee tool."""

    employee_id: str = Field(..., description="Employee ID (UUID)")


class SearchEmployeesParams(BaseModel):
    """Parameters for search_employees tool."""

    query: Optional[str] = Field(None, description="Search query for name or email")
    department_id: Optional[str] = Field(None, description="Filter by department ID")
    employment_status: Optional[str] = Field(None, description="Filter by employment status")
    limit: int = Field(default=100, ge=1, le=1000, description="Maximum results to return")


class GetOrgHierarchyParams(BaseModel):
    """Parameters for get_org_hierarchy tool."""

    department_id: Optional[str] = Field(None, description="Root department ID (null for full tree)")


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools."""
    return [
        Tool(
            name="get_employee",
            description="Retrieve detailed employee information by ID",
            inputSchema=GetEmployeeParams.model_json_schema(),
        ),
        Tool(
            name="search_employees",
            description="Search for employees by name, email, department, or status",
            inputSchema=SearchEmployeesParams.model_json_schema(),
        ),
        Tool(
            name="get_org_hierarchy",
            description="Retrieve organizational hierarchy with departments and headcount",
            inputSchema=GetOrgHierarchyParams.model_json_schema(),
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[Any]:
    """Execute an MCP tool."""
    logger.info(f"Calling tool: {name}", arguments=arguments)

    if name == "get_employee":
        return await get_employee(arguments)
    elif name == "search_employees":
        return await search_employees(arguments)
    elif name == "get_org_hierarchy":
        return await get_org_hierarchy(arguments)
    else:
        raise ValueError(f"Unknown tool: {name}")


async def get_employee(args: dict[str, Any]) -> list[dict[str, Any]]:
    """Get employee by ID."""
    params = GetEmployeeParams(**args)
    db = get_database()

    try:
        employee_id = UUID(params.employee_id)
    except ValueError:
        return [{"error": "Invalid employee_id format"}]

    sql = """
        SELECT
            employee_id,
            first_name,
            last_name,
            full_name,
            email,
            phone,
            hire_date,
            termination_date,
            employment_status,
            tenure_days,
            job_title,
            department_id,
            department_name,
            department_code,
            manager_id,
            location_id,
            salary,
            currency_code,
            employment_type,
            work_schedule,
            created_at,
            updated_at
        FROM hcm.employees
        WHERE employee_id = %s
    """

    results = db.query(sql, (str(employee_id),))
    return results


async def search_employees(args: dict[str, Any]) -> list[dict[str, Any]]:
    """Search for employees."""
    params = SearchEmployeesParams(**args)
    db = get_database()

    conditions = ["1=1"]
    sql_params: list[Any] = []

    if params.query:
        conditions.append("(full_name ILIKE %s OR email ILIKE %s)")
        search_pattern = f"%{params.query}%"
        sql_params.extend([search_pattern, search_pattern])

    if params.department_id:
        conditions.append("department_id = %s")
        sql_params.append(params.department_id)

    if params.employment_status:
        conditions.append("employment_status = %s")
        sql_params.append(params.employment_status.upper())

    sql = f"""
        SELECT
            employee_id,
            full_name,
            email,
            job_title,
            employment_status,
            department_name,
            tenure_days,
            salary,
            currency_code
        FROM hcm.employees
        WHERE {' AND '.join(conditions)}
        ORDER BY full_name
        LIMIT %s
    """
    sql_params.append(params.limit)

    results = db.query(sql, tuple(sql_params))
    return results


async def get_org_hierarchy(args: dict[str, Any]) -> list[dict[str, Any]]:
    """Get organizational hierarchy."""
    params = GetOrgHierarchyParams(**args)
    db = get_database()

    if params.department_id:
        sql = """
            SELECT
                department_id,
                department_name,
                department_code,
                parent_department_id,
                level,
                path,
                head_count,
                actual_head_count,
                budget_amount,
                total_compensation,
                fiscal_year
            FROM hcm.org_hierarchy
            WHERE id_path LIKE %s || '%'
            ORDER BY id_path
        """
        results = db.query(sql, (params.department_id,))
    else:
        sql = """
            SELECT
                department_id,
                department_name,
                department_code,
                parent_department_id,
                level,
                path,
                head_count,
                actual_head_count,
                budget_amount,
                total_compensation,
                fiscal_year
            FROM hcm.org_hierarchy
            ORDER BY id_path
        """
        results = db.query(sql)

    return results


async def serve(port: int = 8100) -> None:
    """
    Start the Employee MCP server.

    Args:
        port: Port to listen on
    """
    from mcp.server.stdio import stdio_server

    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())
