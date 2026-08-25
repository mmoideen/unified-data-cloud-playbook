"""Seed database with sample data."""

import logging
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import uuid4

import pandas as pd
from dotenv import load_dotenv

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from mcp_servers.common.database import Database, DatabaseSettings
from mcp_servers.common.logging_config import setup_logging

logger = logging.getLogger(__name__)


def generate_departments() -> list[dict[str, Any]]:
    """Generate sample department data."""
    departments = [
        {
            "department_id": uuid4(),
            "department_name": "Engineering",
            "department_code": "ENG",
            "parent_department_id": None,
            "cost_center_id": "CC-1000",
            "head_count": 50,
            "budget_amount": Decimal("5000000.00"),
            "fiscal_year": 2024,
        },
        {
            "department_id": uuid4(),
            "department_name": "Product",
            "department_code": "PRD",
            "parent_department_id": None,
            "cost_center_id": "CC-2000",
            "head_count": 20,
            "budget_amount": Decimal("2000000.00"),
            "fiscal_year": 2024,
        },
        {
            "department_id": uuid4(),
            "department_name": "Finance",
            "department_code": "FIN",
            "parent_department_id": None,
            "cost_center_id": "CC-3000",
            "head_count": 15,
            "budget_amount": Decimal("1500000.00"),
            "fiscal_year": 2024,
        },
    ]

    # Add timestamps
    now = datetime.utcnow()
    for dept in departments:
        dept["created_at"] = now
        dept["updated_at"] = now
        dept["is_deleted"] = False

    return departments


def generate_employees(departments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Generate sample employee data."""
    dept_ids = [d["department_id"] for d in departments]
    employees: list[dict[str, Any]] = []

    base_date = date.today() - timedelta(days=730)  # 2 years ago

    sample_employees = [
        (
            "Alice",
            "Anderson",
            "alice.anderson@company.com",
            "Senior Engineering Manager",
            0,
            180000,
        ),
        ("Bob", "Brown", "bob.brown@company.com", "Staff Software Engineer", 0, 160000),
        ("Carol", "Chen", "carol.chen@company.com", "Software Engineer", 0, 120000),
        ("David", "Davis", "david.davis@company.com", "Product Manager", 1, 140000),
        ("Eve", "Evans", "eve.evans@company.com", "Senior Product Manager", 1, 155000),
        ("Frank", "Foster", "frank.foster@company.com", "Finance Manager", 2, 130000),
        ("Grace", "Garcia", "grace.garcia@company.com", "Financial Analyst", 2, 95000),
    ]

    for first, last, email, title, dept_idx, salary in sample_employees:
        hire_date = base_date + timedelta(days=len(employees) * 30)
        employees.append(
            {
                "employee_id": uuid4(),
                "first_name": first,
                "last_name": last,
                "email": email,
                "phone": f"+1-555-01{len(employees):02d}",
                "hire_date": hire_date,
                "termination_date": None,
                "employment_status": "ACTIVE",
                "job_title": title,
                "department_id": dept_ids[dept_idx],
                "manager_id": None,
                "location_id": uuid4(),
                "salary": Decimal(str(salary)),
                "currency_code": "USD",
                "employment_type": "FULL_TIME",
                "work_schedule": "STANDARD",
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "is_deleted": False,
            }
        )

    return employees


def generate_transactions(departments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Generate sample financial transactions."""
    transactions = []
    dept_ids = [d["department_id"] for d in departments]

    for i in range(50):
        trans_date = date.today() - timedelta(days=i * 7)
        transactions.append(
            {
                "transaction_id": uuid4(),
                "transaction_date": trans_date,
                "transaction_type": "EXPENSE",
                "account_id": "5000-100",
                "debit_amount": Decimal(f"{(i + 1) * 1000:.2f}"),
                "credit_amount": Decimal("0.00"),
                "currency_code": "USD",
                "department_id": dept_ids[i % len(dept_ids)],
                "cost_center_id": f"CC-{(i % 3) + 1}000",
                "project_id": None,
                "vendor_id": uuid4(),
                "description": f"Sample expense transaction {i + 1}",
                "reference_number": f"REF-{i + 1:04d}",
                "posted_date": trans_date,
                "fiscal_period": trans_date.month,
                "fiscal_year": trans_date.year,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "is_deleted": False,
            }
        )

    return transactions


def generate_skills(employees: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Generate sample skills data."""
    skills = []
    skill_names = ["Python", "SQL", "Leadership", "Data Analysis", "Product Strategy"]

    for emp in employees[:5]:  # Add skills to first 5 employees
        for i, skill in enumerate(skill_names[:3]):  # 3 skills each
            skills.append(
                {
                    "skill_id": uuid4(),
                    "employee_id": emp["employee_id"],
                    "skill_name": skill,
                    "proficiency_level": (i + 3) % 5 + 1,  # 1-5 scale
                    "created_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow(),
                    "is_deleted": False,
                }
            )

    return skills


def seed_table(db: Database, table_name: str, data: list[dict[str, Any]]) -> None:
    """Seed a table with data."""
    if not data:
        logger.warning(f"No data to seed for {table_name}")
        return

    df = pd.DataFrame(data)
    logger.info(f"Seeding {len(df)} rows into {table_name}")

    # Use pandas to_sql with SQLAlchemy
    from sqlalchemy import create_engine

    settings = DatabaseSettings()
    engine = create_engine(
        f"postgresql://{settings.database_user}:{settings.database_password}@"
        f"{settings.database_host}:{settings.database_port}/{settings.database_name}"
    )

    df.to_sql(table_name, engine, if_exists="append", index=False, method="multi")
    logger.info(f"Successfully seeded {table_name}")


def main() -> None:
    """Seed the database with sample data."""
    setup_logging("seed_database")
    load_dotenv()

    logger.info("Starting database seeding")

    db = Database()
    db.connect()

    try:
        # Generate data
        departments = generate_departments()
        employees = generate_employees(departments)
        transactions = generate_transactions(departments)
        skills = generate_skills(employees)

        # Seed tables
        seed_table(db, "departments", departments)
        seed_table(db, "employees", employees)
        seed_table(db, "transactions", transactions)
        seed_table(db, "skills", skills)

        logger.info("Database seeding completed successfully")

    except Exception as e:
        logger.error(f"Database seeding failed: {e}")
        raise
    finally:
        db.disconnect()


if __name__ == "__main__":
    main()
