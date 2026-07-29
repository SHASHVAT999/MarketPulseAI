"""Pydantic schemas for the Company Intelligence aggregation layer.

These are pure read-only domain models — no new database tables.
They aggregate existing Event Intelligence (EventCompany, Event,
ReasoningOutput) into a per-company intelligence view.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.intelligence import CompanyResponse


class DriverItem(BaseModel):
    """A single positive or negative driver extracted from event reasoning."""

    description: str = Field(description="Description of the driver")
    impact: str = Field(description="Impact level: High, Medium, or Low")
    source_event_id: int = Field(description="ID of the originating event")
    source_event_title: str = Field(
        default="", description="Title of the originating event"
    )


class CompanyEvent(BaseModel):
    """A single event affecting a company, enriched with reasoning data."""

    model_config = ConfigDict(from_attributes=True)

    event_id: int
    title: str
    source: str
    published_at: datetime | None = None
    market_outlook: str | None = Field(
        default=None, description="From reasoning payload: Bullish/Neutral/Bearish"
    )
    confidence: int | None = Field(
        default=None, description="From reasoning payload: 0-100"
    )
    impact_direction: str = Field(
        description="How this event affects the company: positive/negative/neutral"
    )
    biggest_takeaway: str | None = Field(
        default=None, description="One-sentence takeaway from reasoning"
    )


class CompanyIntelligence(BaseModel):
    """The complete Company Intelligence aggregate.

    Produced by aggregating all Event Intelligence linked to a company.
    No LLM calls — pure aggregation over existing validated intelligence.
    """

    company: CompanyResponse
    active_events: list[CompanyEvent] = Field(
        default_factory=list,
        description="Events affecting this company, newest first",
    )
    positive_drivers: list[DriverItem] = Field(
        default_factory=list,
        description="Factors positively affecting the company",
    )
    negative_drivers: list[DriverItem] = Field(
        default_factory=list,
        description="Factors negatively affecting the company",
    )
    overall_assessment: str = Field(
        default="Neutral",
        description="Computed assessment: Bullish/Bearish/Neutral/Mixed",
    )
    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
        description="Weighted average confidence across events (0-100)",
    )
    affected_sectors: list[str] = Field(
        default_factory=list,
        description="Union of all affected sectors from event reasoning",
    )
    things_to_watch: list[str] = Field(
        default_factory=list,
        description="Union of monitoring points from event reasoning",
    )
    latest_update: datetime | None = Field(
        default=None,
        description="Most recent event publication timestamp",
    )
    event_count: int = Field(
        default=0,
        description="Total number of events linked to this company",
    )
