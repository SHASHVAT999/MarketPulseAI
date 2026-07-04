"""Pydantic schemas for admin API endpoints."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

# ---------------------------------------------------------------------------
# System metrics
# ---------------------------------------------------------------------------


class SystemMetricsResponse(BaseModel):
    """Aggregated system-wide metrics."""

    events_per_hour: list[dict] = Field(
        default_factory=list, description="Events created per hour"
    )
    events_per_day: list[dict] = Field(
        default_factory=list, description="Events created per day"
    )
    ingestion_success_rate: dict = Field(
        default_factory=dict, description="Ingestion success rate"
    )
    latency_distribution: dict = Field(
        default_factory=dict, description="Latency percentiles"
    )
    duplicates_per_day: list[dict] = Field(
        default_factory=list, description="Duplicates per day"
    )


# ---------------------------------------------------------------------------
# System health
# ---------------------------------------------------------------------------


class SystemHealthResponse(BaseModel):
    """System health status."""

    status: str = "ok"
    database: str = "connected"
    database_type: str = "sqlite"
    scheduler_running: bool = False
    scheduler_job_count: int = 0
    uptime_info: dict = Field(default_factory=dict)
    system: dict = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Source management
# ---------------------------------------------------------------------------


class SourceDetailResponse(BaseModel):
    """Detailed source information with metrics and health score."""

    name: str
    url: str
    country: str
    category: str
    poll_interval_seconds: int
    enabled: bool
    priority: int = 5

    # Metrics (optional, present if metrics are tracked)
    success_count: int = 0
    failure_count: int = 0
    duplicate_count: int = 0
    average_latency_ms: float = 0.0
    uptime_percentage: float = 100.0
    consecutive_failures: int = 0
    last_success: datetime | None = None
    last_failure: datetime | None = None

    # Health score
    health_score: int = 100


class SourceUpdateRequest(BaseModel):
    """Request body for updating source configuration."""

    enabled: bool | None = None
    poll_interval: int | None = Field(None, ge=60, le=86400)
    priority: int | None = Field(None, ge=1, le=10)


# ---------------------------------------------------------------------------
# Ingestion runs
# ---------------------------------------------------------------------------


class IngestionRunResponse(BaseModel):
    """Response model for a single ingestion run."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    started_at: datetime
    finished_at: datetime | None = None
    duration_ms: int | None = None
    sources_polled: int = 0
    sources_failed: int = 0
    events_found: int = 0
    events_inserted: int = 0
    duplicates: int = 0
    errors: int = 0
    status: str = "running"


# ---------------------------------------------------------------------------
# Replay
# ---------------------------------------------------------------------------


class ReplayRequest(BaseModel):
    """Request body for triggering event replay."""

    event_id: int | None = None
    source_name: str | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    reprocess_failed: bool = False


class ReplayResponse(BaseModel):
    """Response model for replay operations."""

    success: bool
    message: str = ""
    details: dict = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Aggregate stats
# ---------------------------------------------------------------------------


class StatsResponse(BaseModel):
    """Dashboard-level aggregate statistics."""

    total_events: int = 0
    total_sources_tracked: int = 0
    events_last_24h: int = 0
    latest_run: dict | None = None
    sources_online: list[dict] = Field(default_factory=list)
    sources_failing: list[dict] = Field(default_factory=list)
    system: dict = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Reasoning Engine
# ---------------------------------------------------------------------------


class ReasoningRunResponse(BaseModel):
    """Response for a single reasoning run."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    provider: str
    model: str
    prompt_version: str
    latency_ms: float | None = None
    status: str
    created_at: datetime


class ReasoningOutputResponse(BaseModel):
    """Response for a reasoning output."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    summary: str | None = None
    market_interpretation: str | None = None
    second_order_effects: list[dict] | None = None
    historical_analogues: list[dict] | None = None
    risks: list[dict] | None = None
    opportunities: list[dict] | None = None
    alternative_scenarios: dict | None = None
    uncertainties: list[str] | None = None
    confidence_adjustment: float | None = None
    reasoning_text: str | None = None
    payload: dict | None = None
    created_at: datetime


class ReasoningStatsResponse(BaseModel):
    """Aggregate reasoning statistics."""

    total_runs: int = 0
    success_runs: int = 0
    failed_runs: int = 0
    hallucination_runs: int = 0
    success_rate: float = 0.0
    avg_latency_ms: float = 0.0
    total_outputs: int = 0


class ReasoningValidationResponse(BaseModel):
    """Result of validating reasoning output."""

    event_id: int
    is_valid: bool
    failures: list[str] = Field(default_factory=list)
    scores: dict = Field(default_factory=dict)


class ReasoningReplayRequest(BaseModel):
    """Request body for reasoning replay."""

    event_id: int
