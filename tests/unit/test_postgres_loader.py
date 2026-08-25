"""Tests for the PostgreSQL loader."""

from typing import Any
from unittest.mock import MagicMock

import pandas as pd
import pytest

from pipelines.load import postgres_loader as loader_module
from pipelines.load.postgres_loader import PostgresLoader, validate_identifier

SQLITE_URL = "sqlite://"


class TestValidateIdentifier:
    """Tests for SQL identifier validation."""

    @pytest.mark.parametrize("value", ["employees", "hcm", "_id", "dim_employee2"])
    def test_accepts_bare_identifiers(self, value: str) -> None:
        """Plain identifiers are returned unchanged."""
        assert validate_identifier(value, "table name") == value

    @pytest.mark.parametrize(
        "value", ["employees; DROP TABLE x", "hcm.employees", "2bad", "", 'a" OR 1=1 --']
    )
    def test_rejects_unsafe_identifiers(self, value: str) -> None:
        """Anything that could break out of the statement is rejected."""
        with pytest.raises(ValueError, match="Invalid table name"):
            validate_identifier(value, "table name")


class TestLifecycle:
    """Tests for connect/disconnect."""

    def test_connect_and_disconnect(self) -> None:
        """The engine is created on connect and dropped on disconnect."""
        loader = PostgresLoader(SQLITE_URL)

        loader.connect()
        assert loader.engine is not None

        loader.disconnect()
        assert loader.engine is None

    def test_disconnect_without_engine_is_noop(self) -> None:
        """Disconnecting twice is safe."""
        PostgresLoader(SQLITE_URL).disconnect()

    def test_context_manager(self) -> None:
        """The context manager owns the engine lifecycle."""
        with PostgresLoader(SQLITE_URL) as loader:
            assert loader.engine is not None

        assert loader.engine is None


class TestLoad:
    """Tests for the bulk load path."""

    def test_adds_audit_columns_and_returns_row_count(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Audit columns are added and the row count is reported."""
        captured: dict[str, Any] = {}

        def fake_to_sql(self: pd.DataFrame, **kwargs: Any) -> int | None:
            captured["columns"] = list(self.columns)
            captured["kwargs"] = kwargs
            return None

        monkeypatch.setattr(pd.DataFrame, "to_sql", fake_to_sql)
        loader = PostgresLoader(SQLITE_URL)

        rows = loader.load(pd.DataFrame([{"a": 1}, {"a": 2}]), "employees", schema="hcm")

        assert rows == 2
        assert {"created_at", "updated_at", "is_deleted"} <= set(captured["columns"])
        assert captured["kwargs"]["schema"] == "hcm"
        assert captured["kwargs"]["if_exists"] == "append"

    def test_preserves_driver_row_count(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A row count reported by the driver wins over the frame length."""
        monkeypatch.setattr(pd.DataFrame, "to_sql", lambda self, **kwargs: 7)
        loader = PostgresLoader(SQLITE_URL)

        assert loader.load(pd.DataFrame([{"a": 1}]), "employees") == 7


class TestUpsertScd2:
    """Tests for the SCD Type 2 upsert path."""

    def test_falls_back_to_plain_load_when_disabled(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """With SCD2 disabled the upsert is an append."""
        monkeypatch.setattr(pd.DataFrame, "to_sql", lambda self, **kwargs: None)
        loader = PostgresLoader(SQLITE_URL, enable_scd2=False)

        rows = loader.upsert_scd2(pd.DataFrame([{"id": 1}]), "employees", "hcm", "id")

        assert rows == 1

    def test_rejects_unsafe_table_name(self) -> None:
        """Identifiers are validated before any SQL is built."""
        loader = PostgresLoader(SQLITE_URL)

        with pytest.raises(ValueError, match="Invalid table name"):
            loader.upsert_scd2(pd.DataFrame([{"id": 1}]), "employees; DROP TABLE x", "hcm", "id")

    def test_closes_current_rows_and_inserts_new_versions(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Each row closes its current version and inserts a new one."""
        inserted: list[dict[str, Any]] = []

        def fake_to_sql(self: pd.DataFrame, **kwargs: Any) -> None:
            inserted.append(self.to_dict(orient="records")[0])

        monkeypatch.setattr(pd.DataFrame, "to_sql", fake_to_sql)

        conn = MagicMock()
        conn.execute.return_value.rowcount = 1
        engine = MagicMock()
        engine.begin.return_value.__enter__.return_value = conn
        monkeypatch.setattr(loader_module, "create_engine", MagicMock(return_value=engine))

        loader = PostgresLoader(SQLITE_URL)
        rows = loader.upsert_scd2(pd.DataFrame([{"id": 1}, {"id": 2}]), "employees", "hcm", "id")

        assert rows == 4
        assert conn.execute.call_count == 2
        assert all(row["is_current"] is True for row in inserted)
        update_sql = str(conn.execute.call_args.args[0])
        assert "UPDATE hcm.employees" in update_sql
        assert conn.execute.call_args.args[1]["pk_value"] == 2
