"""
Scenario Service

Generates route scenarios and ISSR polygon data for the Contrail Intelligence view.

ARCHITECTURE NOTE:
This service is the ONLY place that knows about mock vs. LangGraph scenario generation.
In Module 06, replace `_mock_generate()` with a LangGraph Scenario Generator node call.
The API contract (ScenariosResponse) will NOT change.

Great-circle waypoints approximate the LHR→JFK North Atlantic Track (NAT).
Coordinates are deterministic and replay-safe (timestamp_min included).
"""

from datetime import datetime
from app.core.config import settings
from app.schemas.domain import (
    ScenariosResponse, RouteScenario, RouteWaypoint, ISSRPolygon,
    ScenarioMetrics, RecommendationSummary, ScenarioBadge, RiskLevel
)


# ---------------------------------------------------------------------------
# Public Interface
# ---------------------------------------------------------------------------

async def get_scenarios(mission_id: str) -> ScenariosResponse:
    """Entry point. Routes to mock or LangGraph based on settings."""
    if settings.mock_mode:
        return _mock_generate(mission_id)
    else:
        return await _langgraph_generate(mission_id)  # Module 06


# ---------------------------------------------------------------------------
# Mock Geometry — North Atlantic great-circle LHR → JFK
# ---------------------------------------------------------------------------
# These approximate a real NAT track. timestamp_min is flight-time based.
# FL390 = cruise, FL370 = avoidance altitude

def _lhr_to_jfk_fl390() -> list[RouteWaypoint]:
    """Current plan: FL390 through ISSR zone."""
    return [
        RouteWaypoint(latitude=51.477, longitude=-0.461, altitude_ft=0,     timestamp_min=0),
        RouteWaypoint(latitude=52.0,   longitude=-5.0,   altitude_ft=28000, timestamp_min=25),
        RouteWaypoint(latitude=53.0,   longitude=-10.0,  altitude_ft=35000, timestamp_min=50),
        RouteWaypoint(latitude=54.0,   longitude=-15.0,  altitude_ft=39000, timestamp_min=75),
        RouteWaypoint(latitude=55.0,   longitude=-20.0,  altitude_ft=39000, timestamp_min=100),  # ISSR entry
        RouteWaypoint(latitude=55.5,   longitude=-25.0,  altitude_ft=39000, timestamp_min=125),  # ISSR peak
        RouteWaypoint(latitude=55.0,   longitude=-30.0,  altitude_ft=39000, timestamp_min=150),  # ISSR exit
        RouteWaypoint(latitude=54.0,   longitude=-35.0,  altitude_ft=39000, timestamp_min=175),
        RouteWaypoint(latitude=52.0,   longitude=-40.0,  altitude_ft=39000, timestamp_min=200),
        RouteWaypoint(latitude=49.0,   longitude=-45.0,  altitude_ft=39000, timestamp_min=230),
        RouteWaypoint(latitude=46.0,   longitude=-50.0,  altitude_ft=39000, timestamp_min=258),
        RouteWaypoint(latitude=43.0,   longitude=-55.0,  altitude_ft=39000, timestamp_min=285),
        RouteWaypoint(latitude=41.0,   longitude=-60.0,  altitude_ft=35000, timestamp_min=315),
        RouteWaypoint(latitude=40.5,   longitude=-65.0,  altitude_ft=25000, timestamp_min=345),
        RouteWaypoint(latitude=40.641, longitude=-73.778, altitude_ft=0,    timestamp_min=442),
    ]


