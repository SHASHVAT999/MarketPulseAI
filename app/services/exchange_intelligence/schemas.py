from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class AttachmentInfo(BaseModel):
    """Metadata for an attachment linked to an exchange announcement."""

    file_name: str
    file_url: str


class ExchangeAnnouncement(BaseModel):
    """Normalized schema for an exchange announcement."""

    exchange: str = Field(
        ...,
        description=(
            "The exchange the announcement originated from" " (e.g., 'NSE', 'BSE')"
        ),
    )
    announcement_id: str = Field(..., description="Unique ID provided by the exchange")
    company_name: str
    ticker: str | None = None
    announcement_type: str | None = None
    title: str
    published_time: datetime
    source_url: str
    attachments: list[AttachmentInfo] = Field(default_factory=list)
    raw_payload: dict[str, Any] = Field(default_factory=dict)
