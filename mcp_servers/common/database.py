"""Database connection and query utilities."""

import logging
from typing import Any, Optional

import psycopg2
import psycopg2.extras
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class DatabaseSettings(BaseSettings):
    """Database configuration settings."""

    database_host: str = "localhost"
    database_port: int = 5432
    database_name: str = "unified_data_cloud"
    database_user: str = "udc_user"
    database_password: str = "changeme_in_production"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def connection_string(self) -> str:
        """Get PostgreSQL connection string."""
        return (
            f"host={self.database_host} "
            f"port={self.database_port} "
            f"dbname={self.database_name} "
            f"user={self.database_user} "
            f"password={self.database_password}"
        )


class Database:
    """Database connection and query manager."""

    def __init__(self, settings: Optional[DatabaseSettings] = None) -> None:
        """
        Initialize database connection.

        Args:
            settings: Database configuration settings
        """
        self.settings = settings or DatabaseSettings()
        self._conn: Optional[psycopg2.extensions.connection] = None

    def connect(self) -> None:
        """Establish database connection."""
        try:
            self._conn = psycopg2.connect(
                self.settings.connection_string,
                cursor_factory=psycopg2.extras.RealDictCursor,
            )
            logger.info("Database connection established")
        except psycopg2.Error as e:
            logger.error(f"Failed to connect to database: {e}")
            raise

    def disconnect(self) -> None:
        """Close database connection."""
        if self._conn:
            self._conn.close()
            self._conn = None
            logger.info("Database connection closed")

    def query(self, sql: str, params: Optional[tuple[Any, ...]] = None) -> list[dict[str, Any]]:
        """
        Execute a SELECT query and return results.

        Args:
            sql: SQL query string
            params: Query parameters

        Returns:
            List of result rows as dictionaries
        """
        if not self._conn:
            self.connect()

        try:
            with self._conn.cursor() as cur:  # type: ignore
                cur.execute(sql, params or ())
                results = cur.fetchall()
                logger.debug(f"Query returned {len(results)} rows")
                return [dict(row) for row in results]
        except psycopg2.Error as e:
            logger.error(f"Query failed: {e}")
            raise

    def execute(self, sql: str, params: Optional[tuple[Any, ...]] = None) -> int:
        """
        Execute an INSERT, UPDATE, or DELETE query.

        Args:
            sql: SQL query string
            params: Query parameters

        Returns:
            Number of affected rows
        """
        if not self._conn:
            self.connect()

        try:
            with self._conn.cursor() as cur:  # type: ignore
                cur.execute(sql, params or ())
                self._conn.commit()  # type: ignore
                affected = cur.rowcount
                logger.debug(f"Query affected {affected} rows")
                return affected
        except psycopg2.Error as e:
            if self._conn:
                self._conn.rollback()
            logger.error(f"Execute failed: {e}")
            raise

    def __enter__(self) -> "Database":
        """Context manager entry."""
        self.connect()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager exit."""
        self.disconnect()


_db_instance: Optional[Database] = None


def get_database() -> Database:
    """Get singleton database instance."""
    global _db_instance
    if _db_instance is None:
        _db_instance = Database()
    return _db_instance