def _lhr_to_jfk_fl370() -> list[RouteWaypoint]:
    """Climate Optimized: FL370, avoids ISSR layer."""
    return [
        RouteWaypoint(latitude=51.477, longitude=-0.461, altitude_ft=0,     timestamp_min=0),
        RouteWaypoint(latitude=52.0,   longitude=-5.0,   altitude_ft=28000, timestamp_min=25),
        RouteWaypoint(latitude=53.0,   longitude=-10.0,  altitude_ft=35000, timestamp_min=50),
        RouteWaypoint(latitude=54.0,   longitude=-15.0,  altitude_ft=37000, timestamp_min=75),
        RouteWaypoint(latitude=55.0,   longitude=-20.0,  altitude_ft=37000, timestamp_min=100),  # Below ISSR
        RouteWaypoint(latitude=55.5,   longitude=-25.0,  altitude_ft=37000, timestamp_min=125),
        RouteWaypoint(latitude=55.0,   longitude=-30.0,  altitude_ft=37000, timestamp_min=150),
        RouteWaypoint(latitude=54.0,   longitude=-35.0,  altitude_ft=37000, timestamp_min=175),
        RouteWaypoint(latitude=52.0,   longitude=-40.0,  altitude_ft=37000, timestamp_min=200),
        RouteWaypoint(latitude=49.0,   longitude=-45.0,  altitude_ft=37000, timestamp_min=230),
        RouteWaypoint(latitude=46.0,   longitude=-50.0,  altitude_ft=37000, timestamp_min=258),
        RouteWaypoint(latitude=43.0,   longitude=-55.0,  altitude_ft=37000, timestamp_min=285),
        RouteWaypoint(latitude=41.0,   longitude=-60.0,  altitude_ft=35000, timestamp_min=315),
        RouteWaypoint(latitude=40.5,   longitude=-65.0,  altitude_ft=25000, timestamp_min=345),
        RouteWaypoint(latitude=40.641, longitude=-73.778, altitude_ft=0,    timestamp_min=444),
    ]


def _lhr_to_jfk_south() -> list[RouteWaypoint]:
    """Fuel Optimized: lateral offset 80nm south to avoid ISSR at FL390."""
    return [
        RouteWaypoint(latitude=51.477, longitude=-0.461, altitude_ft=0,     timestamp_min=0),
        RouteWaypoint(latitude=51.5,   longitude=-5.0,   altitude_ft=28000, timestamp_min=26),
        RouteWaypoint(latitude=52.0,   longitude=-10.0,  altitude_ft=35000, timestamp_min=52),
        RouteWaypoint(latitude=52.5,   longitude=-15.0,  altitude_ft=39000, timestamp_min=78),
        RouteWaypoint(latitude=53.0,   longitude=-20.0,  altitude_ft=39000, timestamp_min=104),  # South of ISSR
        RouteWaypoint(latitude=53.5,   longitude=-25.0,  altitude_ft=39000, timestamp_min=130),
        RouteWaypoint(latitude=53.0,   longitude=-30.0,  altitude_ft=39000, timestamp_min=156),
        RouteWaypoint(latitude=52.0,   longitude=-35.0,  altitude_ft=39000, timestamp_min=182),
        RouteWaypoint(latitude=50.0,   longitude=-40.0,  altitude_ft=39000, timestamp_min=210),
        RouteWaypoint(latitude=47.5,   longitude=-45.0,  altitude_ft=39000, timestamp_min=238),
        RouteWaypoint(latitude=45.0,   longitude=-50.0,  altitude_ft=39000, timestamp_min=265),
        RouteWaypoint(latitude=43.0,   longitude=-55.0,  altitude_ft=39000, timestamp_min=291),
        RouteWaypoint(latitude=41.5,   longitude=-60.0,  altitude_ft=35000, timestamp_min=320),
        RouteWaypoint(latitude=40.8,   longitude=-65.0,  altitude_ft=25000, timestamp_min=349),
        RouteWaypoint(latitude=40.641, longitude=-73.778, altitude_ft=0,    timestamp_min=456),
    ]


