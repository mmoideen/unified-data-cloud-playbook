"""Tests for pipeline orchestration."""

from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from packages.lineage.tracker import LineageTracker
from packages.validation.quality import QualityCheckResult, QualityCheckType
from packages.validation.validator import DataValidator
from pipelines.extract.base_extractor import BaseExtractor
from pipelines.load.postgres_loader import PostgresLoader
from pipelines.orchestrator import Pipeline
from pipelines.quality.quality_gate import QualityGate
from pipelines.transform.base_transformer import BaseTransformer


class StubExtractor(BaseExtractor):
    """Extractor returning a fixed frame."""

    def __init__(self, output_dir: Path, rows: int = 2, error: Exception | None = None) -> None:
        super().__init__(output_dir)
        self.rows = rows
        self.error = error

    async def extract(self) -> pd.DataFrame:
        """Return canned rows or raise the configured error."""
        if self.error:
            raise self.error
        return pd.DataFrame([{"email": "a@b.com"} for _ in range(self.rows)])


class StubTransformer(BaseTransformer):
    """Transformer that passes its input through."""

    async def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Return the frame unchanged."""
        return df


class StubQualityGate(QualityGate):
    """Quality gate with a fixed verdict."""

    def __init__(self, passed: bool) -> None:
        super().__init__(DataValidator())
        self.passed = passed

    def execute(self, df: pd.DataFrame, table_name: str) -> tuple[bool, list[QualityCheckResult]]:
        """Return the configured verdict with one synthetic result."""
        result = QualityCheckResult(
            check_id="stub",
            check_type=QualityCheckType.COMPLETENESS,
            table_name=table_name,
            executed_at=pd.Timestamp.now().to_pydatetime(),
            passed=self.passed,
            total_rows=len(df),
            failed_rows=0 if self.passed else len(df),
            pass_rate=1.0 if self.passed else 0.0,
            threshold=1.0,
            severity="ERROR",
        )
        return self.passed, [result]


class StubLoader(PostgresLoader):
    """Loader that records what it was asked to write."""

    def __init__(self) -> None:
        super().__init__("sqlite://")
        self.calls: list[tuple[str, str, int]] = []

    def load(self, df: pd.DataFrame, table_name: str, schema: str = "public", **kwargs: Any) -> int:
        """Record the call and report the frame length."""
        self.calls.append((table_name, schema, len(df)))
        return len(df)


@pytest.fixture
def tracker(tmp_path: Path) -> LineageTracker:
    """Lineage tracker writing into a temporary directory."""
    return LineageTracker(output_path=tmp_path / "lineage.json")


class TestPipeline:
    """Tests for the end-to-end run."""

    async def test_successful_run_reports_and_tracks_lineage(
        self, tmp_data_dir: Path, tracker: LineageTracker
    ) -> None:
        """A successful run loads rows and exports the lineage graph."""
        loader = StubLoader()
        pipeline = Pipeline(
            name="employees",
            extractor=StubExtractor(tmp_data_dir),
            transformer=StubTransformer(DataValidator()),
            loader=loader,
            quality_gate=StubQualityGate(passed=True),
            lineage_tracker=tracker,
        )

        summary = await pipeline.run("employees", schema="hcm")

        assert summary["status"] == "SUCCESS"
        assert summary["rows_extracted"] == 2
        assert summary["rows_loaded"] == 2
        assert summary["quality_checks_passed"] == 1
        assert loader.calls == [("employees", "hcm", 2)]
        assert tracker.output_path.exists()
        assert set(tracker.nodes) == {
            "source_employees",
            "transform_employees",
            "hcm_employees",
        }

    async def test_lineage_can_be_disabled(
        self, tmp_data_dir: Path, tracker: LineageTracker
    ) -> None:
        """With tracking off no lineage nodes or files are produced."""
        pipeline = Pipeline(
            name="employees",
            extractor=StubExtractor(tmp_data_dir),
            transformer=StubTransformer(DataValidator()),
            loader=StubLoader(),
            quality_gate=StubQualityGate(passed=True),
            lineage_tracker=tracker,
        )

        summary = await pipeline.run("employees", track_lineage=False)

        assert summary["status"] == "SUCCESS"
        assert tracker.nodes == {}
        assert not tracker.output_path.exists()

    async def test_quality_gate_failure_blocks_load(
        self, tmp_data_dir: Path, tracker: LineageTracker
    ) -> None:
        """A failing gate aborts before the load step."""
        loader = StubLoader()
        pipeline = Pipeline(
            name="employees",
            extractor=StubExtractor(tmp_data_dir),
            transformer=StubTransformer(DataValidator()),
            loader=loader,
            quality_gate=StubQualityGate(passed=False),
            lineage_tracker=tracker,
        )

        summary = await pipeline.run("employees")

        assert summary["status"] == "FAILED"
        assert "Quality gate failed" in summary["error"]
        assert loader.calls == []

    async def test_extract_failure_is_reported(
        self, tmp_data_dir: Path, tracker: LineageTracker
    ) -> None:
        """Extraction errors surface in the summary rather than propagating."""
        pipeline = Pipeline(
            name="employees",
            extractor=StubExtractor(tmp_data_dir, error=FileNotFoundError("missing source")),
            transformer=StubTransformer(DataValidator()),
            loader=StubLoader(),
            quality_gate=StubQualityGate(passed=True),
            lineage_tracker=tracker,
        )

        summary = await pipeline.run("employees")

        assert summary["status"] == "FAILED"
        assert summary["error"] == "missing source"

    async def test_defaults_to_its_own_tracker(self, tmp_data_dir: Path) -> None:
        """A pipeline without a tracker builds one lazily."""
        pipeline = Pipeline(
            name="employees",
            extractor=StubExtractor(tmp_data_dir),
            transformer=StubTransformer(DataValidator()),
            loader=StubLoader(),
            quality_gate=StubQualityGate(passed=True),
        )

        assert isinstance(pipeline.lineage_tracker, LineageTracker)
