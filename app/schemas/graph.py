from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.graph import Direction


class RelationshipBase(BaseModel):
    source_type: str
    source_id: int
    target_type: str
    target_id: int
    relationship_type: str
    direction: Direction
    strength: float | None = None
    confidence: float = 1.0
    description: str | None = None


class RelationshipCreate(RelationshipBase):
    pass


class RelationshipResponse(RelationshipBase):
    id: int
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class PathRequest(BaseModel):
    start_type: str
    start_id: int
    end_type: str
    end_id: int
    max_hops: int = 4


class PathResponse(BaseModel):
    hop_count: int
    path_json: list[dict]


class ImpactResponse(BaseModel):
    impacts: dict[int, str]
