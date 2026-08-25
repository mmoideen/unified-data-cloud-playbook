"""Tests for the employee, finance, and analytics MCP servers."""

from typing import Any
from unittest.mock import MagicMock

import pytest

from mcp_servers.analytics import server as analytics_server
from mcp_servers.employee import server as employee_server
from mcp_servers.finance import server as finance_server


class RecordingDatabase:
    """Database double that records the SQL it is asked to run."""

    def __init__(self, rows: list[dict[str, Any]] | None = None) -> None:
        self.rows = rows if rows is not None else [{"ok": True}]
        self.calls: list[tuple[str, tuple[Any, ...] | None]] = []

    def query(self, sql: str, params: tuple[Any, ...] | None = None) -> list[dict[str, Any]]:
        """Record the query and return canned rows."""
        self.calls.append((sql, params))
        return self.rows

    @property
    def last_sql(self) -> str:
        """SQL of the most recent call."""
        return self.calls[-1][0]

    @property
    def last_params(self) -> tuple[Any, ...] | None:
        """Parameters of the most recent call."""
        return self.calls[-1][1]


@pytest.fixture
def employee_db(monkeypatch: pytest.MonkeyPatch) -> RecordingDatabase:
    """Patch the employee server's database accessor."""
    db = RecordingDatabase()
    monkeypatch.setattr(employee_server, "get_database", lambda: db)
    return db


@pytest.fixture
def finance_db(monkeypatch: pytest.MonkeyPatch) -> RecordingDatabase:
    """Patch the finance server's database accessor."""
    db = RecordingDatabase()
    monkeypatch.setattr(finance_server, "get_database", lambda: db)
    return db


@pytest.fixture
def analytics_db(monkeypatch: pytest.MonkeyPatch) -> RecordingDatabase:
    """Patch the analytics server's database accessor."""
    db = RecordingDatabase()
    monkeypatch.setattr(analytics_server, "get_database", lambda: db)
    return db


class TestToolCatalogues:
    """Every server must advertise its tools with a JSON schema."""

    @pytest.mark.parametrize(
        ("module", "expected"),
        [
            (employee_server, {"get_employee", "search_employees", "get_org_hierarchy"}),
            (finance_server, {"get_budget_variance", "get_transactions"}),
            (
                analytics_server,
                {"get_employee_insights", "get_unified_employee_finance"},
            ),
        ],
    )
    async def test_list_tools(self, module: Any, expected: set[str]) -> None:
        """Tool names and schemas are exposed."""
        tools = await module.list_tools()

        assert {tool.name for tool in tools} == expected
        for tool in tools:
            assert tool.inputSchema["type"] == "object"


class TestEmployeeServer:
    """Tests for the employee tools."""

    async def test_call_tool_dispatches(self, employee_db: RecordingDatabase) -> None:
        """Each tool name routes to its handler."""
        await employee_server.call_tool("search_employees", {})

        assert "FROM hcm.employees" in employee_db.last_sql

    async def test_call_tool_rejects_unknown_name(self, employee_db: RecordingDatabase) -> None:
        """Unknown tools raise."""
        with pytest.raises(ValueError, match="Unknown tool"):
            await employee_server.call_tool("nope", {})

    async def test_get_employee_by_id(self, employee_db: RecordingDatabase) -> None:
        """A valid UUID is passed through as a bound parameter."""
        employee_id = "3f0f2c3e-9c3a-4f0b-9c1e-1d1f0a2b3c4d"

        result = await employee_server.call_tool("get_employee", {"employee_id": employee_id})

        assert result == employee_db.rows
        assert employee_db.last_params == (employee_id,)

    async def test_get_employee_rejects_invalid_uuid(self, employee_db: RecordingDatabase) -> None:
        """A malformed id returns an error payload instead of raising."""
        result = await employee_server.get_employee({"employee_id": "not-a-uuid"})

        assert result == [{"error": "Invalid employee_id format"}]
        assert employee_db.calls == []

    async def test_search_employees_builds_filters(self, employee_db: RecordingDatabase) -> None:
        """Every filter contributes a bound parameter, never inline SQL."""
        await employee_server.search_employees(
            {
                "query": "ann",
                "department_id": "dept-1",
                "employment_status": "active",
                "limit": 10,
            }
        )

        assert employee_db.last_params == ("%ann%", "%ann%", "dept-1", "ACTIVE", 10)
        assert "ILIKE %s" in employee_db.last_sql

    async def test_org_hierarchy_scoped_to_department(self, employee_db: RecordingDatabase) -> None:
        """The subtree query escapes its literal percent sign for psycopg2."""
        await employee_server.get_org_hierarchy({"department_id": "dept-1"})

        assert "LIKE %s || '%%'" in employee_db.last_sql
        assert employee_db.last_params == ("dept-1",)

    async def test_org_hierarchy_full_tree(self, employee_db: RecordingDatabase) -> None:
        """Without a department the full tree is returned unparameterised."""
        await employee_server.get_org_hierarchy({})

        assert employee_db.last_params is None
        assert "LIKE" not in employee_db.last_sql


