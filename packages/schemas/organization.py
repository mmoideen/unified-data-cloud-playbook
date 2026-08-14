"""Organization schema definitions."""

from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class DepartmentBase(BaseModel):
    """Base department attributes."""

    department_name: str = Field(..., min_length=1, max_length=200)
    department_code: str = Field(..., min_length=1, max_length=50)
    parent_department_id: Optional[UUID] = None
    cost_center_id: Optional[str] = Field(None, max_length=50)
    head_count: int = Field(default=0, ge=0)
    budget_amount: Decimal = Field(default=Decimal("0.00"), ge=0, decimal_places=2)
    fiscal_year: int = Field(..., ge=2000, le=2100)


class DepartmentCreate(DepartmentBase):
    """Schema for creating a new department."""

    pass


class Department(DepartmentBase):
    """Complete department model with system fields."""

    department_id: UUID
    created_at: datetime
    updated_at: datetime
    is_deleted: bool = False

    class Config:
        """Pydantic configuration."""

        from_attributes = True
        json_schema_extra = {
            "example": {
                "department_id": "650e8400-e29b-41d4-a716-446655440000",
                "department_name": "Engineering",
                "department_code": "ENG",
                "parent_department_id": None,
                "cost_center_id": "CC-1000",
                "head_count": 50,
                "budget_amount": "5000000.00",
                "fiscal_year": 2024,
                "created_at": "2023-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z",
                "is_deleted": False,
            }
        }
