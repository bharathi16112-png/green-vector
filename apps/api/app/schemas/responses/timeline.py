from enum import Enum
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel

from app.schemas.domain import AgentStatusEnum, LLMMetadata, ExplainabilityEvidence

class TimelineEventType(str, Enum):
    MISSION_CREATED = "MISSION_CREATED"
    AGENT_STARTED = "AGENT_STARTED"
    AGENT_COMPLETED = "AGENT_COMPLETED"
    LLM_STARTED = "LLM_STARTED"
    LLM_COMPLETED = "LLM_COMPLETED"
    DISPATCHER_DECISION = "DISPATCHER_DECISION"
    MISSION_COMPLETED = "MISSION_COMPLETED"

class TimelineEventMetadata(BaseModel):
    """Strongly typed metadata for timeline events."""
    execution_id: Optional[str] = None
    llm_metadata: Optional[LLMMetadata] = None
    confidence: Optional[float] = None
    token_usage: Optional[int] = None
    evidence: Optional[List[ExplainabilityEvidence]] = None
    decision_action: Optional[str] = None
    reasoning: Optional[str] = None

class TimelineEvent(BaseModel):
    id: str
    sequence: int
    timestamp: datetime
    event_type: TimelineEventType
    title: str
    summary: str
    agent_name: Optional[str] = None
    status: AgentStatusEnum
    duration_ms: Optional[int] = None
    metadata: TimelineEventMetadata

class TimelineSummary(BaseModel):
    workflow_version: str
    execution_time_ms: int
    total_agents: int
    successful_agents: int
    failed_agents: int
    llm_calls: int
    dispatcher_decision: Optional[str] = None

class ExecutionTimelineResponse(BaseModel):
    mission_id: str
    execution_id: str
    summary: TimelineSummary
    events: List[TimelineEvent]
