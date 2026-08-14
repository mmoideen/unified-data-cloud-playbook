"""Demo end-to-end pipeline execution."""

import asyncio
import logging
import sys
from pathlib import Path

from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent))

from mcp_servers.common.database import DatabaseSettings
from mcp_servers.common.logging_config import setup_logging
from packages.validation.quality import DataQualityCheck, QualityCheckType
from packages.validation.validator import DataValidator
from pipelines.extract.csv_extractor import CSVExtractor
from pipelines.load.postgres_loader import PostgresLoader
from pipelines.orchestrator import Pipeline
from pipelines.quality.quality_gate import QualityGate
from pipelines.transform.employee_transformer import EmployeeTransformer

logger = logging.getLogger(__name__)


async def run_demo() -> None:
    """Run demo pipeline."""
    logger.info("Starting demo pipeline")

    # Setup paths
    project_root = Path(__file__).parent.parent
    data_dir = project_root / "data"
    raw_dir = data_dir / "raw"
    processed_dir = data_dir / "processed"

    # Create sample CSV (in production, this would be an external source)
    logger.info("Creating sample source data")
    sample_csv = raw_dir / "employees_sample.csv"
    if not sample_csv.exists():
        logger.warning("Sample CSV not found, skipping demo")
        return

    # Setup validator with quality checks
    validator = DataValidator(failure_threshold=0.05)

    validator.add_check(
        DataQualityCheck(
            check_id="emp_email_not_null",
            check_type=QualityCheckType.COMPLETENESS,
            table_name="employees",
            column_name="email",
            rule="email IS NOT NULL",
            threshold=1.0,
            severity="ERROR",
            description="Employee email must not be null",
        )
    )

    validator.add_check(
        DataQualityCheck(
            check_id="emp_salary_positive",
            check_type=QualityCheckType.VALIDITY,
            table_name="employees",
            column_name="salary",
            rule="salary > 0",
            threshold=1.0,
            severity="ERROR",
            description="Employee salary must be positive",
        )
    )

    # Setup pipeline components
    extractor = CSVExtractor(
        source_path=sample_csv,
        output_dir=processed_dir,
    )

    transformer = EmployeeTransformer(validator)

    settings = DatabaseSettings()
    loader = PostgresLoader(
        connection_string=(
            f"postgresql://{settings.database_user}:{settings.database_password}@"
            f"{settings.database_host}:{settings.database_port}/{settings.database_name}"
        ),
        enable_scd2=True,
    )

    quality_gate = QualityGate(validator, failure_threshold=0.05, critical_only=False)

    # Create and run pipeline
    pipeline = Pipeline(
        name="employee_demo_pipeline",
        extractor=extractor,
        transformer=transformer,
        loader=loader,
        quality_gate=quality_gate,
    )

    result = await pipeline.run(table_name="employees", schema="public")

    logger.info("Demo pipeline results:", extra=result)


def main() -> None:
    """Entry point for demo pipeline."""
    setup_logging("demo_pipeline")
    load_dotenv()

    asyncio.run(run_demo())


if __name__ == "__main__":
    main()
