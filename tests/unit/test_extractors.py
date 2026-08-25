"""Tests for the extraction layer."""

from pathlib import Path

import pandas as pd
import pytest

from pipelines.extract.base_extractor import BaseExtractor
from pipelines.extract.csv_extractor import CSVExtractor


class StubExtractor(BaseExtractor):
    """Minimal extractor used to exercise the base class."""

    async def extract(self) -> pd.DataFrame:
        """Return a fixed frame."""
        return pd.DataFrame([{"a": 1}])


class TestBaseExtractor:
    """Tests for shared extractor behaviour."""

    def test_creates_output_dir(self, tmp_path: Path) -> None:
        """The output directory is created eagerly."""
        output_dir = tmp_path / "nested" / "out"

        StubExtractor(output_dir)

        assert output_dir.is_dir()

    def test_save_parquet(self, tmp_data_dir: Path) -> None:
        """Parquet is the default output format."""
        extractor = StubExtractor(tmp_data_dir)

        path = extractor.save_extracted_data(pd.DataFrame([{"a": 1}]), "employees")

        assert path.suffix == ".parquet"
        assert pd.read_parquet(path).to_dict(orient="records") == [{"a": 1}]

    def test_save_csv(self, tmp_data_dir: Path) -> None:
        """CSV output is supported."""
        extractor = StubExtractor(tmp_data_dir)

        path = extractor.save_extracted_data(pd.DataFrame([{"a": 1}]), "employees", format="csv")

        assert path.name.startswith("employees_")
        assert pd.read_csv(path).to_dict(orient="records") == [{"a": 1}]

    def test_rejects_unknown_format(self, tmp_data_dir: Path) -> None:
        """Unsupported formats raise."""
        extractor = StubExtractor(tmp_data_dir)

        with pytest.raises(ValueError, match="Unsupported format"):
            extractor.save_extracted_data(pd.DataFrame([{"a": 1}]), "employees", format="xlsx")


class TestCSVExtractor:
    """Tests for the CSV extractor."""

    async def test_extract_reads_source(self, tmp_path: Path, tmp_data_dir: Path) -> None:
        """Rows and columns survive extraction."""
        source = tmp_path / "employees.csv"
        source.write_text("employee_id,email\n1,a@b.com\n2,c@d.com\n")
        extractor = CSVExtractor(source_path=source, output_dir=tmp_data_dir)

        df = await extractor.extract()

        assert len(df) == 2
        assert list(df.columns) == ["employee_id", "email"]

    async def test_extract_honours_delimiter(self, tmp_path: Path, tmp_data_dir: Path) -> None:
        """A custom delimiter is passed through to pandas."""
        source = tmp_path / "employees.tsv"
        source.write_text("employee_id\temail\n1\ta@b.com\n")
        extractor = CSVExtractor(source_path=source, output_dir=tmp_data_dir, delimiter="\t")

        df = await extractor.extract()

        assert df.to_dict(orient="records") == [{"employee_id": 1, "email": "a@b.com"}]

    async def test_missing_source_raises(self, tmp_path: Path, tmp_data_dir: Path) -> None:
        """A missing source file fails loudly."""
        extractor = CSVExtractor(source_path=tmp_path / "nope.csv", output_dir=tmp_data_dir)

        with pytest.raises(FileNotFoundError):
            await extractor.extract()
