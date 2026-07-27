from typing import List, Optional, Any
from pydantic import BaseModel
from datetime import datetime

class ReplaySnapshot(BaseModel):
    """
    A lightweight, domain-agnostic projection of the mission at a specific frame.
    This prevents sending the entire bloated MissionState to the frontend.
    """
    current_agent: Optional[str] = None
    recommendation_status: Optional[str] = None
    fuel_delta_pct: Optional[float] = None
    contrail_risk: Optional[str] = None
    co2e_reduction: Optional[float] = None
    confidence: Optional[float] = None
    dispatcher_decision: Optional[str] = None

class ReplayFrameDetails(BaseModel):
    """
    Optional debugging information and rich metadata, separated from the snapshot.
    """
    execution_id: Optional[str] = None
    llm_metadata: Optional[Any] = None
    agent_metadata: Optional[Any] = None
    evidence: Optional[Any] = None

class ReplayFrame(BaseModel):
    sequence: int
    timestamp: datetime
    event_type: str
    title: str
    summary: str
    duration_ms: Optional[int] = None
    accumulated_duration_ms: int
    snapshot: ReplaySnapshot
    details: ReplayFrameDetails

class ReplayMissionResponse(BaseModel):
    mission_id: str
    execution_id: str
    workflow_version: str
    total_execution_time_ms: int
    total_frames: int
    replay_frames: List[ReplayFrame]