class TestFinanceServer:
    """Tests for the finance tools."""

    async def test_call_tool_rejects_unknown_name(self, finance_db: RecordingDatabase) -> None:
        """Unknown tools raise."""
        with pytest.raises(ValueError, match="Unknown tool"):
            await finance_server.call_tool("nope", {})

    async def test_budget_variance_without_filters(self, finance_db: RecordingDatabase) -> None:
        """No filters means no bound parameters."""
        await finance_server.call_tool("get_budget_variance", {})

        assert finance_db.last_params is None
        assert "FROM finance.budget_variance" in finance_db.last_sql

    async def test_budget_variance_with_filters(self, finance_db: RecordingDatabase) -> None:
        """Filters are normalised and bound."""
        await finance_server.get_budget_variance(
            {"department_id": "dept-1", "fiscal_year": 2025, "status": "over"}
        )

        assert finance_db.last_params == ("dept-1", 2025, "OVER")

    async def test_transactions_with_filters(self, finance_db: RecordingDatabase) -> None:
        """The limit is always the final bound parameter."""
        await finance_server.call_tool(
            "get_transactions",
            {"department_id": "dept-1", "fiscal_year": 2025, "transaction_type": "expense"},
        )

        assert finance_db.last_params == ("dept-1", 2025, "EXPENSE", 100)


class TestAnalyticsServer:
    """Tests for the analytics tools."""

    async def test_call_tool_rejects_unknown_name(self, analytics_db: RecordingDatabase) -> None:
        """Unknown tools raise."""
        with pytest.raises(ValueError, match="Unknown tool"):
            await analytics_server.call_tool("nope", {})

    async def test_employee_insights_with_filters(self, analytics_db: RecordingDatabase) -> None:
        """Insight filters are normalised to upper case where categorical."""
        await analytics_server.call_tool(
            "get_employee_insights",
            {
                "employee_id": "emp-1",
                "department_id": "dept-1",
                "compensation_band": "above",
                "skill_assessment": "expert",
                "limit": 5,
            },
        )

        assert analytics_db.last_params == ("emp-1", "dept-1", "ABOVE", "EXPERT", 5)
        assert "FROM ai.employee_insights" in analytics_db.last_sql

    async def test_unified_view_defaults(self, analytics_db: RecordingDatabase) -> None:
        """The unified view applies the default limit."""
        await analytics_server.call_tool("get_unified_employee_finance", {})

        assert analytics_db.last_params == (100,)
        assert "FROM mart.unified_employee_finance" in analytics_db.last_sql


class TestServe:
    """The servers speak MCP over stdio."""

    @pytest.mark.parametrize("module", [employee_server, finance_server, analytics_server])
    async def test_serve_runs_over_stdio(
        self, module: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """serve() wires the app to the stdio streams."""
        run = MagicMock()

        async def fake_run(*args: Any, **kwargs: Any) -> None:
            run(*args, **kwargs)

        class FakeStdio:
            async def __aenter__(self) -> tuple[str, str]:
                return "read", "write"

            async def __aexit__(self, *args: Any) -> None:
                return None

        monkeypatch.setattr("mcp.server.stdio.stdio_server", lambda: FakeStdio())
        monkeypatch.setattr(module.app, "run", fake_run)

        await module.serve()

        assert run.call_args.args[:2] == ("read", "write")
