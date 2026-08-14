# MCP Server API Documentation

## Overview

The unified data cloud exposes three MCP servers for agent integration:
- **Employee Server**: HCM data access
- **Finance Server**: Financial data access
- **Analytics Server**: AI-generated insights

All servers use the Model Context Protocol (MCP) for standardized agent communication.

## Authentication

All MCP servers require API key authentication.

```bash
# Set API key in environment
export MCP_API_KEY=your_api_key_here

# Or in .env file
MCP_API_KEY=your_api_key_here
MCP_AUTH_ENABLED=true
```

## Employee MCP Server

**Port**: 8100 (configurable via `MCP_EMPLOYEE_SERVER_PORT`)

### Tools

#### `get_employee`

Retrieve detailed employee information by ID.

**Parameters**:
```json
{
  "employee_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Response**:
```json
[{
  "employee_id": "550e8400-e29b-41d4-a716-446655440000",
  "full_name": "Jane Doe",
  "email": "jane.doe@company.com",
  "job_title": "Senior Software Engineer",
  "employment_status": "ACTIVE",
  "department_name": "Engineering",
  "tenure_days": 730,
  "salary": "125000.00",
  "currency_code": "USD"
}]
```

#### `search_employees`

Search for employees by name, email, department, or status.

**Parameters**:
```json
{
  "query": "jane",
  "department_id": "650e8400-e29b-41d4-a716-446655440000",
  "employment_status": "ACTIVE",
  "limit": 100
}
```

All parameters are optional. Omit to get all employees (up to limit).

**Response**:
```json
[{
  "employee_id": "550e8400-e29b-41d4-a716-446655440000",
  "full_name": "Jane Doe",
  "email": "jane.doe@company.com",
  "job_title": "Senior Software Engineer",
  "employment_status": "ACTIVE",
  "department_name": "Engineering",
  "tenure_days": 730,
  "salary": "125000.00",
  "currency_code": "USD"
}]
```

#### `get_org_hierarchy`

Retrieve organizational hierarchy with departments and headcount.

**Parameters**:
```json
{
  "department_id": "650e8400-e29b-41d4-a716-446655440000"
}
```

Omit `department_id` to get full organizational tree.

**Response**:
```json
[{
  "department_id": "650e8400-e29b-41d4-a716-446655440000",
  "department_name": "Engineering",
  "department_code": "ENG",
  "parent_department_id": null,
  "level": 1,
  "path": "Engineering",
  "head_count": 50,
  "actual_head_count": 45,
  "budget_amount": "5000000.00",
  "total_compensation": "6750000.00",
  "fiscal_year": 2024
}]
```

## Finance MCP Server

**Port**: 8101 (configurable via `MCP_FINANCE_SERVER_PORT`)

### Tools

#### `get_budget_variance`

Get budget vs actual variance analysis by department.

**Parameters**:
```json
{
  "department_id": "650e8400-e29b-41d4-a716-446655440000",
  "fiscal_year": 2024,
  "status": "OVER_BUDGET"
}
```

All parameters are optional.

**Response**:
```json
[{
  "department_id": "650e8400-e29b-41d4-a716-446655440000",
  "department_name": "Engineering",
  "department_code": "ENG",
  "fiscal_year": 2024,
  "budget_amount": "5000000.00",
  "actual_amount": "5250000.00",
  "variance_amount": "-250000.00",
  "variance_percent": "-5.00",
  "budget_status": "OVER_BUDGET"
}]
```

**Budget Status Values**:
- `ON_TRACK`: Actual spend < 90% of budget
- `AT_RISK`: Actual spend between 90-100% of budget
- `OVER_BUDGET`: Actual spend > 100% of budget

#### `get_transactions`

Query financial transactions with filters.

**Parameters**:
```json
{
  "department_id": "650e8400-e29b-41d4-a716-446655440000",
  "fiscal_year": 2024,
  "transaction_type": "EXPENSE",
  "limit": 100
}
```

**Transaction Types**:
- `PAYROLL`
- `EXPENSE`
- `REVENUE`
- `CAPITAL`
- `ADJUSTMENT`

**Response**:
```json
[{
  "transaction_id": "750e8400-e29b-41d4-a716-446655440000",
  "transaction_date": "2024-01-15",
  "transaction_type": "EXPENSE",
  "department_name": "Engineering",
  "net_amount": "15000.00",
  "currency_code": "USD",
  "description": "Cloud infrastructure costs",
  "posting_status": "POSTED",
  "fiscal_year": 2024,
  "fiscal_period": 1
}]
```

## Analytics MCP Server

**Port**: 8102 (configurable via `MCP_ANALYTICS_SERVER_PORT`)

### Tools

#### `get_employee_insights`

Get AI-generated employee insights and assessments.

**Parameters**:
```json
{
  "employee_id": "550e8400-e29b-41d4-a716-446655440000",
  "department_id": "650e8400-e29b-41d4-a716-446655440000",
  "compensation_band": "HIGH_EARNER",
  "skill_assessment": "HIGHLY_SKILLED",
  "limit": 100
}
```

All parameters are optional.

**Compensation Bands**:
- `LOW_EARNER`: Salary < 80% of department average
- `AVERAGE`: Salary between 80-120% of department average
- `HIGH_EARNER`: Salary > 120% of department average

**Skill Assessments**:
- `SKILL_GAP`: Skill count < 70% of department average
- `ADEQUATE`: Skill count between 70-130% of department average
- `HIGHLY_SKILLED`: Skill count > 130% of department average

**Response**:
```json
[{
  "employee_id": "550e8400-e29b-41d4-a716-446655440000",
  "full_name": "Jane Doe",
  "department_name": "Engineering",
  "job_title": "Senior Software Engineer",
  "tenure_days": 730,
  "skill_count": 8,
  "avg_skill_proficiency": 4.2,
  "salary_vs_dept_avg_pct": 15.5,
  "compensation_band": "HIGH_EARNER",
  "tenure_category": "ESTABLISHED",
  "skill_assessment": "HIGHLY_SKILLED",
  "generated_at": "2024-01-15T10:00:00Z"
}]
```

#### `get_unified_employee_finance`

Get unified view of employee and financial data.

**Parameters**:
```json
{
  "employee_id": "550e8400-e29b-41d4-a716-446655440000",
  "department_id": "650e8400-e29b-41d4-a716-446655440000",
  "limit": 100
}
```

**Response**:
```json
[{
  "employee_id": "550e8400-e29b-41d4-a716-446655440000",
  "full_name": "Jane Doe",
  "email": "jane.doe@company.com",
  "job_title": "Senior Software Engineer",
  "employment_status": "ACTIVE",
  "tenure_days": 730,
  "department_name": "Engineering",
  "salary": "125000.00",
  "currency_code": "USD",
  "skill_count": 8,
  "compensation_band": "HIGH_EARNER",
  "tenure_category": "ESTABLISHED",
  "skill_assessment": "HIGHLY_SKILLED",
  "dept_budget": "5000000.00",
  "dept_actual_spend": "4500000.00",
  "dept_variance_pct": "10.00",
  "dept_budget_status": "ON_TRACK",
  "pct_of_dept_budget": "2.50"
}]
```

## Error Handling

All MCP servers return errors in standard MCP format:

```json
{
  "error": {
    "code": "INVALID_PARAMS",
    "message": "Invalid employee_id format",
    "data": {
      "parameter": "employee_id",
      "expected": "UUID",
      "received": "12345"
    }
  }
}
```

**Common Error Codes**:
- `INVALID_PARAMS`: Invalid tool parameters
- `UNAUTHORIZED`: Missing or invalid API key
- `NOT_FOUND`: Resource not found
- `INTERNAL_ERROR`: Server error

## Rate Limiting

Current implementation has no rate limiting. For production deployment:
- Implement token bucket algorithm
- Limit: 1000 requests/minute per API key
- Return HTTP 429 when exceeded

## Example Usage

### Python Client

```python
import asyncio
from mcp import ClientSession
from mcp.client.stdio import stdio_client

async def query_employees():
    async with stdio_client(
        command="python",
        args=["-m", "mcp_servers.employee"]
    ) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            result = await session.call_tool(
                "search_employees",
                {"query": "jane", "limit": 5}
            )

            print(result)

asyncio.run(query_employees())
```

### Claude Desktop Integration

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "unified-data-cloud": {
      "command": "python",
      "args": ["-m", "mcp_servers.employee"],
      "env": {
        "MCP_API_KEY": "your_api_key_here"
      }
    }
  }
}
```

## Audit Logging

All tool invocations are logged to structured logs:

```json
{
  "timestamp": "2024-01-15T10:00:00Z",
  "server": "employee",
  "tool": "search_employees",
  "parameters": {"query": "jane", "limit": 5},
  "result_count": 3,
  "latency_ms": 45,
  "api_key_id": "key_abc123"
}
```

Logs are written to stdout in JSON format for ingestion by CloudWatch, Datadog, or similar.