def _issr_polygon() -> ISSRPolygon:
    """North Atlantic ISSR zone — realistic geometry over 50°N–57°N, 14°W–32°W."""
    return ISSRPolygon(
        risk_level=RiskLevel.HIGH,
        rhi_pct=103.2,
        probability_pct=82.0,
        forecast_duration_min=40,
        confidence=0.91,
        tooltip_title="Persistent Contrail Zone",
        tooltip_description="RHi 103% · Probability 82% · Duration ~40 min · Confidence 91%",
        coordinates=[
            RouteWaypoint(latitude=57.0, longitude=-14.0, altitude_ft=39000, timestamp_min=0),
            RouteWaypoint(latitude=57.5, longitude=-20.0, altitude_ft=39000, timestamp_min=0),
            RouteWaypoint(latitude=57.0, longitude=-32.0, altitude_ft=39000, timestamp_min=0),
            RouteWaypoint(latitude=50.0, longitude=-32.0, altitude_ft=39000, timestamp_min=0),
            RouteWaypoint(latitude=50.0, longitude=-14.0, altitude_ft=39000, timestamp_min=0),
            RouteWaypoint(latitude=57.0, longitude=-14.0, altitude_ft=39000, timestamp_min=0),
        ],
    )


# ---------------------------------------------------------------------------
# Altitude Profile
# ---------------------------------------------------------------------------

def _altitude_profile_fl390() -> list[dict]:
    return [
        {"segment": "Departure", "altitude_ft": 0,     "distance_nm": 0},
        {"segment": "Climb",     "altitude_ft": 28000, "distance_nm": 80},
        {"segment": "Climb",     "altitude_ft": 35000, "distance_nm": 160},
        {"segment": "Cruise",    "altitude_ft": 39000, "distance_nm": 250},
        {"segment": "Cruise",    "altitude_ft": 39000, "distance_nm": 1400},
        {"segment": "Descent",   "altitude_ft": 25000, "distance_nm": 1550},
        {"segment": "Arrival",   "altitude_ft": 0,     "distance_nm": 1620},
    ]


def _altitude_profile_fl370() -> list[dict]:
    return [
        {"segment": "Departure", "altitude_ft": 0,     "distance_nm": 0},
        {"segment": "Climb",     "altitude_ft": 28000, "distance_nm": 80},
        {"segment": "Climb",     "altitude_ft": 35000, "distance_nm": 160},
        {"segment": "Step-Down", "altitude_ft": 37000, "distance_nm": 240},
        {"segment": "Cruise",    "altitude_ft": 37000, "distance_nm": 1400},
        {"segment": "Descent",   "altitude_ft": 25000, "distance_nm": 1555},
        {"segment": "Arrival",   "altitude_ft": 0,     "distance_nm": 1625},
    ]


def _altitude_profile_south() -> list[dict]:
    return [
        {"segment": "Departure", "altitude_ft": 0,     "distance_nm": 0},
        {"segment": "Climb",     "altitude_ft": 28000, "distance_nm": 82},
        {"segment": "Climb",     "altitude_ft": 35000, "distance_nm": 165},
        {"segment": "Cruise",    "altitude_ft": 39000, "distance_nm": 255},
        {"segment": "Cruise",    "altitude_ft": 39000, "distance_nm": 1460},
        {"segment": "Descent",   "altitude_ft": 25000, "distance_nm": 1610},
        {"segment": "Arrival",   "altitude_ft": 0,     "distance_nm": 1680},
    ]


# ---------------------------------------------------------------------------
# Mock Scenario Generator
# ---------------------------------------------------------------------------

