"""Pytest configuration and fixtures."""

import os
from collections.abc import Generator
from pathlib import Path
from uuid import uuid4

import pandas as pd
import pytest

from mcp_servers.common.database import Database, DatabaseSettings
from packages.validation.validator import DataValidator


@pytest.fixture(scope="session")
def test_db_settings() -> DatabaseSettings:
    """Test database settings."""
    return DatabaseSettings(
        database_host=os.getenv("TEST_DATABASE_HOST", "localhost"),
        database_port=int(os.getenv("TEST_DATABASE_PORT", "5432")),
        database_name=os.getenv("TEST_DATABASE_NAME", "udc_test"),
        database_user=os.getenv("TEST_DATABASE_USER", "udc_test_user"),
        database_password=os.getenv("TEST_DATABASE_PASSWORD", "test_password"),
    )


@pytest.fixture(scope="session")
def test_database(test_db_settings: DatabaseSettings) -> Generator[Database, None, None]:
    """Test database connection."""
    db = Database(test_db_settings)
    db.connect()
    yield db
    db.disconnect()


@pytest.fixture
def sample_employee_data() -> pd.DataFrame:
    """Sample employee DataFrame for testing."""
    return pd.DataFrame(
        [
            {
                "employee_id": uuid4(),
                "first_name": "John",
                "last_name": "Doe",
                "email": "john.doe@company.com",
                "phone": "+1-555-0100",
                "hire_date": pd.Timestamp("2023-01-15"),
                "termination_date": None,
                "employment_status": "ACTIVE",
                "job_title": "Software Engineer",
                "department_id": uuid4(),
                "manager_id": None,
                "location_id": uuid4(),
                "salary": 100000.00,
                "currency_code": "USD",
                "employment_type": "FULL_TIME",
                "work_schedule": "STANDARD",
                "created_at": pd.Timestamp.now(),
                "updated_at": pd.Timestamp.now(),
                "is_deleted": False,
            }
        ]
    )


@pytest.fixture
def data_validator() -> DataValidator:
    """Data validator instance for testing."""
    return DataValidator(failure_threshold=0.05)


@pytest.fixture
def tmp_data_dir(tmp_path: Path) -> Path:
    """Temporary directory for test data files."""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    return data_dir
