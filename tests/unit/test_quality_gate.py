"""Tests for the quality gate."""

import pandas as pd

from packages.validation.quality import DataQualityCheck, QualityCheckType
from packages.validation.validator import DataValidator
from pipelines.quality.quality_gate import QualityGate


def _check(severity: str = "ERROR", threshold: float = 1.0) -> DataQualityCheck:
    """Build a completeness check on the email column."""
    return DataQualityCheck(
        check_id=f"emp_email_not_null_{severity.lower()}",
        check_type=QualityCheckType.COMPLETENESS,
        table_name="employees",
        column_name="email",
        rule="email IS NOT NULL",
        threshold=threshold,
        severity=severity,
        description="Employee email must not be null",
    )


class TestQualityGate:
    """Tests for pass/fail semantics."""

    def test_passes_when_all_checks_pass(self) -> None:
        """A clean frame passes the gate."""
        validator = DataValidator()
        validator.add_check(_check())
        gate = QualityGate(validator)

        passed, results = gate.execute(pd.DataFrame([{"email": "a@b.com"}]), "employees")

        assert passed is True
        assert len(results) == 1

    def test_fails_on_critical_check(self) -> None:
        """A failing ERROR check fails the gate."""
        validator = DataValidator()
        validator.add_check(_check())
        gate = QualityGate(validator)

        passed, results = gate.execute(pd.DataFrame([{"email": None}]), "employees")

        assert passed is False
        assert results[0].failed_rows == 1

    def test_warnings_do_not_fail_the_gate(self) -> None:
        """A failing WARNING check passes with warnings."""
        validator = DataValidator()
        validator.add_check(_check(severity="WARNING"))
        gate = QualityGate(validator)

        passed, _ = gate.execute(pd.DataFrame([{"email": None}]), "employees")

        assert passed is True

    def test_critical_only_filters_results(self) -> None:
        """critical_only drops non-ERROR results from the report."""
        validator = DataValidator()
        validator.add_check(_check())
        validator.add_check(_check(severity="WARNING"))
        gate = QualityGate(validator, critical_only=True)

        _, results = gate.execute(pd.DataFrame([{"email": None}]), "employees")

        assert [r.severity for r in results] == ["ERROR"]

    def test_checks_for_other_tables_are_ignored(self) -> None:
        """Only checks bound to the table under validation run."""
        validator = DataValidator()
        validator.add_check(_check())
        gate = QualityGate(validator)

        passed, results = gate.execute(pd.DataFrame([{"email": None}]), "departments")

        assert passed is True
        assert results == []
