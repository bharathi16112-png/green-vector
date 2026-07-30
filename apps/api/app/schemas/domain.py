"""
Domain schemas for Green Vector Mission Control.

ARCHITECTURE NOTE:
These Pydantic models define the STABLE API CONTRACT between the frontend and backend.
They are designed to be LangGraph-ready. In Module 05, the mock orchestration service
will be replaced with a real LangGraph workflow, but these models will NOT change.

The MissionState model is the single source of truth that maps 1:1 to future LangGraph State.
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Literal
from datetime import datetime
from enum import Enum
from .agent_context import AgentContext


class Module08Approval(BaseModel):
    status: str = "PENDING"
    requested_at: Optional[datetime] = None
    reviewed_at: Optional[datetime] = None
    review_notes: Optional[str] = None


class Module08Recommendation(BaseModel):
    agent_name: str
    recommendation: str
    evidence: list[str] = Field(default_factory=list)
    confidence: float = 0.0


class Module08Scenario(BaseModel):
    name: str
    rationale: str
    rank: int


class Module08Evaluation(BaseModel):
    groundedness: float = 0.0
    faithfulness: float = 0.0
    consistency: float = 0.0
    latency_ms: int = 0
    cost_usd: float = 0.0
    hallucination_score: float = 0.0
    recommendation_quality: float = 0.0


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    UNKNOWN = "UNKNOWN"

class MissionStatus(str, Enum):
    DRAFT = "DRAFT"
    ANALYZING = "ANALYZING"
    PENDING_REVIEW = "PENDING_REVIEW"
    IN_PROGRESS = "IN_PROGRESS"
    DISPATCHED = "DISPATCHED"
    CLOSED = "CLOSED"

class AgentStatusEnum(str, Enum):
    WAITING = "WAITING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class DecisionEnum(str, Enum):
    APPROVE = "APPROVE"
    REJECT = "REJECT"
    REQUEST_SCENARIO = "REQUEST_SCENARIO"


# ---------------------------------------------------------------------------
# Audit Models
# ---------------------------------------------------------------------------

class DecisionAuditEntry(BaseModel):
    """
    Strongly-typed decision entry for audit trail.
    Replaces dict in AuditMetadata.decisions.
    use_enum_values=True ensures DecisionEnum serialises as a plain string,
    preserving byte-for-byte JSON compatibility with the previous list[dict] format.
    """
    model_config = ConfigDict(use_enum_values=True)
    
    decision: DecisionEnum
    notes: str
    reviewer: str
    timestamp: datetime
    audit_id: str
    override_reason: Optional[str] = None


# ---------------------------------------------------------------------------
# Core Mission Models (also used in missions list endpoint)
# ---------------------------------------------------------------------------

class Flight(BaseModel):
    id: str
    flight_number: str
    origin: str
    destination: str
    departure_time: datetime
    arrival_time: datetime

class Aircraft(BaseModel):
    id: str
    tail_number: str
    model: str

class ContrailAnalysis(BaseModel):
    risk_level: RiskLevel
    impact_score: float

class Route(BaseModel):
    pass

class Weather(BaseModel):
    pass

class Mission(BaseModel):
    id: str
    status: MissionStatus
    priority: str
    flight: Flight
    aircraft: Optional[Aircraft] = None
    weatherSummary: Optional[str] = None
    contrail_analysis: Optional[ContrailAnalysis] = None
    analysisStatus: Optional[str] = None
    lastUpdated: Optional[datetime] = None


# ---------------------------------------------------------------------------
# LangGraph-Ready Detail Models
# ---------------------------------------------------------------------------

class MissionOverview(BaseModel):
    """Top-level mission context. Maps to LangGraph state['mission']."""
    mission_id: str
    flight_number: str
    origin: str
    destination: str
    aircraft_model: str
    tail_number: str
    departure_time: datetime
    assigned_dispatcher: str
    status: MissionStatus
    contrail_risk: RiskLevel
    priority: str


class RecommendationOption(BaseModel):
    """A single plan option (current, alternative_a, alternative_b)."""
    label: str  # "Current Plan", "Alternative A", "Alternative B"
    action: str
    altitude_ft: int
    fuel_delta_pct: float  # % change vs current
    co2e_reduction_kg: float
    contrail_risk: RiskLevel
    confidence: float  # 0.0 to 1.0
    notes: str
    selected: bool = False  # True for the AI-recommended option (Module 05+)


class AIRecommendation(BaseModel):
    """AI-generated recommendation. Maps to LangGraph state['recommendation']."""
    recommended_option: str  # label of selected RecommendationOption
    reasoning_summary: str
    options: list[RecommendationOption]
    confidence: float
    uncertainty: str
    generated_at: datetime


class TradeOffMetrics(BaseModel):
    """Side-by-side comparison. Maps to LangGraph state['tradeoff']."""
    current_altitude_ft: int
    recommended_altitude_ft: int
    current_fuel_kg: float
    recommended_fuel_kg: float
    fuel_delta_pct: float
    current_contrail_risk: RiskLevel
    recommended_contrail_risk: RiskLevel
    current_climate_impact: str
    recommended_climate_impact: str
    current_flight_time_min: int
    recommended_flight_time_min: int


class ExplainabilityEvidence(BaseModel):
    """Structured evidence piece. Maps to LangGraph state['explainability']['evidence'][i]."""
    source: str       # "ISSR Forecast", "Weather Model", etc.
    finding: str      # Human-readable finding
    confidence: float # 0.0 to 1.0
    impact: Literal["LOW", "MEDIUM", "HIGH"]


class Explainability(BaseModel):
    """Full explainability payload. Maps to LangGraph state['explainability']."""
    summary: str
    evidence: list[ExplainabilityEvidence]


class OperationalImpact(BaseModel):
    """Operational consequences. Maps to LangGraph state['impact']."""
    fuel_increase_kg: float
    co2e_reduction_kg: float
    schedule_impact_min: int
    passenger_impact: str   # "None", "Minor Delay", etc.
    safety_assessment: str  # "No Impact", "Improved", etc.


class LLMMetadata(BaseModel):
    """LLM execution metrics for a node (Module 05+)."""
    model: str
    prompt_version: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    retry_count: int
    finish_reason: str
    estimated_cost_usd: float


class AgentStatus(BaseModel):
    """Single agent execution record. Designed to consume LangGraph node state directly."""
    agent_name: str
    status: AgentStatusEnum
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    confidence: Optional[float] = None  # 0.0 to 1.0
    summary: Optional[str] = None
    llm_metadata: Optional[LLMMetadata] = None


class OrchestratorMetadata(BaseModel):
    """Orchestrator execution context. mockMode: true until Module 05."""
    workflow_version: str
    execution_id: str
    total_execution_time_ms: int
    completed_at: datetime
    state: str  # "COMPLETED", "PARTIAL", "FAILED"
    mock_mode: bool = True
    recommendation_version: str = "v1"


class AuditMetadata(BaseModel):
    mission_id: str
    created_at: datetime
    last_updated: datetime
    decisions: list[DecisionAuditEntry] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# MissionState — The Locked Top-Level Contract
# ---------------------------------------------------------------------------

class ExecutionContext(BaseModel):
    execution_id: str
    correlation_id: str
    workflow_version: str
    start_time: datetime


class GraphState(BaseModel):
    """
    Base state for all LangGraph nodes.
    Ensures every node receives standard routing/identification metadata.

    state_version enables safe schema migration. Increment when field shapes change.
    Consumers can gate behaviour on this version without breaking existing contracts.
    """
    mission_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    mock_mode: bool = True
    execution_context: Optional[ExecutionContext] = None
    state_version: str = "1.0"


class MissionState(GraphState):
    """
    LOCKED API CONTRACT — Do NOT change this shape.

    This model is the single top-level response for GET /api/v1/missions/{id}.
    In Module 05, the mock orchestration will be replaced by a real LangGraph
    workflow, but this model stays exactly the same.

    LangGraph mapping:
        mission        → state["mission"]
        recommendation → state["recommendation"]
        tradeoff       → state["tradeoff"]
        impact         → state["impact"]
        explainability → state["explainability"]
        agents         → state["agents"]
        orchestrator   → state["orchestrator"]
        audit          → state["audit"]
        mock_mode      → True now, False after Module 05
    """
    context: AgentContext = Field(default_factory=AgentContext)
    mission: Optional[MissionOverview] = None
    recommendation: Optional[AIRecommendation] = None
    tradeoff: Optional[TradeOffMetrics] = None
    impact: Optional[OperationalImpact] = None
    explainability: Optional[Explainability] = None
    agents: list[AgentStatus] = Field(default_factory=list)
    orchestrator: Optional[OrchestratorMetadata] = None
    audit: Optional[AuditMetadata] = None
    mock_mode: bool = True
    module08_approval: Optional[Module08Approval] = None
    module08_recommendations: list[Module08Recommendation] = Field(default_factory=list)
    module08_scenarios: list[Module08Scenario] = Field(default_factory=list)
    module08_evaluation: Optional[Module08Evaluation] = None


# ---------------------------------------------------------------------------
# Decision Models
# ---------------------------------------------------------------------------

class DispatcherDecision(BaseModel):
    """
    Dispatcher decision payload for POST /api/v1/missions/{id}/decision.
    Becomes the audit trail record.
    """
    decision: DecisionEnum
    notes: str = ""
    reviewer: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    override_reason: Optional[str] = None


class DecisionResponse(BaseModel):
    """Response to a submitted dispatcher decision."""
    mission_id: str
    decision: DecisionEnum
    status: str
    audit_id: str
    timestamp: datetime
    mock_mode: bool = True


# ---------------------------------------------------------------------------
# Module 04 — Scenario & Contrail Intelligence Schemas
# ---------------------------------------------------------------------------

class ScenarioBadge(str, Enum):
    CURRENT = "CURRENT"
    RECOMMENDED = "RECOMMENDED"
    ALTERNATIVE = "ALTERNATIVE"


class RouteWaypoint(BaseModel):
    """
    A single waypoint on a flight route.
    timestamp_min enables future aircraft animation and Mission Replay (Module 08).
    """
    latitude: float
    longitude: float
    altitude_ft: int
    timestamp_min: int   # Minutes from departure


class ISSRPolygon(BaseModel):
    """
    Ice Supersaturated Region polygon for map overlay.
    tooltip_* fields drive the MapLibre hover popup.
    """
    coordinates: list[RouteWaypoint]
    risk_level: RiskLevel
    rhi_pct: float            # Relative Humidity over Ice %
    probability_pct: float    # Contrail formation probability %
    forecast_duration_min: int
    confidence: float
    tooltip_title: str
    tooltip_description: str


class ScenarioMetrics(BaseModel):
    """
    Quantitative metrics for a single route scenario.
    Includes human factors fields for Module 06+ analysis.
    """
    fuel_delta_pct: float
    fuel_delta_kg: float
    co2e_reduction_kg: float
    contrail_reduction_pct: float
    schedule_impact_min: int
    climate_benefit_ratio: float
    climate_benefit_score: int      # 0-100 composite score
    # Human factors
    dispatcher_impact: str          # "None" | "Low" | "Medium" | "High"
    pilot_workload: str             # "Standard" | "Increased" | "Significant"
    operational_confidence: float   # 0.0 to 1.0


class RecommendationSummary(BaseModel):
    """Rich structured recommendation narrative."""
    headline: str
    why: str
    trade_offs: str
    operational_notes: str


class RouteScenario(BaseModel):
    """
    A complete route scenario with geometry, metrics, and narrative.
    label uses operational intent terminology, not alphabetic identifiers.
    """
    id: str                         # "current" | "fuel_optimized" | "climate_optimized"
    label: str                      # "Current Plan" | "Fuel Optimized" | "Climate Optimized"
    badge: ScenarioBadge
    action: str
    waypoints: list[RouteWaypoint]
    metrics: ScenarioMetrics
    altitude_profile: list[dict]    # [{segment, altitude_ft, distance_nm}]
    recommendation_summary: RecommendationSummary
    is_recommended: bool


class ScenariosResponse(GraphState):
    """
    LOCKED API CONTRACT — Module 04+.

    Top-level response for GET /api/v1/missions/{id}/scenarios.
    In Module 06, scenario generation will be performed by a LangGraph
    Scenario Generator node. This model will NOT change.

    LangGraph mapping:
        scenarios      → state["scenarios"]
        issr_polygon   → state["weather"]["issr"]
        generated_by   → state["orchestrator"]["node"]
    """
    mission_id: str
    scenarios: list[RouteScenario]
    issr_polygon: ISSRPolygon
    generated_by: str              # "mock_service" → "langgraph_scenario_node"
    workflow_version: str
    generated_at: datetime
    mock_mode: bool = True
