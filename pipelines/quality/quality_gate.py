"""Data quality gate orchestration."""

import logging
from typing import Any

import pandas as pd

from packages.validation.quality import DataQualityCheck, QualityCheckResult
from packages.validation.validator import DataValidator

logger = logging.getLogger(__name__)


class QualityGate:
    """Execute data quality checks and determine pass/fail."""

    def __init__(
        self,
        validator: DataValidator,
        failure_threshold: float = 0.05,
        critical_only: bool = False,
    ) -> None:
        """
        Initialize quality gate.

        Args:
            validator: Data validator with configured checks
            failure_threshold: Maximum allowed failure rate
            critical_only: Only enforce ERROR severity checks
        """
        self.validator = validator
        self.failure_threshold = failure_threshold
        self.critical_only = critical_only

    def execute(self, df: pd.DataFrame, table_name: str) -> tuple[bool, list[QualityCheckResult]]:
        """
        Execute quality gate checks.

        Args:
            df: DataFrame to validate
            table_name: Name of the table being validated

        Returns:
            Tuple of (passed, results)
        """
        logger.info(f"Executing quality gate for {table_name}")

        results = self.validator.validate_dataframe(df, table_name)

        # Filter to critical checks if configured
        if self.critical_only:
            results = [r for r in results if r.severity == "ERROR"]

        # Determine overall pass/fail
        failed_critical = [r for r in results if not r.passed and r.severity == "ERROR"]
        failed_warnings = [r for r in results if not r.passed and r.severity == "WARNING"]

        overall_passed = len(failed_critical) == 0

        if failed_critical:
            logger.error(
                f"Quality gate FAILED for {table_name}: "
                f"{len(failed_critical)} critical checks failed"
            )
            for result in failed_critical:
                logger.error(
                    f"  - {result.check_id}: {result.failed_rows}/{result.total_rows} "
                    f"failed (pass rate: {result.pass_rate:.2%})"
                )
        elif failed_warnings:
            logger.warning(
                f"Quality gate PASSED with warnings for {table_name}: "
                f"{len(failed_warnings)} warnings"
            )
        else:
            logger.info(f"Quality gate PASSED for {table_name}: all checks passed")

        return overall_passed, results
