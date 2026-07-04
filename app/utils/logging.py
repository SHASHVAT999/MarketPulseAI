"""Structured logging configuration using structlog.

Enhanced with pipeline-scoped context binding, latency tracking,
and system resource logging.
"""

import logging
import sys
import time

import structlog


def setup_logging(log_level: str = "INFO") -> None:
    """Configure structlog for JSON-formatted structured logging.

    Args:
        log_level: The minimum log level to emit (e.g. "DEBUG", "INFO").
    """
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.getLevelName(log_level.upper())
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger.

    Args:
        name: Optional logger name for context.

    Returns:
        A bound structlog logger instance.
    """
    logger: structlog.stdlib.BoundLogger = structlog.get_logger(name)
    return logger


# ---------------------------------------------------------------------------
# Context binding helpers
# ---------------------------------------------------------------------------


def bind_pipeline_context(
    pipeline_id: str,
    ingestion_id: str | None = None,
) -> None:
    """Bind pipeline-scoped context to all subsequent log entries.

    Uses structlog's contextvars to attach pipeline_id and
    ingestion_id to every log message in the current async context.

    Args:
        pipeline_id: Unique identifier for this pipeline execution.
        ingestion_id: Optional ingestion run identifier.
    """
    structlog.contextvars.bind_contextvars(
        pipeline_id=pipeline_id,
        ingestion_id=ingestion_id,
    )


def bind_source_context(source_id: str) -> None:
    """Bind source-scoped context to subsequent log entries.

    Args:
        source_id: The source being processed.
    """
    structlog.contextvars.bind_contextvars(source_id=source_id)


def clear_context() -> None:
    """Clear all bound context variables."""
    structlog.contextvars.unbind_contextvars("pipeline_id", "ingestion_id", "source_id")


# ---------------------------------------------------------------------------
# Latency and resource tracking
# ---------------------------------------------------------------------------


def log_latency(
    logger_instance: structlog.stdlib.BoundLogger,
    operation: str,
    duration_ms: float,
) -> None:
    """Log an operation's latency.

    Args:
        logger_instance: The structlog logger to use.
        operation: Name of the operation (e.g. 'db_query', 'http_fetch').
        duration_ms: Duration in milliseconds.
    """
    logger_instance.info(
        "latency",
        operation=operation,
        duration_ms=round(duration_ms, 2),
    )


def get_memory_usage_mb() -> float:
    """Return current process memory usage in MB.

    Returns:
        Memory usage in megabytes.
    """
    try:
        import psutil

        process = psutil.Process()
        return round(process.memory_info().rss / 1024 / 1024, 2)
    except ImportError:
        return 0.0


class LatencyTracker:
    """Context manager for tracking operation latency.

    Usage:
        async with LatencyTracker("db_query", logger) as tracker:
            await do_something()
        # Automatically logs duration on exit
    """

    def __init__(
        self,
        operation: str,
        logger_instance: structlog.stdlib.BoundLogger | None = None,
    ) -> None:
        self.operation = operation
        self._logger = logger_instance or structlog.get_logger()
        self._start: float = 0.0
        self.duration_ms: float = 0.0

    async def __aenter__(self) -> "LatencyTracker":
        self._start = time.monotonic()
        return self

    async def __aexit__(self, *args: object) -> None:
        self.duration_ms = round((time.monotonic() - self._start) * 1000, 2)
        log_latency(self._logger, self.operation, self.duration_ms)
