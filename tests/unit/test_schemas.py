"""Tests for Pydantic schemas."""

from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from packages.schemas.employee import Employee, EmployeeCreate, EmployeeStatus, EmploymentType
from packages.schemas.finance import Budget, BudgetStatus, Transaction, TransactionType
from packages.schemas.organization import Department, DepartmentCreate


class TestEmployeeSchema:
    """Tests for Employee schema."""

    def test_employee_create_valid(self) -> None:
        """Test creating a valid employee."""
        employee = EmployeeCreate(
            first_name="Jane",
            last_name="Doe",
            email="jane.doe@company.com",
            hire_date=date(2023, 1, 15),
            job_title="Senior Engineer",
            department_id=uuid4(),
            salary=Decimal("125000.00"),
            currency_code="USD",
            employment_type=EmploymentType.FULL_TIME,
        )

        assert employee.first_name == "Jane"
        assert employee.email == "jane.doe@company.com"
        assert employee.currency_code == "USD"

    def test_employee_create_invalid_email(self) -> None:
        """Test that invalid email raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            EmployeeCreate(
                first_name="Jane",
                last_name="Doe",
                email="invalid-email",
                hire_date=date(2023, 1, 15),
                job_title="Engineer",
                department_id=uuid4(),
                salary=Decimal("100000.00"),
                currency_code="USD",
                employment_type=EmploymentType.FULL_TIME,
            )

        assert "email" in str(exc_info.value)

    def test_employee_create_negative_salary(self) -> None:
        """Test that negative salary raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            EmployeeCreate(
                first_name="Jane",
                last_name="Doe",
                email="jane.doe@company.com",
                hire_date=date(2023, 1, 15),
                job_title="Engineer",
                department_id=uuid4(),
                salary=Decimal("-1000.00"),
                currency_code="USD",
                employment_type=EmploymentType.FULL_TIME,
            )

        assert "salary" in str(exc_info.value)

    def test_currency_code_uppercase(self) -> None:
        """Test that currency code is converted to uppercase."""
        employee = EmployeeCreate(
            first_name="Jane",
            last_name="Doe",
            email="jane.doe@company.com",
            hire_date=date(2023, 1, 15),
            job_title="Engineer",
            department_id=uuid4(),
            salary=Decimal("100000.00"),
            currency_code="usd",
            employment_type=EmploymentType.FULL_TIME,
        )

        assert employee.currency_code == "USD"


class TestDepartmentSchema:
    """Tests for Department schema."""

    def test_department_create_valid(self) -> None:
        """Test creating a valid department."""
        dept = DepartmentCreate(
            department_name="Engineering",
            department_code="ENG",
            head_count=50,
            budget_amount=Decimal("5000000.00"),
            fiscal_year=2024,
        )

        assert dept.department_name == "Engineering"
        assert dept.budget_amount == Decimal("5000000.00")

    def test_department_invalid_fiscal_year(self) -> None:
        """Test that invalid fiscal year raises validation error."""
        with pytest.raises(ValidationError):
            DepartmentCreate(
                department_name="Engineering",
                department_code="ENG",
                fiscal_year=1999,
            )


class TestTransactionSchema:
    """Tests for Transaction schema."""

    def test_transaction_valid_types(self) -> None:
        """Test that all transaction types are valid."""
        for trans_type in TransactionType:
            # Should not raise
            assert trans_type in [
                TransactionType.PAYROLL,
                TransactionType.EXPENSE,
                TransactionType.REVENUE,
                TransactionType.CAPITAL,
                TransactionType.ADJUSTMENT,
            ]


class TestBudgetSchema:
    """Tests for Budget schema."""

    def test_budget_status_enum(self) -> None:
        """Test budget status enum values."""
        assert BudgetStatus.ON_TRACK == "ON_TRACK"
        assert BudgetStatus.AT_RISK == "AT_RISK"
        assert BudgetStatus.OVER_BUDGET == "OVER_BUDGET"
