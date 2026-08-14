"""Finance schema definitions."""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class TransactionType(str, Enum):
    """Type of financial transaction."""

    PAYROLL = "PAYROLL"
    EXPENSE = "EXPENSE"
    REVENUE = "REVENUE"
    CAPITAL = "CAPITAL"
    ADJUSTMENT = "ADJUSTMENT"


class BudgetStatus(str, Enum):
    """Budget health status."""

    ON_TRACK = "ON_TRACK"
    AT_RISK = "AT_RISK"
    OVER_BUDGET = "OVER_BUDGET"


class TransactionBase(BaseModel):
    """Base transaction attributes."""

    transaction_date: date
    transaction_type: TransactionType
    account_id: str = Field(..., min_length=1, max_length=50)
    debit_amount: Decimal = Field(default=Decimal("0.00"), ge=0, decimal_places=2)
    credit_amount: Decimal = Field(default=Decimal("0.00"), ge=0, decimal_places=2)
    currency_code: str = Field(..., min_length=3, max_length=3)
    department_id: Optional[UUID] = None
    cost_center_id: Optional[str] = Field(None, max_length=50)
    project_id: Optional[UUID] = None
    vendor_id: Optional[UUID] = None
    description: str = Field(..., min_length=1, max_length=500)
    reference_number: Optional[str] = Field(None, max_length=100)
    posted_date: Optional[date] = None
    fiscal_period: int = Field(..., ge=1, le=12)
    fiscal_year: int = Field(..., ge=2000, le=2100)


class TransactionCreate(TransactionBase):
    """Schema for creating a new transaction."""

    pass


class Transaction(TransactionBase):
    """Complete transaction model with system fields."""

    transaction_id: UUID
    net_amount: Decimal = Field(..., decimal_places=2)
    posting_status: str = Field(..., max_length=20)
    created_at: datetime
    updated_at: datetime
    is_deleted: bool = False

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class Budget(BaseModel):
    """Budget and variance model."""

    department_id: UUID
    department_name: str
    department_code: str
    fiscal_year: int
    budget_amount: Decimal = Field(..., decimal_places=2)
    actual_amount: Decimal = Field(..., decimal_places=2)
    variance_amount: Decimal = Field(..., decimal_places=2)
    variance_percent: Decimal = Field(..., decimal_places=2)
    budget_status: BudgetStatus

    class Config:
        """Pydantic configuration."""

        from_attributes = True
        json_schema_extra = {
            "example": {
                "department_id": "650e8400-e29b-41d4-a716-446655440000",
                "department_name": "Engineering",
                "department_code": "ENG",
                "fiscal_year": 2024,
                "budget_amount": "5000000.00",
                "actual_amount": "4500000.00",
                "variance_amount": "500000.00",
                "variance_percent": "10.00",
                "budget_status": "ON_TRACK",
            }
        }
