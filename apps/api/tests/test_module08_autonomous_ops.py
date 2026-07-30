from app.schemas.domain import MissionState, MissionOverview, MissionStatus, RiskLevel, DecisionEnum
from app.services.operations.autonomous_operations import run_module08_workflow, apply_dispatcher_decision
from app.services.operations.evaluation import evaluate_module08
from app.services.operations.retrieval import KnowledgeRetrievalService
from app.services.operations.dashboard import OperationsDashboardService


def build_state() -> MissionState:
    return MissionState(
        mission_id="MSN-100",
        mission=MissionOverview(
            mission_id="MSN-100",
            flight_number="GV100",
            origin="LHR",
            destination="JFK",
            aircraft_model="A320",
            tail_number="G-ABCD",
            departure_time="2026-07-30T10:00:00",
            assigned_dispatcher="MORGAN",
            status=MissionStatus.ANALYZING,
            contrail_risk=RiskLevel.HIGH,
            priority="HIGH",
        ),
        mock_mode=True,
    )


def test_module08_workflow_generates_collaboration_payload():
    state = run_module08_workflow(build_state())

    assert state.module08_approval is not None
    assert state.module08_approval.status == "PENDING"
    assert len(state.module08_recommendations) >= 3
    assert len(state.module08_scenarios) >= 5
    assert state.module08_evaluation is not None


def test_module08_dispatcher_decision_updates_approval_state():
    state = run_module08_workflow(build_state())
    updated = apply_dispatcher_decision(state, DecisionEnum.APPROVE, "Approved for execution")

    assert updated.module08_approval is not None
    assert updated.module08_approval.status == "APPROVED"
    assert updated.module08_approval.review_notes == "Approved for execution"


def test_module08_workflow_produces_grounded_evaluation_and_dashboard_payload():
    state = run_module08_workflow(build_state())
    retrieval = KnowledgeRetrievalService()
    evidence = retrieval.retrieve("safety regulations")
    evaluation = evaluate_module08(state, evidence)
    dashboard = OperationsDashboardService().build_dashboard()

    assert evidence
    assert evaluation.groundedness >= 0.8
    assert evaluation.recommendation_quality >= 0.8
    assert dashboard["agent_status"]["reviewer"] == "ACTIVE"
