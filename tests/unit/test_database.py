"""Tests for the database wrapper used by the MCP servers."""

from typing import Any
from unittest.mock import MagicMock

import psycopg2
import pytest

from mcp_servers.common import database as database_module
from mcp_servers.common.database import Database, DatabaseSettings, get_database


def _mock_connection(rows: list[dict[str, Any]] | None = None, rowcount: int = 0) -> MagicMock:
    """Build a psycopg2-like connection mock."""
    cursor = MagicMock()
    cursor.fetchall.return_value = rows or []
    cursor.rowcount = rowcount
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cursor
    return conn


class TestDatabaseSettings:
    """Tests for settings and connection strings."""

    def test_connection_string_contains_all_parts(self) -> None:
        """The libpq connection string is assembled from the settings."""
        settings = DatabaseSettings(
            database_host="db.internal",
            database_port=6543,
            database_name="udc",
            database_user="reader",
            database_password="pw",
        )

        assert settings.connection_string == (
            "host=db.internal port=6543 dbname=udc user=reader password=pw"
        )


class TestDatabase:
    """Tests for connect/query/execute behaviour."""

    def test_connect_and_disconnect(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Connecting stores a connection and disconnecting clears it."""
        conn = _mock_connection()
        monkeypatch.setattr(psycopg2, "connect", MagicMock(return_value=conn))
        db = Database(DatabaseSettings())

        db.connect()
        assert db._conn is conn

        db.disconnect()
        conn.close.assert_called_once()
        assert db._conn is None

    def test_disconnect_without_connection_is_noop(self) -> None:
        """Disconnecting an unconnected database is safe."""
        Database(DatabaseSettings()).disconnect()

    def test_connect_reraises_driver_errors(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Driver errors are logged and propagated."""
        monkeypatch.setattr(
            psycopg2, "connect", MagicMock(side_effect=psycopg2.OperationalError("boom"))
        )

        with pytest.raises(psycopg2.OperationalError):
            Database(DatabaseSettings()).connect()

    def test_query_connects_lazily_and_returns_dicts(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """query() connects on first use and materialises rows as dicts."""
        conn = _mock_connection(rows=[{"employee_id": "1"}])
        monkeypatch.setattr(psycopg2, "connect", MagicMock(return_value=conn))
        db = Database(DatabaseSettings())

        results = db.query("SELECT 1 WHERE x = %s", ("a",))

        assert results == [{"employee_id": "1"}]
        cursor = conn.cursor.return_value.__enter__.return_value
        cursor.execute.assert_called_once_with("SELECT 1 WHERE x = %s", ("a",))

    def test_query_passes_empty_params_by_default(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Omitted parameters become an empty tuple."""
        conn = _mock_connection()
        monkeypatch.setattr(psycopg2, "connect", MagicMock(return_value=conn))
        db = Database(DatabaseSettings())

        db.query("SELECT 1")

        cursor = conn.cursor.return_value.__enter__.return_value
        cursor.execute.assert_called_once_with("SELECT 1", ())

    def test_query_propagates_errors(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Query failures propagate to the caller."""
        conn = _mock_connection()
        conn.cursor.return_value.__enter__.return_value.execute.side_effect = (
            psycopg2.ProgrammingError("bad sql")
        )
        monkeypatch.setattr(psycopg2, "connect", MagicMock(return_value=conn))

        with pytest.raises(psycopg2.ProgrammingError):
            Database(DatabaseSettings()).query("SELECT")

    def test_execute_commits_and_returns_rowcount(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Successful writes are committed."""
        conn = _mock_connection(rowcount=3)
        monkeypatch.setattr(psycopg2, "connect", MagicMock(return_value=conn))

        affected = Database(DatabaseSettings()).execute("DELETE FROM t")

        assert affected == 3
        conn.commit.assert_called_once()

    def test_execute_rolls_back_on_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Failed writes roll back the transaction."""
        conn = _mock_connection()
        conn.cursor.return_value.__enter__.return_value.execute.side_effect = (
            psycopg2.IntegrityError("conflict")
        )
        monkeypatch.setattr(psycopg2, "connect", MagicMock(return_value=conn))

        with pytest.raises(psycopg2.IntegrityError):
            Database(DatabaseSettings()).execute("INSERT INTO t VALUES (1)")

        conn.rollback.assert_called_once()

    def test_context_manager_connects_and_disconnects(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The context manager owns the connection lifecycle."""
        conn = _mock_connection()
        monkeypatch.setattr(psycopg2, "connect", MagicMock(return_value=conn))

        with Database(DatabaseSettings()) as db:
            assert db._conn is conn

        conn.close.assert_called_once()


class TestGetDatabase:
    """Tests for the module-level singleton."""

    def test_returns_same_instance(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Repeated calls reuse a single Database instance."""
        monkeypatch.setattr(database_module, "_db_instance", None)

        assert get_database() is get_database()
