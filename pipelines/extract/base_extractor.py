"""Base extractor class for data extraction."""

import logging
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import pandas as pd

logger = logging.getLogger(__name__)


class BaseExtractor(ABC):
    """Base class for data extractors."""

    def __init__(self, output_dir: Path) -> None:
        """
        Initialize the extractor.

        Args:
            output_dir: Directory to write extracted data
        """
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    @abstractmethod
    async def extract(self) -> pd.DataFrame:
        """
        Extract data from source.

        Returns:
            DataFrame containing extracted data
        """
        pass

    def save_extracted_data(
        self, df: pd.DataFrame, table_name: str, format: str = "parquet"
    ) -> Path:
        """
        Save extracted data to disk.

        Args:
            df: DataFrame to save
            table_name: Name of the table
            format: Output format (parquet or csv)

        Returns:
            Path to saved file
        """
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"{table_name}_{timestamp}.{format}"
        filepath = self.output_dir / filename

        if format == "parquet":
            df.to_parquet(filepath, index=False)
        elif format == "csv":
            df.to_csv(filepath, index=False)
        else:
            raise ValueError(f"Unsupported format: {format}")

        logger.info(f"Saved {len(df)} rows to {filepath}")
        return filepath
