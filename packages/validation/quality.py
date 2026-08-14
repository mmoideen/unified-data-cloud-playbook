"""Data quality check definitions."""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class QualityCheckType(str, Enum):
    """Type of data quality check."""

    COMPLETENESS = "COMPLETENESS"
    UNIQUENESS = "UNIQUENESS"
    VALIDITY = "VALIDITY"
    CONSISTENCY = "CONSISTENCY"
    TIMELINESS = "TIMELINESS"
    ACCURACY = "ACCURACY"


class DataQualityCheck(BaseModel):
    """Definition of a data quality check."""

    check_id: str = Field(..., min_length=1)
    check_type: QualityCheckType
    table_name: str
    column_name: Optional[str] = None
    rule: str = Field(..., description="SQL or Python expression for the check")
    threshold: float = Field(default=0.95, ge=0.0, le=1.0)
    severity: str = Field(default="ERROR", pattern="^(ERROR|WARNING|INFO)$")
    description: str

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {
                "check_id": "emp_email_not_null",
                "check_type": "COMPLETENESS",
                "table_name": "employees",
                "column_name": "email",
                "rule": "email IS NOT NULL",
                "threshold": 1.0,
                "severity": "ERROR",
                "description": "Employee email must not be null",
            }
        }


class QualityCheckResult(BaseModel):
    """Result of a data quality check execution."""

    check_id: str
    check_type: QualityCheckType
    table_name: str
    column_name: Optional[str] = None
    executed_at: datetime
    passed: bool
    total_rows: int = Field(..., ge=0)
    failed_rows: int = Field(..., ge=0)
    pass_rate: float = Field(..., ge=0.0, le=1.0)
    threshold: float = Field(..., ge=0.0, le=1.0)
    severity: str
    error_message: Optional[str] = None
    sample_failures: list[dict[str, Any]] = Field(default_factory=list)

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {
                "check_id": "emp_email_not_null",
                "check_type": "COMPLETENESS",
                "table_name": "employees",
                "column_name": "email",
                "executed_at": "2024-01-15T10:00:00Z",
                "passed": True,
                "total_rows": 1000,
                "failed_rows": 0,
                "pass_rate": 1.0,
                "threshold": 1.0,
                "severity": "ERROR",
                "error_message": None,
                "sample_failures": [],
            }
        }
