from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.event import Base


class ReasoningRun(Base):
    __tablename__ = "reasoning_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(50), nullable=False)
    latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class ReasoningOutput(Base):
    __tablename__ = "reasoning_outputs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)

    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    market_interpretation: Mapped[str | None] = mapped_column(Text, nullable=True)
    second_order_effects: Mapped[list[dict] | None] = mapped_column(JSON, nullable=True)
    historical_analogues: Mapped[list[dict] | None] = mapped_column(JSON, nullable=True)
    risks: Mapped[list[dict] | None] = mapped_column(JSON, nullable=True)
    opportunities: Mapped[list[dict] | None] = mapped_column(JSON, nullable=True)
    alternative_scenarios: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    uncertainties: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)

    confidence_adjustment: Mapped[float | None] = mapped_column(Float, nullable=True)
    reasoning_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
