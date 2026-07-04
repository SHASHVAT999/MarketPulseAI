from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UserBase(BaseModel):
    telegram_chat_id: str | None = None
    username: str | None = None
    enabled: bool = True


class UserCreate(UserBase):
    pass


class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime


class RuleBase(BaseModel):
    user_id: int
    country: str | None = None
    source: str | None = None
    category: str | None = None
    keyword: str | None = None
    priority: str = "medium"
    enabled: bool = True


class RuleCreate(RuleBase):
    pass


class RuleResponse(RuleBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    event_id: int
    user_id: int
    status: str
    delivered_at: datetime | None
    attempts: int
    latency_ms: float | None
    created_at: datetime


class DeliveryQueueResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    event_id: int
    priority: str
    status: str
    scheduled_at: datetime
    processed_at: datetime | None
    retry_count: int
    error: str | None
