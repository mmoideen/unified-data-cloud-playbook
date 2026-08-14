"""Base transformer class."""

from abc import ABC, abstractmethod

import pandas as pd

from packages.validation.validator import DataValidator


class BaseTransformer(ABC):
    """Base class for data transformers."""

    def __init__(self, validator: DataValidator) -> None:
        """
        Initialize the transformer.

        Args:
            validator: Data validator instance
        """
        self.validator = validator

    @abstractmethod
    async def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform input data.

        Args:
            df: Input DataFrame

        Returns:
            Transformed DataFrame
        """
        pass
