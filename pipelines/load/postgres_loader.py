"""PostgreSQL data loader with SCD Type 2 support."""

import logging
import re
from datetime import datetime
from typing import TYPE_CHECKING, Any, Literal

import pandas as pd
from sqlalchemy import create_engine, text

if TYPE_CHECKING:
    from sqlalchemy.engine import Engine

IfExists = Literal["fail", "replace", "append"]

IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

logger = logging.getLogger(__name__)


def validate_identifier(value: str, kind: str) -> str:
    """
    Validate a SQL identifier that has to be interpolated into a statement.

    Args:
        value: Identifier to validate
        kind: Human readable identifier kind, used in the error message

    Returns:
        The validated identifier

    Raises:
        ValueError: If the identifier is not a bare alphanumeric identifier
    """
    if not IDENTIFIER_PATTERN.fullmatch(value):
        raise ValueError(f"Invalid {kind}: {value!r}")
    return value


class PostgresLoader:
    """Load data into PostgreSQL with SCD Type 2 support."""

    def __init__(
        self,
        connection_string: str,
        enable_scd2: bool = True,
    ) -> None:
        """
        Initialize PostgreSQL loader.

        Args:
            connection_string: SQLAlchemy connection string
            enable_scd2: Enable Slowly Changing Dimension Type 2 tracking
        """
        self.connection_string = connection_string
        self.enable_scd2 = enable_scd2
        self.engine: Engine | None = None

    def connect(self) -> None:
        """Establish database connection."""
        self.engine = create_engine(self.connection_string)
        logger.info("PostgreSQL loader connected")

    def disconnect(self) -> None:
        """Close database connection."""
        if self.engine:
            self.engine.dispose()
            self.engine = None
        logger.info("PostgreSQL loader disconnected")

    def load(
        self,
        df: pd.DataFrame,
        table_name: str,
        schema: str = "public",
        if_exists: IfExists = "append",
    ) -> int:
        """
        Load DataFrame into PostgreSQL table.

        Args:
            df: DataFrame to load
            table_name: Target table name
            schema: Database schema
            if_exists: How to behave if table exists (fail, replace, append)

        Returns:
            Number of rows loaded
        """
        if not self.engine:
            self.connect()

        logger.info(f"Loading {len(df)} rows into {schema}.{table_name}")

        # Add audit columns if not present
        if "created_at" not in df.columns:
            df["created_at"] = datetime.utcnow()
        if "updated_at" not in df.columns:
            df["updated_at"] = datetime.utcnow()
        if "is_deleted" not in df.columns:
            df["is_deleted"] = False

        # Load data using pandas to_sql
        rows_loaded = df.to_sql(
            name=table_name,
            con=self.engine,  # type: ignore
            schema=schema,
            if_exists=if_exists,
            index=False,
            method="multi",
            chunksize=1000,
        )

        logger.info(f"Successfully loaded {rows_loaded} rows")
        return rows_loaded or len(df)

    def upsert_scd2(
        self,
        df: pd.DataFrame,
        table_name: str,
        schema: str,
        primary_key: str,
    ) -> int:
        """
        Perform SCD Type 2 upsert.

        This maintains historical records by:
        1. Closing existing active records (setting valid_to)
        2. Inserting new records with valid_from

        Args:
            df: DataFrame to upsert
            table_name: Target table name
            schema: Database schema
            primary_key: Primary key column name

        Returns:
            Number of rows affected
        """
        if not self.enable_scd2:
            return self.load(df, table_name, schema, if_exists="append")

        validate_identifier(schema, "schema")
        validate_identifier(table_name, "table name")
        validate_identifier(primary_key, "primary key column")

        if not self.engine:
            self.connect()

        logger.info(f"Performing SCD2 upsert on {schema}.{table_name}")

        # Add SCD2 columns
        df["valid_from"] = datetime.utcnow()
        df["valid_to"] = None
        df["is_current"] = True

        rows_affected = 0

        with self.engine.begin() as conn:  # type: ignore
            for _, row in df.iterrows():
                # Close existing active record
                update_sql = text(f"""
                    UPDATE {schema}.{table_name}
                    SET valid_to = :valid_to, is_current = false, updated_at = :updated_at
                    WHERE {primary_key} = :pk_value AND is_current = true
                """)

                result = conn.execute(
                    update_sql,
                    {
                        "valid_to": row["valid_from"],
                        "updated_at": datetime.utcnow(),
                        "pk_value": row[primary_key],
                    },
                )
                rows_affected += result.rowcount

                # Insert new record
                insert_df = pd.DataFrame([row])
                insert_df.to_sql(
                    name=table_name,
                    con=conn,
                    schema=schema,
                    if_exists="append",
                    index=False,
                )
                rows_affected += 1

        logger.info(f"SCD2 upsert affected {rows_affected} rows")
        return rows_affected

    def __enter__(self) -> "PostgresLoader":
        """Context manager entry."""
        self.connect()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager exit."""
        self.disconnect()
