"""Data validation engine."""

import logging
from datetime import datetime
from typing import Any

import pandas as pd
from pydantic import ValidationError

from packages.validation.quality import DataQualityCheck, QualityCheckResult

logger = logging.getLogger(__name__)


class DataValidator:
    """Execute data quality checks on datasets."""

    def __init__(self, failure_threshold: float = 0.05) -> None:
        """
        Initialize the data validator.

        Args:
            failure_threshold: Maximum allowed failure rate (0.0 to 1.0)
        """
        self.failure_threshold = failure_threshold
        self.checks: list[DataQualityCheck] = []

    def add_check(self, check: DataQualityCheck) -> None:
        """Add a data quality check to the validator."""
        self.checks.append(check)
        logger.info(f"Added quality check: {check.check_id}")

    def validate_dataframe(self, df: pd.DataFrame, table_name: str) -> list[QualityCheckResult]:
        """
        Execute all quality checks on a DataFrame.

        Args:
            df: DataFrame to validate
            table_name: Name of the table being validated

        Returns:
            List of quality check results
        """
        results: list[QualityCheckResult] = []

        relevant_checks = [c for c in self.checks if c.table_name == table_name]
        logger.info(f"Executing {len(relevant_checks)} checks on {table_name}")

        for check in relevant_checks:
            result = self._execute_check(df, check)
            results.append(result)

        return results

    def _execute_check(self, df: pd.DataFrame, check: DataQualityCheck) -> QualityCheckResult:
        """Execute a single quality check on a DataFrame."""
        total_rows = len(df)
        failed_rows = 0
        sample_failures: list[dict[str, Any]] = []
        error_message: str | None = None

        try:
            if check.column_name:
                # Column-level check
                failed_mask = ~df[check.column_name].notna()
                failed_rows = failed_mask.sum()
                if failed_rows > 0:
                    sample_failures = [
                        {str(column): value for column, value in row.items()}
                        for row in df[failed_mask].head(5).to_dict(orient="records")
                    ]
            else:
                # Table-level check - evaluate SQL-like rule
                # This is simplified; a production implementation would use SQLAlchemy
                logger.warning(f"Table-level check {check.check_id} not fully implemented")

            pass_rate = (total_rows - failed_rows) / total_rows if total_rows > 0 else 1.0
            passed = pass_rate >= check.threshold

        except Exception as e:
            logger.error(f"Error executing check {check.check_id}: {e}")
            error_message = str(e)
            passed = False
            pass_rate = 0.0

        return QualityCheckResult(
            check_id=check.check_id,
            check_type=check.check_type,
            table_name=check.table_name,
            column_name=check.column_name,
            executed_at=datetime.utcnow(),
            passed=passed,
            total_rows=total_rows,
            failed_rows=failed_rows,
            pass_rate=pass_rate,
            threshold=check.threshold,
            severity=check.severity,
            error_message=error_message,
            sample_failures=sample_failures,
        )

    def validate_model(self, data: dict[str, Any], model_class: type) -> tuple[bool, str]:
        """
        Validate data against a Pydantic model.

        Args:
            data: Dictionary of data to validate
            model_class: Pydantic model class to validate against

        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            model_class(**data)
            return True, ""
        except ValidationError as e:
            error_msg = "; ".join([f"{err['loc'][0]}: {err['msg']}" for err in e.errors()])
            return False, error_msg
