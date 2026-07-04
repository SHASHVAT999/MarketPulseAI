from typing import List

from pydantic import BaseModel, ConfigDict, Field


class AIRisk(BaseModel):
    description: str
    severity: str


class AIOpportunity(BaseModel):
    description: str
    impact: str


class AINarrativeOutput(BaseModel):
    summary: str
    market_view: str
    confidence: float = Field(ge=0.0, le=1.0)
    impacted_sectors: List[str]
    impacted_companies: List[str]
    risks: List[AIRisk]
    opportunities: List[AIOpportunity]
    second_order_effects: List[str]
    alternative_scenarios: List[str]
    reasoning: str
    timestamp: str

    model_config = ConfigDict(extra="ignore")
