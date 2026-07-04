from typing import List, Optional

from pydantic import BaseModel, Field


class RiskOpportunity(BaseModel):
    description: str = Field(description="Description of the risk or opportunity")
    impact: str = Field(description="Expected impact (High, Medium, Low)")
    probability: str = Field(
        description="Probability of occurrence (High, Medium, Low)"
    )


class SecondOrderEffect(BaseModel):
    description: str = Field(description="Description of the second-order effect")
    affected_sector: Optional[str] = Field(
        None, description="The specific sector affected"
    )


class HistoricalAnalogue(BaseModel):
    event: str = Field(description="Description of the historical event")
    similarity_score: float = Field(
        description="How similar this is to the current event (0.0 to 1.0)"
    )
    outcome: str = Field(
        description="What happened in the market after the historical event"
    )


class Scenario(BaseModel):
    description: str = Field(description="Description of the scenario")
    probability: float = Field(description="Probability of this scenario (0.0 to 1.0)")


class ReasoningOutputSchema(BaseModel):
    summary: str = Field(description="Concise summary of the event reasoning")
    market_interpretation: str = Field(
        description="How the market interprets this event"
    )
    confidence_adjustment: float = Field(
        description=(
            "Adjustment to deterministic confidence (-1.0 to 1.0, typically close to 0)"
        )
    )

    second_order_effects: List[SecondOrderEffect] = Field(
        description="List of second-order effects"
    )
    historical_analogues: List[HistoricalAnalogue] = Field(
        description="Historically similar events and their outcomes"
    )

    risks: List[RiskOpportunity] = Field(description="Key risks identified")
    opportunities: List[RiskOpportunity] = Field(
        description="Key opportunities identified"
    )
    uncertainties: List[str] = Field(
        description="List of unknown variables or uncertainties"
    )

    bull_case: Scenario = Field(description="Bull case scenario analysis")
    bear_case: Scenario = Field(description="Bear case scenario analysis")
    base_case: Scenario = Field(description="Base case scenario analysis")

    reasoning: str = Field(
        description="Step-by-step reasoning that led to these conclusions"
    )
    timestamp: str = Field(
        description="ISO 8601 timestamp of when this reasoning was generated"
    )