def _mock_generate(mission_id: str) -> ScenariosResponse:
    scenarios = [
        RouteScenario(
            id="current",
            label="Current Plan",
            badge=ScenarioBadge.CURRENT,
            action="Cruise as filed at FL390 via standard NAT track.",
            waypoints=_lhr_to_jfk_fl390(),
            metrics=ScenarioMetrics(
                fuel_delta_pct=0.0,
                fuel_delta_kg=0.0,
                co2e_reduction_kg=0.0,
                contrail_reduction_pct=0.0,
                schedule_impact_min=0,
                climate_benefit_ratio=0.0,
                climate_benefit_score=12,
                dispatcher_impact="None",
                pilot_workload="Standard",
                operational_confidence=0.85,
            ),
            altitude_profile=_altitude_profile_fl390(),
            recommendation_summary=RecommendationSummary(
                headline="Filed plan — High contrail risk.",
                why="Route passes through a persistent ISSR layer between FL388–FL412 over the North Atlantic, covering ~55% of cruise phase.",
                trade_offs="No additional fuel. No schedule impact. However, contrail formation probability is 82% with significant climate forcing.",
                operational_notes="Not recommended. Green Vector AI assessment: climate impact 4.2× higher than Alternative.",
            ),
            is_recommended=False,
        ),
        RouteScenario(
            id="climate_optimized",
            label="Climate Optimized",
            badge=ScenarioBadge.RECOMMENDED,
            action="Reduce cruise altitude to FL370 between 50°N–55°N to avoid ISSR layer.",
            waypoints=_lhr_to_jfk_fl370(),
            metrics=ScenarioMetrics(
                fuel_delta_pct=+1.8,
                fuel_delta_kg=+1130.0,
                co2e_reduction_kg=2340.0,
                contrail_reduction_pct=91.0,
                schedule_impact_min=2,
                climate_benefit_ratio=4.2,
                climate_benefit_score=91,
                dispatcher_impact="Low",
                pilot_workload="Increased",
                operational_confidence=0.91,
            ),
            altitude_profile=_altitude_profile_fl370(),
            recommendation_summary=RecommendationSummary(
                headline="Recommended — Optimal climate-fuel balance.",
                why="Descending to FL370 positions the aircraft 2,000ft below the ISSR base, eliminating 91% of contrail formation risk across the North Atlantic corridor.",
                trade_offs="Fuel penalty: +1,130 kg (+1.8%). Schedule impact: +2 minutes. Climate benefit: 2,340 kg CO₂e avoided. Benefit ratio: 4.2×.",
                operational_notes="ATC coordination required for step-down at 50°N. No NOTAM conflicts. RVSM compliant at FL370.",
            ),
            is_recommended=True,
        ),
        RouteScenario(
            id="fuel_optimized",
            label="Fuel Optimized",
            badge=ScenarioBadge.ALTERNATIVE,
            action="Lateral offset 80nm south of standard NAT track, maintaining FL390.",
            waypoints=_lhr_to_jfk_south(),
            metrics=ScenarioMetrics(
                fuel_delta_pct=+3.2,
                fuel_delta_kg=+2010.0,
                co2e_reduction_kg=2100.0,
                contrail_reduction_pct=68.0,
                schedule_impact_min=14,
                climate_benefit_ratio=2.6,
                climate_benefit_score=64,
                dispatcher_impact="Medium",
                pilot_workload="Significant",
                operational_confidence=0.74,
            ),
            altitude_profile=_altitude_profile_south(),
            recommendation_summary=RecommendationSummary(
                headline="Alternative — Higher cost, moderate avoidance.",
                why="A southern lateral track avoids the ISSR zone without requiring altitude change, which may be preferred in congested airspace.",
                trade_offs="Fuel penalty: +2,010 kg (+3.2%). Schedule impact: +14 minutes. Contrail reduction: 68% — less effective than altitude avoidance.",
                operational_notes="Requires OCEANIC clearance re-issue. Track re-entry adds controller coordination workload. Not preferred unless FL370 unavailable.",
            ),
            is_recommended=False,
        ),
    ]

    return ScenariosResponse(
        mission_id=mission_id,
        scenarios=scenarios,
        issr_polygon=_issr_polygon(),
        generated_by="mock_service",
        workflow_version="1.0",
        generated_at=datetime.utcnow(),
        mock_mode=settings.mock_mode,
    )


# ---------------------------------------------------------------------------
# Future LangGraph Scenario Generator (Module 06 — stub)
# ---------------------------------------------------------------------------

async def _langgraph_generate(mission_id: str) -> ScenariosResponse:
    """
    STUB — Implement in Module 06.
    Replace with: return await langgraph_scenario_workflow.ainvoke({"mission_id": mission_id})
    """
    raise NotImplementedError("LangGraph scenario generation is not yet implemented.")
