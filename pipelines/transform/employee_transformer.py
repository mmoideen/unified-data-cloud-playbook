"""Employee data transformer with validation."""

import logging
from datetime import datetime
from typing import Any

import pandas as pd
from pydantic import ValidationError

from packages.schemas.employee import Employee, EmployeeCreate
from packages.validation.validator import DataValidator
from pipelines.transform.base_transformer import BaseTransformer

logger = logging.getLogger(__name__)


class EmployeeTransformer(BaseTransformer):
    """Transform and validate employee data."""

    def __init__(self, validator: DataValidator) -> None:
        """
        Initialize employee transformer.

        Args:
            validator: Data validator instance
        """
        super().__init__(validator)

    async def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform employee data with validation.

        Args:
            df: Raw employee DataFrame

        Returns:
            Transformed and validated DataFrame
        """
        logger.info(f"Transforming {len(df)} employee records")

        # Clean and standardize data
        df = self._clean_data(df)

        # Validate each row
        validated_rows: list[dict[str, Any]] = []
        errors: list[dict[str, Any]] = []

        for idx, row in df.iterrows():
            try:
                # Attempt to validate against schema
                employee_data = row.to_dict()
                is_valid, error_msg = self.validator.validate_model(
                    employee_data, EmployeeCreate
                )

                if is_valid:
                    validated_rows.append(employee_data)
                else:
                    errors.append({"row": idx, "data": employee_data, "error": error_msg})
                    logger.warning(f"Validation failed for row {idx}: {error_msg}")

            except Exception as e:
                errors.append({"row": idx, "data": row.to_dict(), "error": str(e)})
                logger.error(f"Error processing row {idx}: {e}")

        if errors:
            error_rate = len(errors) / len(df)
            logger.warning(f"Validation errors: {len(errors)}/{len(df)} ({error_rate:.2%})")

            if error_rate > self.validator.failure_threshold:
                raise ValueError(
                    f"Validation error rate {error_rate:.2%} exceeds threshold "
                    f"{self.validator.failure_threshold:.2%}"
                )

        logger.info(f"Successfully transformed {len(validated_rows)} employee records")
        return pd.DataFrame(validated_rows)

    def _clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and standardize employee data."""
        # Trim whitespace from string columns
        string_columns = df.select_dtypes(include=["object"]).columns
        for col in string_columns:
            df[col] = df[col].str.strip()

        # Convert email to lowercase
        if "email" in df.columns:
            df["email"] = df["email"].str.lower()

        # Convert currency code to uppercase
        if "currency_code" in df.columns:
            df["currency_code"] = df["currency_code"].str.upper()

        # Fill missing boolean values
        if "is_deleted" in df.columns:
            df["is_deleted"] = df["is_deleted"].fillna(False)

        return df
