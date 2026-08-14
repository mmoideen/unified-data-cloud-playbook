"""CSV file extractor."""

import logging
from pathlib import Path
from typing import Optional

import pandas as pd

from pipelines.extract.base_extractor import BaseExtractor

logger = logging.getLogger(__name__)


class CSVExtractor(BaseExtractor):
    """Extract data from CSV files."""

    def __init__(
        self,
        source_path: Path,
        output_dir: Path,
        encoding: str = "utf-8",
        delimiter: str = ",",
    ) -> None:
        """
        Initialize CSV extractor.

        Args:
            source_path: Path to source CSV file
            output_dir: Directory to write extracted data
            encoding: File encoding
            delimiter: CSV delimiter
        """
        super().__init__(output_dir)
        self.source_path = source_path
        self.encoding = encoding
        self.delimiter = delimiter

    async def extract(self) -> pd.DataFrame:
        """Extract data from CSV file."""
        logger.info(f"Extracting from CSV: {self.source_path}")

        if not self.source_path.exists():
            raise FileNotFoundError(f"Source file not found: {self.source_path}")

        df = pd.read_csv(
            self.source_path,
            encoding=self.encoding,
            delimiter=self.delimiter,
            parse_dates=True,
        )

        logger.info(f"Extracted {len(df)} rows from {self.source_path}")
        return df
