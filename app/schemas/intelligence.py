from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EntityBase(BaseModel):
    name: str
    type: str
    country: str | None = None
    aliases: list[str] | None = None
    description: str | None = None


class EntityCreate(EntityBase):
    pass


class EntityResponse(EntityBase):
    id: int
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class TopicBase(BaseModel):
    name: str
    description: str | None = None


class TopicCreate(TopicBase):
    pass


class TopicResponse(TopicBase):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class SectorBase(BaseModel):
    name: str
    country: str | None = None


class SectorCreate(SectorBase):
    pass


class SectorResponse(SectorBase):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class CompanyBase(BaseModel):
    ticker: str
    name: str
    isin: str | None = None
    sector_id: int | None = None
    country: str | None = None
    exchange: str | None = None
    market_cap: float | None = None
    aliases: list[str] | None = None


class CompanyImportSummary(BaseModel):
    downloaded: int
    inserted: int
    updated: int
    skipped: int
    failed: int
    duration_seconds: float


class CompanyCreate(CompanyBase):
    pass


class CompanyResponse(CompanyBase):
    id: int
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class EventIntelligenceResponse(BaseModel):
    event_id: int
    entities: list[dict]
    topics: list[dict]
    sectors: list[dict]
    companies: list[dict]
