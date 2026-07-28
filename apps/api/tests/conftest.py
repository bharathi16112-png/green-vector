import pytest
import pytest_asyncio
from datetime import datetime, UTC, timedelta

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.database.session import Base
from app.schemas.domain import (
    MissionState, MissionOverview, MissionStatus, AIRecommendation,
    RecommendationOption, RiskLevel, Explainability, ExplainabilityEvidence,
    AgentStatus, AgentStatusEnum, ExecutionContext, AgentContext,
    OrchestratorMetadata, AuditMetadata, OperationalImpact, TradeOffMetrics
)


# ---------------------------------------------------------------------------
# Shared in-memory DB session fixture (Module 06)
# Available to all test modules. Each test receives a fresh DB.
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def db_session() -> AsyncSession:
    """
    Provides a fresh in-memory SQLite async session for each test.
    Tables are created on setup and dropped on teardown.
    """
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
def minimal_state():
    now = datetime.now(UTC)
    return MissionState(
        mission_id="m-test-min",
        execution_context=ExecutionContext(
            execution_id="exec-min",
            correlation_id="corr-min",
            workflow_version="2.0.0",
            start_time=now,
        ),
        mission=MissionOverview(
            mission_id="m-test-min",
            flight_number="BA123",
            origin="LHR",
            destination="JFK",
            aircraft_model="A350",
            tail_number="G-XWBA",
            departure_time=now + timedelta(hours=2),
            assigned_dispatcher="J. Doe",
            status=MissionStatus.PENDING_REVIEW,
            contrail_risk=RiskLevel.HIGH,
            priority="High"
        ),
        audit=AuditMetadata(
            mission_id="m-test-min",
            created_at=now,
            last_updated=now,
            decisions=[],
        ),
    )


@pytest.fixture
def mock_state(minimal_state):
    state = minimal_state.model_copy(deep=True)
    # Use consistent mission_id across state and audit
    state.mission_id = "m-test-full"
    state.mission = state.mission.model_copy(update={"mission_id": "m-test-full"})
    state.audit = state.audit.model_copy(update={"mission_id": "m-test-full"})

    now = datetime.now(UTC)

    state.agents = [
        AgentStatus(
            agent_name="weather_agent",
            status=AgentStatusEnum.COMPLETED,
            started_at=now,
            finished_at=now + timedelta(seconds=1),
            duration_ms=1000
        ),
        AgentStatus(
            agent_name="safety_agent",
            status=AgentStatusEnum.COMPLETED,
            started_at=now + timedelta(seconds=1),
            finished_at=now + timedelta(seconds=2),
            duration_ms=1000
        )
    ]

    state.recommendation = AIRecommendation(
        recommended_option="opt-01",
        reasoning_summary="Avoids contrail region with minimal fuel impact.",
        options=[
            RecommendationOption(
                label="opt-01",
                action="Climb",
                altitude_ft=33000,
                fuel_delta_pct=1.0,
                co2e_reduction_kg=2000.0,
                contrail_risk=RiskLevel.LOW,
                confidence=0.85,
                notes="Optimal",
                selected=True,
            )
        ],
        confidence=0.85,
        uncertainty="Low",
        generated_at=now
    )

    state.tradeoff = TradeOffMetrics(
        current_altitude_ft=35000,
        recommended_altitude_ft=33000,
        current_fuel_kg=50000.0,
        recommended_fuel_kg=50500.0,
        fuel_delta_pct=1.0,
        current_contrail_risk=RiskLevel.HIGH,
        recommended_contrail_risk=RiskLevel.LOW,
        current_climate_impact="High",
        recommended_climate_impact="Low",
        current_flight_time_min=300,
        recommended_flight_time_min=302
    )

    state.impact = OperationalImpact(
        fuel_increase_kg=500.0,
        co2e_reduction_kg=2000.0,
        schedule_impact_min=2,
        passenger_impact="None",
        safety_assessment="No Impact"
    )

    state.explainability = Explainability(
        summary="Weather Model indicates high humidity.",
        evidence=[
            ExplainabilityEvidence(
                source="Weather Model",
                finding="High humidity region identified.",
                confidence=0.9,
                impact="HIGH"
            )
        ]
    )

    state.orchestrator = OrchestratorMetadata(
        workflow_version="2.0.0",
        execution_id="exec-full",
        total_execution_time_ms=2000,
        completed_at=now + timedelta(seconds=2),
        state="COMPLETED",
        mock_mode=True
    )

    return state
