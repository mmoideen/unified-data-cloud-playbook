"""Employee schema definitions."""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator


class EmployeeStatus(str, Enum):
    """Employee employment status."""

    ACTIVE = "ACTIVE"
    ON_LEAVE = "ON_LEAVE"
    TERMINATED = "TERMINATED"
    SUSPENDED = "SUSPENDED"


class EmploymentType(str, Enum):
    """Type of employment arrangement."""

    FULL_TIME = "FULL_TIME"
    PART_TIME = "PART_TIME"
    CONTRACT = "CONTRACT"
    INTERN = "INTERN"


class EmployeeBase(BaseModel):
    """Base employee attributes."""

    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    phone: Optional[str] = Field(None, max_length=20)
    hire_date: date
    job_title: str = Field(..., min_length=1, max_length=200)
    department_id: UUID
    manager_id: Optional[UUID] = None
    location_id: Optional[UUID] = None
    salary: Decimal = Field(..., ge=0, decimal_places=2)
    currency_code: str = Field(..., min_length=3, max_length=3)
    employment_type: EmploymentType
    work_schedule: str = Field(default="STANDARD", max_length=50)

    @field_validator("currency_code")
    @classmethod
    def validate_currency_code(cls, v: str) -> str:
        """Ensure currency code is uppercase."""
        return v.upper()


class EmployeeCreate(EmployeeBase):
    """Schema for creating a new employee."""

    pass


class Employee(EmployeeBase):
    """Complete employee model with system fields."""

    employee_id: UUID
    employment_status: EmployeeStatus
    termination_date: Optional[date] = None
    tenure_days: int = Field(..., ge=0)
    created_at: datetime
    updated_at: datetime
    is_deleted: bool = False

    class Config:
        """Pydantic configuration."""

        from_attributes = True
        json_schema_extra = {
            "example": {
                "employee_id": "550e8400-e29b-41d4-a716-446655440000",
                "first_name": "Jane",
                "last_name": "Doe",
                "email": "jane.doe@company.com",
                "phone": "+1-555-0123",
                "hire_date": "2023-01-15",
                "employment_status": "ACTIVE",
                "job_title": "Senior Software Engineer",
                "department_id": "650e8400-e29b-41d4-a716-446655440000",
                "manager_id": "750e8400-e29b-41d4-a716-446655440000",
                "location_id": "850e8400-e29b-41d4-a716-446655440000",
                "salary": "125000.00",
                "currency_code": "USD",
                "employment_type": "FULL_TIME",
                "work_schedule": "STANDARD",
                "tenure_days": 600,
                "created_at": "2023-01-15T09:00:00Z",
                "updated_at": "2024-01-15T10:00:00Z",
                "is_deleted": False,
            }
        }
