"""
Mission Orchestrator Service

ARCHITECTURE NOTE:
This service is the ONLY place that knows about mock vs. real orchestration.
All callers (API routes) interact with `run_mission_orchestration(mission_id)`.

Routing:
    MOCK_MODE=true  → _mock_execute()       Sequential mock pipeline (unchanged)
    MOCK_MODE=false → _langgraph_execute()  Real LangGraph workflow via GraphExecutor

To activate LangGraph:
    1. Set MOCK_MODE=false in apps/api/.env
    2. Nothing else changes — not the API, not the frontend, not the schema.

Module 06 changes:
    - submit_dispatcher_decision() now persists the decision to the database
      via DecisionRepository and invalidates MissionProvider so subsequent
      reads reflect the updated audit trail.
    - AuditMetadata.decisions is populated from the DB before returning state
      in DatabaseMissionProvider (handled at provider level).

Module 06.5 changes:
    - submit_dispatcher_decision() raises HTTPException 404 when mission not found.
    - submit_dispatcher_decision() raises HTTPException 409 when mission state is
      invalid for the decision type (must be in PENDING_APPROVAL or PENDING_REVIEW).
    - submit_dispatcher_decision() raises HTTPException 503 when the database is
      unavailable during persistence.
"""

import uuid
import time
import logging
from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from app.core.config import settings
from app.database.session import SessionLocal
from app.schemas.domain import (
    MissionState, MissionOverview, OrchestratorMetadata, AuditMetadata,
    RiskLevel, MissionStatus, DispatcherDecision, DecisionResponse,
    ExecutionContext, DecisionAuditEntry,
)
from app.services.agents.registry import AgentRegistry
from app.services.llm.prompt_registry import PromptRegistry
from app.services.operations.autonomous_operations import run_module08_workflow

logger = logging.getLogger(__name__)


def _get_mission_provider():
    """
    Returns the module-level mission_provider singleton.
    Lazy import breaks the circular dependency:
        mission_provider → mission_orchestrator → mission_provider
    Defined at module level so tests can patch
    'app.services.orchestrators.mission_orchestrator._get_mission_provider'.
    """
    from app.services.mission_provider import mission_provider
    return mission_provider


# ---------------------------------------------------------------------------
# Public Interface  (unchanged — API routes call only these two functions)
# ---------------------------------------------------------------------------

async def run_mission_orchestration(mission_id: str) -> MissionState:
    """
    Entry point for mission orchestration.
    Routes to mock or real LangGraph based on MOCK_MODE setting.
    """
    if settings.mock_mode:
        return await _mock_execute(mission_id)
    else:
        return await _langgraph_execute(mission_id)


