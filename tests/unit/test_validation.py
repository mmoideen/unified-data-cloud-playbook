"""Tests for data validation."""

import pandas as pd

from packages.validation.quality import DataQualityCheck, QualityCheckType
from packages.validation.validator import DataValidator


class TestDataValidator:
    """Tests for DataValidator class."""

    def test_add_check(self, data_validator: DataValidator) -> None:
        """Test adding a quality check."""
        check = DataQualityCheck(
            check_id="test_check",
            check_type=QualityCheckType.COMPLETENESS,
            table_name="test_table",
            column_name="test_column",
            rule="test_column IS NOT NULL",
            threshold=1.0,
            severity="ERROR",
            description="Test check",
        )

        data_validator.add_check(check)
        assert len(data_validator.checks) == 1
        assert data_validator.checks[0].check_id == "test_check"

    def test_validate_dataframe_completeness(self, data_validator: DataValidator) -> None:
        """Test validating DataFrame completeness."""
        check = DataQualityCheck(
            check_id="email_not_null",
            check_type=QualityCheckType.COMPLETENESS,
            table_name="employees",
            column_name="email",
            rule="email IS NOT NULL",
            threshold=1.0,
            severity="ERROR",
            description="Email must not be null",
        )
        data_validator.add_check(check)

        # Valid data
        df = pd.DataFrame(
            {
                "email": ["test1@example.com", "test2@example.com"],
                "name": ["Alice", "Bob"],
            }
        )

        results = data_validator.validate_dataframe(df, "employees")
        assert len(results) == 1
        assert results[0].passed is True
        assert results[0].failed_rows == 0

    def test_validate_dataframe_with_nulls(self, data_validator: DataValidator) -> None:
        """Test validation failure with null values."""
        check = DataQualityCheck(
            check_id="email_not_null",
            check_type=QualityCheckType.COMPLETENESS,
            table_name="employees",
            column_name="email",
            rule="email IS NOT NULL",
            threshold=1.0,
            severity="ERROR",
            description="Email must not be null",
        )
        data_validator.add_check(check)

        # Invalid data with nulls
        df = pd.DataFrame(
            {
                "email": ["test1@example.com", None, "test3@example.com"],
                "name": ["Alice", "Bob", "Charlie"],
            }
        )

        results = data_validator.validate_dataframe(df, "employees")
        assert len(results) == 1
        assert results[0].passed is False
        assert results[0].failed_rows == 1

    def test_validate_model_success(self, data_validator: DataValidator) -> None:
        """Test successful model validation."""
        from packages.schemas.organization import DepartmentCreate

        data = {
            "department_name": "Engineering",
            "department_code": "ENG",
            "fiscal_year": 2024,
        }

        is_valid, error_msg = data_validator.validate_model(data, DepartmentCreate)
        assert is_valid is True
        assert error_msg == ""

    def test_validate_model_failure(self, data_validator: DataValidator) -> None:
        """Test failed model validation."""
        from packages.schemas.organization import DepartmentCreate

        data = {
            "department_name": "Engineering",
            # Missing required field: department_code
            "fiscal_year": 2024,
        }

        is_valid, error_msg = data_validator.validate_model(data, DepartmentCreate)
        assert is_valid is False
        assert "department_code" in error_msg


class TestQualityCheckResult:
    """Tests for QualityCheckResult model."""

    def test_quality_check_result_creation(self) -> None:
        """Test creating a quality check result."""
        from datetime import datetime

        from packages.validation.quality import QualityCheckResult

        result = QualityCheckResult(
            check_id="test_check",
            check_type=QualityCheckType.COMPLETENESS,
            table_name="test_table",
            column_name="test_column",
            executed_at=datetime.now(),
            passed=True,
            total_rows=100,
            failed_rows=0,
            pass_rate=1.0,
            threshold=1.0,
            severity="ERROR",
        )

        assert result.check_id == "test_check"
        assert result.passed is True
        assert result.pass_rate == 1.0
