"""
Mission Mapper — Module 07

Converts MissionRecord ORM rows into domain schema objects (MissionOverview, Mission).

Design decisions:
- contrail_risk defaults to RiskLevel.UNKNOWN if the stored value is None or
  cannot be coerced to a valid RiskLevel member.
- ContrailAnalysis is omitted (None) when contrail_risk is unavailable/invalid,
  because impact_score alone is meaningless without a risk level.
- analysisStatus is hardcoded to "COMPLETED" for all seeded/real records — the
  full async analysis pipeline (Module 08+) will overwrite this field.
"""

from __future__ import annotations

from app.database.models import MissionRecord
from app.schemas.domain import (
    Aircraft,
    ContrailAnalysis,
    Flight,
    Mission,
    MissionOverview,
    MissionStatus,
    RiskLevel,
)


def _parse_risk_level(value: str | None) -> RiskLevel:
    """Coerce a raw string to RiskLevel; fall back to UNKNOWN on any failure."""
    if value is None:
        return RiskLevel.UNKNOWN
    try:
        return RiskLevel(value)
    except ValueError:
        return RiskLevel.UNKNOWN


def mission_record_to_overview(record: MissionRecord) -> MissionOverview:
    """
    Convert a MissionRecord ORM instance to a MissionOverview domain object.

    All fields are mapped directly from the record.  contrail_risk defaults to
    RiskLevel.UNKNOWN when the stored value is missing or unrecognised.
    """
    return MissionOverview(
        mission_id=record.id,
        flight_number=record.flight_number,
        origin=record.origin,
        destination=record.destination,
        aircraft_model=record.aircraft_model,
        tail_number=record.tail_number,
        departure_time=record.scheduled_departure,
        assigned_dispatcher=record.assigned_dispatcher,
        status=MissionStatus(record.status),
        contrail_risk=_parse_risk_level(record.contrail_risk),
        priority=record.priority,
    )


def mission_record_to_mission(record: MissionRecord) -> Mission:
    """
    Convert a MissionRecord ORM instance to a Mission domain object.

    ContrailAnalysis is included when contrail_risk is a valid, known value.
    analysisStatus defaults to "COMPLETED" for all seeded/real records.
    """
    risk_level = _parse_risk_level(record.contrail_risk)

    contrail_analysis: ContrailAnalysis | None = None
    if risk_level != RiskLevel.UNKNOWN:
        contrail_analysis = ContrailAnalysis(
            risk_level=risk_level,
            impact_score=record.contrail_impact_score if record.contrail_impact_score is not None else 0.0,
        )

    return Mission(
        id=record.id,
        status=MissionStatus(record.status),
        priority=record.priority,
        flight=Flight(
            id=record.id,
            flight_number=record.flight_number,
            origin=record.origin,
            destination=record.destination,
            departure_time=record.scheduled_departure,
            arrival_time=record.scheduled_arrival,
        ),
        aircraft=Aircraft(
            id=record.id,
            tail_number=record.tail_number,
            model=record.aircraft_model,
        ),
        weatherSummary=record.weather_summary,
        contrail_analysis=contrail_analysis,
        analysisStatus="COMPLETED",
        lastUpdated=record.updated_at,
    )
