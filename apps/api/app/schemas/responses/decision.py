from typing import List, Optional
from pydantic import BaseModel
from app.schemas.domain import (
    AgentStatusEnum,
    DecisionEnum,
    RiskLevel,
)
from datetime import datetime
from typing import Literal



class DecisionReadiness(BaseModel):
    """Indicates if the AI considers the recommendation operationally ready."""
    status: Literal["READY", "REVIEW_REQUIRED", "BLOCKED"]
    summary: str
    blocking_reasons: List[str] = []

class RecommendationSummaryDTO(BaseModel):
    """Projected AI recommendation for the Decision Center."""
    title: str
    recommended_action: str
    confidence: float
    reasoning_summary: str
    recommendation_status: str
    version: str
    generated_at: datetime
    workflow_version: str


class TradeOffSummaryDTO(BaseModel):
    """Side-by-side trade-off comparison for the dispatcher."""
    current_altitude_ft: int
    recommended_altitude_ft: int
    fuel_delta_pct: float
    co2e_delta_kg: float
    contrail_reduction_pct: float
    altitude_change_ft: int
    schedule_impact_minutes: int
    climate_benefit_score: Optional[int] = None
    current_contrail_risk: RiskLevel
    recommended_contrail_risk: RiskLevel


class EvidenceSummaryDTO(BaseModel):
    """A single piece of evidence contributing to the recommendation."""
    source: str
    status: str          # "Verified" | "Warning" | "Failed"
    confidence: float
    summary: str
    impact: str          # "LOW" | "MEDIUM" | "HIGH"
    last_updated: datetime


class OperationalImpactDTO(BaseModel):
    """Operational consequence summary for the dispatcher."""
    passengers: str
    schedule: str
    fuel: str
    crew: str
    safety: str


class DispatcherActionDTO(BaseModel):
    """Available dispatcher actions in the Decision Center."""
    action: DecisionEnum
    label: str
    description: str


class DecisionSummaryResponse(BaseModel):
    """
    Complete Decision Center payload.
    Projected from MissionState — never exposes the raw workflow state.
    """
    mission_id: str
    flight_number: str
    origin: str
    destination: str
    aircraft_model: str
    status: str

    readiness: DecisionReadiness
    recommendation: RecommendationSummaryDTO
    tradeoffs: TradeOffSummaryDTO
    evidence: List[EvidenceSummaryDTO]
    operational_impact: OperationalImpactDTO
    confidence: float

    dispatcher_actions: List[DispatcherActionDTO]