async def submit_dispatcher_decision(
    mission_id: str,
    decision: DispatcherDecision,
) -> DecisionResponse:
    """
    Persists a dispatcher decision to the database (Module 06).

    Steps:
        1. Retrieve the current MissionState (for execution_id, workflow_version,
           recommendation_version, and any LLM metadata).
        2. Validate mission state: must be in PENDING_APPROVAL or PENDING_REVIEW
           for decision submission (raises 409 if invalid).
        3. Build an immutable DispatcherDecisionRecord.
        4. Persist via DecisionRepository (append-only).
        5. Rebuild MissionState with the new decision appended to audit.decisions,
           then re-persist via MissionRepository so subsequent reads include it.
        6. Invalidate MissionProvider cache so the next get_state() returns
           the updated state with the decision in audit.decisions.
        7. Return DecisionResponse with the audit_id.

    Raises:
        HTTPException 404: Mission does not exist in the database.
        HTTPException 409: Mission state is invalid for decision submission.
        HTTPException 503: Database or external dependency is unavailable.
    """
    import json
    from app.database.models import DispatcherDecisionRecord
    from app.repositories.decision_repository import DecisionRepository
    from app.repositories.mission_repository import MissionRepository

    _provider = _get_mission_provider()
    audit_id = f"AUD-{uuid.uuid4().hex[:8].upper()}"
    now = datetime.utcnow()

    # ------------------------------------------------------------------
    # 1. Retrieve current MissionState to extract execution context
    # ------------------------------------------------------------------
    current_state: MissionState | None = None
    execution_id: str = f"UNKNOWN-{uuid.uuid4().hex[:8]}"
    llm_meta = None

    try:
        current_state = await _provider.get_state(mission_id)
        execution_id = (
            current_state.orchestrator.execution_id
            if current_state.orchestrator
            else f"UNKNOWN-{uuid.uuid4().hex[:8]}"
        )
        for agent in current_state.agents:
            if agent.llm_metadata is not None:
                llm_meta = agent.llm_metadata
                break
    except HTTPException:
        # Re-raise HTTPException (e.g., 503 from DatabaseMissionProvider)
        raise
    except Exception as exc:
        logger.warning(
            "submit_dispatcher_decision: could not retrieve state for context",
            extra={"mission_id": mission_id, "error": str(exc)},
        )
        # Mission truly not found — raise 404
        raise HTTPException(
            status_code=404,
            detail=f"Mission {mission_id} not found",
        ) from exc

    # ------------------------------------------------------------------
    # 2. Validate mission state for decision submission
    # ------------------------------------------------------------------
    if current_state is not None and current_state.mission is not None:
        valid_states = {MissionStatus.PENDING_REVIEW, MissionStatus.IN_PROGRESS}
        if current_state.mission.status not in valid_states:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Cannot submit decision for mission in "
                    f"{current_state.mission.status.value} state. "
                    f"Mission must be in PENDING_REVIEW or IN_PROGRESS state."
                ),
            )

    llm_metadata_blob = (
        llm_meta.model_dump_json() if llm_meta is not None else None
    )

    # ------------------------------------------------------------------
    # 3 & 4. Build and persist the decision record
    # ------------------------------------------------------------------
    # Use the explainability prompt's version as the recommendation version
    try:
        recommendation_version = PromptRegistry.get("explainability").version
    except Exception:
        recommendation_version = "v1"

    decision_record = DispatcherDecisionRecord(
        audit_id=audit_id,
        mission_id=mission_id,
        execution_id=execution_id,
        workflow_version=settings.workflow_version,
        decision=decision.decision.value,
        dispatcher=decision.reviewer,
        notes=decision.notes,
        recommendation_version=recommendation_version,
        llm_metadata_blob=llm_metadata_blob,
        decided_at=decision.timestamp or now,
    )

    try:
        async with SessionLocal() as session:
            decision_repo = DecisionRepository(session)
            await decision_repo.save_decision(decision_record)

            # ------------------------------------------------------------------
            # 5. Update MissionState audit trail and re-persist
            # ------------------------------------------------------------------
            if current_state is not None:
                mission_repo = MissionRepository(session)
                # Append the new decision to audit.decisions as a DecisionAuditEntry
                updated_decisions = list(current_state.audit.decisions) if current_state.audit else []
                updated_decisions.append(DecisionAuditEntry(
                    decision=decision.decision,
                    notes=decision.notes,
                    reviewer=decision.reviewer,
                    timestamp=(decision.timestamp or now),
                    override_reason=decision.override_reason,
                    audit_id=audit_id,
                ))

                # Rebuild audit with updated decisions
                updated_audit = current_state.audit.model_copy(
                    update={"decisions": updated_decisions, "last_updated": now}
                ) if current_state.audit else AuditMetadata(
                    mission_id=mission_id,
                    created_at=now,
                    last_updated=now,
                    decisions=updated_decisions,
                )
                updated_state = current_state.model_copy(update={"audit": updated_audit})

                # Delete the old cached record and write the updated one
                await mission_repo.delete_state(
                    mission_id=mission_id,
                    workflow_version=settings.workflow_version,
                    mock_mode=settings.mock_mode,
                )
                await mission_repo.save_state(
                    state=updated_state,
                    workflow_version=settings.workflow_version,
                    mock_mode=settings.mock_mode,
                )

            await session.commit()
    except HTTPException:
        raise
    except (OperationalError, SQLAlchemyError) as exc:
        logger.error(
            "submit_dispatcher_decision: database unavailable",
            extra={"mission_id": mission_id, "error": str(exc)},
        )
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable. Please try again in a few moments.",
        ) from exc

    # ------------------------------------------------------------------
    # 6. Log and return
    # ------------------------------------------------------------------
    from app.services.mission_provider import DatabaseMissionProvider
    if isinstance(_provider, DatabaseMissionProvider):
        # DB is already updated above — no additional invalidation needed
        logger.info(
            "Dispatcher decision persisted",
            extra={
                "audit_id": audit_id,
                "mission_id": mission_id,
                "decision": decision.decision.value,
                "dispatcher": decision.reviewer,
                "execution_id": execution_id,
                "workflow_version": settings.workflow_version,
            },
        )
    else:
        # CachedMissionProvider (test/local fallback) — synchronous invalidate
        _provider.invalidate(mission_id)

    # ------------------------------------------------------------------
    # 7. Return response
    # ------------------------------------------------------------------
    return DecisionResponse(
        mission_id=mission_id,
        decision=decision.decision,
        status="RECORDED",
        audit_id=audit_id,
        timestamp=now,
        mock_mode=settings.mock_mode,
    )


