from pydantic import BaseModel, ConfigDict


class EventStudyResponse(BaseModel):
    id: int
    relationship_id: int
    sample_size: int
    average_return: float | None = None
    median_return: float | None = None
    std_dev: float | None = None
    positive_ratio: float | None = None
    negative_ratio: float | None = None
    p_value: float | None = None
    confidence_score: float | None = None

    model_config = ConfigDict(from_attributes=True)


class GenericResponse(BaseModel):
    status: str
    message: str
