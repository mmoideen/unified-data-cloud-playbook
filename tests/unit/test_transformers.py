"""Tests for the employee transformer."""

from uuid import uuid4

import pandas as pd
import pytest

from packages.validation.validator import DataValidator
from pipelines.transform.employee_transformer import EmployeeTransformer


def _raw_row(**overrides: object) -> dict[str, object]:
    """Build a raw employee row as it arrives from extraction."""
    row: dict[str, object] = {
        "first_name": " Jane ",
        "last_name": "Doe",
        "email": " Jane.Doe@Company.COM ",
        "phone": "+1-555-0100",
        "hire_date": "2023-01-15",
        "job_title": "Software Engineer",
        "department_id": str(uuid4()),
        "salary": 100000.00,
        "currency_code": "usd",
        "employment_type": "FULL_TIME",
        "is_deleted": None,
    }
    row.update(overrides)
    return row


class TestEmployeeTransformer:
    """Tests for cleaning and validation."""

    async def test_cleans_and_validates_rows(self) -> None:
        """Strings are trimmed, emails lowercased, currency upper-cased."""
        transformer = EmployeeTransformer(DataValidator())

        result = await transformer.transform(pd.DataFrame([_raw_row()]))

        assert len(result) == 1
        record = result.to_dict(orient="records")[0]
        assert record["first_name"] == "Jane"
        assert record["email"] == "jane.doe@company.com"
        assert record["currency_code"] == "USD"
        assert record["is_deleted"] is False

    async def test_tolerates_failures_below_threshold(self) -> None:
        """Invalid rows are dropped while the error rate stays under the threshold."""
        rows = [_raw_row() for _ in range(20)]
        rows[0]["email"] = "not-an-email"
        transformer = EmployeeTransformer(DataValidator(failure_threshold=0.10))

        result = await transformer.transform(pd.DataFrame(rows))

        assert len(result) == 19

    async def test_raises_above_threshold(self) -> None:
        """An excessive error rate aborts the transform."""
        rows = [_raw_row(email="not-an-email"), _raw_row()]
        transformer = EmployeeTransformer(DataValidator(failure_threshold=0.05))

        with pytest.raises(ValueError, match="exceeds threshold"):
            await transformer.transform(pd.DataFrame(rows))

    async def test_handles_frame_without_optional_columns(self) -> None:
        """Missing optional columns do not break cleaning."""
        row = _raw_row()
        del row["is_deleted"]
        transformer = EmployeeTransformer(DataValidator())

        result = await transformer.transform(pd.DataFrame([row]))

        assert "is_deleted" not in result.columns