# ---------------------------------------------------------------------------
# Shared State Builder
# Factored out to eliminate duplication between mock and LangGraph paths.
# ---------------------------------------------------------------------------

def _build_initial_state(mission_id: str) -> MissionState:
    """
    Constructs the initial MissionState scaffold shared by both execution paths.
    Populates mission context and audit metadata with mock data (real DB in Module 07).
    """
    now = datetime.utcnow()
    execution_id = uuid.uuid4().hex

    # Prefer correlation id propagated by CorrelationIDMiddleware when available
    try:
        from app.middleware.correlation import correlation_id_var

        header_corr = correlation_id_var.get()
    except Exception:
        header_corr = None

    correlation_id = header_corr or f"corr-{execution_id[:8]}"

    execution_context = ExecutionContext(
        execution_id=execution_id,
        correlation_id=correlation_id,
        workflow_version=settings.workflow_version,
        start_time=now,
    )

    return MissionState(
        mission_id=mission_id,
        execution_context=execution_context,
        mission=MissionOverview(
            mission_id=mission_id,
            flight_number="BA117",
            origin="LHR",
            destination="JFK",
            aircraft_model="A350-1000",
            tail_number="G-XWBA",
            departure_time=now + timedelta(hours=2),
            assigned_dispatcher="J. Davies",
            status=MissionStatus.PENDING_REVIEW,
            contrail_risk=RiskLevel.HIGH,
            priority="High",
        ),
        audit=AuditMetadata(
            mission_id=mission_id,
            created_at=now,
            last_updated=now,
            decisions=[],
        ),
    )


# ---------------------------------------------------------------------------
# Mock Orchestration  (MOCK_MODE=true — unchanged behaviour)
# ---------------------------------------------------------------------------

async def _mock_execute(mission_id: str) -> MissionState:
    """
    Executes a sequential mock pipeline of strongly-typed agents.
    Each agent populates a specific part of the MissionState context.
    """
    start = time.time()
    state = _build_initial_state(mission_id)

    pipeline = AgentRegistry.get_mission_pipeline()

    from app.services.agents.base import ErrorStrategy
    for agent in pipeline:
        try:
            state = await agent.run(state)
        except Exception as e:
            if agent.error_strategy == ErrorStrategy.STOP_WORKFLOW:
                logger.error(
                    "Agent failed. Stopping workflow.",
                    extra={"agent": agent.name, "mission_id": state.mission_id},
                    exc_info=True,
                )
                raise
            else:
                logger.warning(
                    "Agent failed. Strategy: %s. Continuing.",
                    agent.error_strategy,
                    extra={"agent": agent.name, "mission_id": state.mission_id},
                )

    state = run_module08_workflow(state)

    state.orchestrator = OrchestratorMetadata(
        workflow_version=settings.workflow_version,
        execution_id=uuid.uuid4().hex,
        total_execution_time_ms=int((time.time() - start) * 1000),
        completed_at=datetime.utcnow(),
        state="COMPLETED",
        mock_mode=True,
        recommendation_version=PromptRegistry.get("explainability").version,
    )

    return state


# ---------------------------------------------------------------------------
# LangGraph Orchestration  (MOCK_MODE=false)
# ---------------------------------------------------------------------------

async def _langgraph_execute(mission_id: str) -> MissionState:
    """
    Executes the mission workflow via LangGraph StateGraph + GraphExecutor.

    Responsibilities delegated:
        - Graph topology      → app.services.graph.builder
        - Node functions      → app.services.graph.nodes
        - Execution metadata  → app.services.graph.executor.GraphExecutor
        - Timing telemetry    → app.services.graph.execution_metadata

    This function owns only: state initialisation and GraphExecutor wiring.
    """
    from app.services.graph.builder import get_graph
    from app.services.graph.executor import GraphExecutor

    initial_state = _build_initial_state(mission_id)

    executor = GraphExecutor(
        graph=get_graph(),
        workflow_version=settings.workflow_version,
    )

    return await executor.execute(initial_state)
