"""TimescaleDB preparation and abstraction layer.

Provides optional TimescaleDB hypertable management behind the
ENABLE_TIMESCALE feature flag. All methods are no-ops when the
flag is disabled, so this module never requires TimescaleDB
to be installed.
"""

import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.config.settings import get_settings

logger = structlog.get_logger(__name__)


async def is_timescale_available(engine: AsyncEngine) -> bool:
    """Check if TimescaleDB extension is installed on the database.

    Args:
        engine: The async SQLAlchemy engine.

    Returns:
        True if TimescaleDB is available, False otherwise.
    """
    settings = get_settings()
    if not settings.is_postgres:
        return False

    try:
        async with engine.connect() as conn:
            result = await conn.execute(
                text("SELECT 1 FROM pg_extension WHERE extname = 'timescaledb'")
            )
            return result.scalar_one_or_none() is not None
    except Exception as exc:
        await logger.awarning(
            "timescale_check_failed",
            error=str(exc),
        )
        return False


async def create_hypertable(
    engine: AsyncEngine,
    table_name: str,
    time_column: str = "created_at",
    chunk_time_interval: str = "7 days",
) -> bool:
    """Convert a table to a TimescaleDB hypertable.

    Only executes when ENABLE_TIMESCALE is True and the database
    is PostgreSQL with TimescaleDB extension available.

    Args:
        engine: The async SQLAlchemy engine.
        table_name: Name of the table to convert.
        time_column: The time-partitioning column.
        chunk_time_interval: Size of each time chunk.

    Returns:
        True if conversion succeeded, False if skipped or failed.
    """
    settings = get_settings()

    if not settings.ENABLE_TIMESCALE:
        await logger.ainfo(
            "timescale_disabled",
            msg="Skipping hypertable creation — ENABLE_TIMESCALE is False",
        )
        return False

    if not await is_timescale_available(engine):
        await logger.awarning(
            "timescale_not_available",
            msg="TimescaleDB extension not found on this database",
        )
        return False

    try:
        async with engine.begin() as conn:
            await conn.execute(
                text(
                    f"SELECT create_hypertable('{table_name}', '{time_column}', "
                    f"chunk_time_interval => INTERVAL '{chunk_time_interval}', "
                    f"if_not_exists => TRUE)"
                )
            )
        await logger.ainfo(
            "hypertable_created",
            table=table_name,
            time_column=time_column,
            chunk_interval=chunk_time_interval,
        )
        return True
    except Exception as exc:
        await logger.aerror(
            "hypertable_creation_failed",
            table=table_name,
            error=str(exc),
        )
        return False


class TimescaleManager:
    """Manager class for TimescaleDB operations.

    Provides a higher-level interface for hypertable management.
    All operations are no-ops when ENABLE_TIMESCALE is False.
    """

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def initialize_hypertables(self) -> dict[str, bool]:
        """Initialize hypertables for all time-series tables.

        Returns:
            Dict mapping table names to success status.
        """
        tables = {
            "events": "created_at",
            "source_metrics": "created_at",
            "ingestion_runs": "started_at",
            "event_processing_logs": "timestamp",
        }

        results: dict[str, bool] = {}
        for table_name, time_col in tables.items():
            results[table_name] = await create_hypertable(
                self._engine, table_name, time_col
            )

        return results

    async def is_available(self) -> bool:
        """Check if TimescaleDB is available."""
        return await is_timescale_available(self._engine)
