"""
Scenario Service

Generates route scenarios and ISSR polygon data for the Contrail Intelligence view.

ARCHITECTURE NOTE:
This service is the ONLY place that knows about mock vs. LangGraph scenario generation.
In Module 06, replace `_mock_generate()` with a LangGraph Scenario Generator node call.
The API contract (ScenariosResponse) will NOT change.

Great-circle waypoints are now generated per-mission using the actual origin/destination
airports from the MissionRecord. Coordinates are deterministic and replay-safe.
"""

import logging
import math
from datetime import datetime
from typing import Optional

from app.core.config import settings
from app.schemas.domain import (
    ScenariosResponse, RouteScenario, RouteWaypoint, ISSRPolygon,
    ScenarioMetrics, RecommendationSummary, ScenarioBadge, RiskLevel
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Airport coordinate registry
# Covers all 8 seeded missions. Add more as needed.
# ---------------------------------------------------------------------------
_AIRPORT_COORDS: dict[str, tuple[float, float]] = {
    # ICAO: (latitude, longitude)
    "EGLL": (51.477, -0.461),    # London Heathrow
    "KJFK": (40.641, -73.778),   # New York JFK
    "KBOS": (42.365, -71.010),   # Boston Logan
    "EGPH": (55.950, -3.372),    # Edinburgh
    "RJTT": (35.553, 139.781),   # Tokyo Haneda
    "KLAX": (33.943, -118.408),  # Los Angeles
    "KORD": (41.978, -87.905),   # Chicago O'Hare
    "WSSS": (1.359, 103.989),    # Singapore Changi
    "EDDF": (50.026, 8.543),     # Frankfurt
}

# ---------------------------------------------------------------------------
# Great-circle interpolation
# ---------------------------------------------------------------------------

def _interpolate_gc(
    lat1: float, lon1: float,
    lat2: float, lon2: float,
    n_points: int,
) -> list[tuple[float, float]]:
    """
    Returns n_points evenly spaced along the great-circle from (lat1,lon1)
    to (lat2,lon2), inclusive of endpoints.
    """
    lat1r, lon1r = math.radians(lat1), math.radians(lon1)
    lat2r, lon2r = math.radians(lat2), math.radians(lon2)

    # Angular distance
    d = 2 * math.asin(math.sqrt(
        math.sin((lat2r - lat1r) / 2) ** 2
        + math.cos(lat1r) * math.cos(lat2r) * math.sin((lon2r - lon1r) / 2) ** 2
    ))

    points: list[tuple[float, float]] = []
    for i in range(n_points):
        if d < 1e-10:
            points.append((lat1, lon1))
            continue
        f = i / (n_points - 1)
        A = math.sin((1 - f) * d) / math.sin(d)
        B = math.sin(f * d) / math.sin(d)
        x = A * math.cos(lat1r) * math.cos(lon1r) + B * math.cos(lat2r) * math.cos(lon2r)
        y = A * math.cos(lat1r) * math.sin(lon1r) + B * math.cos(lat2r) * math.sin(lon2r)
        z = A * math.sin(lat1r) + B * math.sin(lat2r)
        lat = math.degrees(math.atan2(z, math.sqrt(x * x + y * y)))
        lon = math.degrees(math.atan2(y, x))
        points.append((round(lat, 3), round(lon, 3)))
    return points


def _gc_distance_nm(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in nautical miles."""
    lat1r, lon1r = math.radians(lat1), math.radians(lon1)
    lat2r, lon2r = math.radians(lat2), math.radians(lon2)
    d = 2 * math.asin(math.sqrt(
        math.sin((lat2r - lat1r) / 2) ** 2
        + math.cos(lat1r) * math.cos(lat2r) * math.sin((lon2r - lon1r) / 2) ** 2
    ))
    return round(math.degrees(d) * 60, 0)


# ---------------------------------------------------------------------------
# Route builders (per-mission, great-circle based)
# ---------------------------------------------------------------------------

_N_WAYPOINTS = 15   # Waypoints per route (including origin + destination)
_CRUISE_SPEED_KT = 490  # approximate A350/B787 cruise speed


def _build_waypoints(
    origin: tuple[float, float],
    dest: tuple[float, float],
    cruise_alt_ft: int,
    lat_offset: float = 0.0,
    lon_offset: float = 0.0,
) -> list[RouteWaypoint]:
    """
    Builds a waypoint list from origin to dest at the given cruise altitude.
    lat_offset / lon_offset nudge intermediate waypoints for avoidance routes.
    """
    pts = _interpolate_gc(origin[0], origin[1], dest[0], dest[1], _N_WAYPOINTS)
    total_dist_nm = _gc_distance_nm(origin[0], origin[1], dest[0], dest[1])

    waypoints: list[RouteWaypoint] = []
    n = len(pts)
    for i, (lat, lon) in enumerate(pts):
        f = i / (n - 1)  # 0.0 → 1.0

        # Apply offset to intermediate points only (not origin/dest)
        if 0 < i < n - 1:
            lat += lat_offset * math.sin(math.pi * f)
            lon += lon_offset * math.sin(math.pi * f)

        # Altitude profile: climb 0→25%, cruise 25→75%, descend 75→100%
        if f < 0.08:
            alt = 0
        elif f < 0.20:
            alt = int(cruise_alt_ft * 0.65 * ((f - 0.08) / 0.12))
        elif f < 0.30:
            alt = int(cruise_alt_ft * 0.65 + (cruise_alt_ft * 0.35) * ((f - 0.20) / 0.10))
        elif f > 0.92:
            alt = 0
        elif f > 0.80:
            alt = int(cruise_alt_ft * ((0.92 - f) / 0.12))
        else:
            alt = cruise_alt_ft

        # Timestamp based on approximate speed
        dist_so_far_nm = total_dist_nm * f
        timestamp_min = int(dist_so_far_nm / _CRUISE_SPEED_KT * 60)

        waypoints.append(RouteWaypoint(
            latitude=round(lat, 3),
            longitude=round(lon, 3),
            altitude_ft=alt,
            timestamp_min=timestamp_min,
        ))

    return waypoints


def _build_altitude_profile(cruise_alt_ft: int, total_dist_nm: float) -> list[dict]:
    return [
        {"segment": "Departure", "altitude_ft": 0,              "distance_nm": 0},
        {"segment": "Climb",     "altitude_ft": int(cruise_alt_ft * 0.65), "distance_nm": int(total_dist_nm * 0.10)},
        {"segment": "Cruise",    "altitude_ft": cruise_alt_ft,  "distance_nm": int(total_dist_nm * 0.25)},
        {"segment": "Cruise",    "altitude_ft": cruise_alt_ft,  "distance_nm": int(total_dist_nm * 0.75)},
        {"segment": "Descent",   "altitude_ft": int(cruise_alt_ft * 0.55), "distance_nm": int(total_dist_nm * 0.88)},
        {"segment": "Arrival",   "altitude_ft": 0,              "distance_nm": int(total_dist_nm)},
    ]


# ---------------------------------------------------------------------------
# ISSR polygon builder
# Placed mid-route between 30%–60% of cruise phase, offset slightly north.
# ---------------------------------------------------------------------------

def _build_issr_polygon(
    origin: tuple[float, float],
    dest: tuple[float, float],
    contrail_risk: str,
    contrail_impact_score: float,
) -> ISSRPolygon:
    """
    Generates a realistic ISSR polygon centred along the route's cruise segment.
    Size and RHi scale with the mission's contrail_impact_score.
    """
    # Centre point: 40% along the great circle
    centre_pts = _interpolate_gc(origin[0], origin[1], dest[0], dest[1], 11)
    cx, cy = centre_pts[4]  # 40% point

    # Scale polygon size with impact score (0–100 → 2°–8° half-span)
    half_span_lat = 2.0 + (contrail_impact_score / 100.0) * 6.0
    half_span_lon = half_span_lat * 2.2  # wider than tall

    rhi = 95.0 + (contrail_impact_score / 100.0) * 15.0
    prob = 40.0 + (contrail_impact_score / 100.0) * 50.0
    duration = 25 + int(contrail_impact_score / 100.0 * 25)
    confidence = round(0.75 + (contrail_impact_score / 100.0) * 0.20, 2)

    risk_map = {
        "HIGH": RiskLevel.HIGH,
        "MEDIUM": RiskLevel.MEDIUM,
        "LOW": RiskLevel.LOW,
    }
    risk_level = risk_map.get(contrail_risk.upper(), RiskLevel.MEDIUM)

    coords = [
        RouteWaypoint(latitude=round(cx + half_span_lat, 2),  longitude=round(cy - half_span_lon * 0.5, 2), altitude_ft=39000, timestamp_min=0),
        RouteWaypoint(latitude=round(cx + half_span_lat, 2),  longitude=round(cy + half_span_lon * 0.5, 2), altitude_ft=39000, timestamp_min=0),
        RouteWaypoint(latitude=round(cx,                2),   longitude=round(cy + half_span_lon,         2), altitude_ft=39000, timestamp_min=0),
        RouteWaypoint(latitude=round(cx - half_span_lat, 2),  longitude=round(cy + half_span_lon * 0.5, 2), altitude_ft=39000, timestamp_min=0),
        RouteWaypoint(latitude=round(cx - half_span_lat, 2),  longitude=round(cy - half_span_lon * 0.5, 2), altitude_ft=39000, timestamp_min=0),
        RouteWaypoint(latitude=round(cx,                2),   longitude=round(cy - half_span_lon,         2), altitude_ft=39000, timestamp_min=0),
        # close polygon
        RouteWaypoint(latitude=round(cx + half_span_lat, 2),  longitude=round(cy - half_span_lon * 0.5, 2), altitude_ft=39000, timestamp_min=0),
    ]

    return ISSRPolygon(
        risk_level=risk_level,
        rhi_pct=round(rhi, 1),
        probability_pct=round(prob, 1),
        forecast_duration_min=duration,
        confidence=confidence,
        tooltip_title="Persistent Contrail Zone",
        tooltip_description=(
            f"RHi {rhi:.1f}% · Probability {prob:.0f}% · "
            f"Duration ~{duration} min · Confidence {confidence * 100:.0f}%"
        ),
        coordinates=coords,
    )


# ---------------------------------------------------------------------------
# Public Interface
# ---------------------------------------------------------------------------

async def get_scenarios(
    mission_id: str,
    origin: str = "EGLL",
    destination: str = "KJFK",
    contrail_risk: str = "HIGH",
    contrail_impact_score: float = 85.0,
    flight_number: str = "BA117",
) -> ScenariosResponse:
    """
    Entry point. Accepts mission context so scenarios are route-specific.
    Falls through to mock if LangGraph is not available.
    """
    if settings.mock_mode:
        return _mock_generate(
            mission_id, origin, destination,
            contrail_risk, contrail_impact_score, flight_number,
        )

    try:
        return await _langgraph_generate(mission_id)
    except NotImplementedError:
        logger.warning(
            "LangGraph scenario generation not implemented; falling back to intelligence service",
            extra={"mission_id": mission_id},
        )
        return _mock_generate(
            mission_id, origin, destination,
            contrail_risk, contrail_impact_score, flight_number,
        )


# ---------------------------------------------------------------------------
# Per-mission scenario generator
# ---------------------------------------------------------------------------

def _mock_generate(
    mission_id: str,
    origin: str,
    destination: str,
    contrail_risk: str,
    contrail_impact_score: float,
    flight_number: str,
) -> ScenariosResponse:
    """
    Generates three route scenarios specific to this mission's actual
    origin and destination airports using great-circle geometry.

    Each scenario has a visually distinct 2D horizontal path so all three
    are clearly distinguishable on the map:
      - Current plan:        direct great-circle, slight northward bow (+2.5°)
      - Climate optimised:   altitude step-down + mild southward bow (-1.5°)
        to avoid the ISSR zone both laterally and vertically
      - Fuel optimised:      large southward lateral offset (-3.5°) at cruise FL
    """
    orig_coords = _AIRPORT_COORDS.get(origin, (51.477, -0.461))
    dest_coords = _AIRPORT_COORDS.get(destination, (40.641, -73.778))
    total_dist_nm = _gc_distance_nm(orig_coords[0], orig_coords[1], dest_coords[0], dest_coords[1])

    # Cruise altitude depends on route length
    if total_dist_nm < 300:
        fl_high, fl_low = 29000, 27000
    elif total_dist_nm < 1500:
        fl_high, fl_low = 37000, 35000
    else:
        fl_high, fl_low = 39000, 37000

    # Risk-scaled metrics
    risk_factor = contrail_impact_score / 100.0
    co2e_reduction = round(1200.0 + risk_factor * 1400.0, 0)
    contrail_reduction_pct = round(70.0 + risk_factor * 25.0, 1)
    benefit_ratio = round(2.5 + risk_factor * 2.5, 1)
    benefit_score = int(55 + risk_factor * 40)

    # Lateral offset magnitudes — scale slightly with route length so short
    # hops still show visible separation on the map. Cap at 2.5× to prevent
    # extreme divergence on very long routes (e.g. LHR→LAX).
    bow_scale = min(max(1.0, total_dist_nm / 1200.0), 2.2)

    # --- Scenario 1: Current plan (slight northward bow — standard NAT track) ---
    current_wps = _build_waypoints(orig_coords, dest_coords, fl_high,
                                   lat_offset=+2.0 * bow_scale)
    current_profile = _build_altitude_profile(fl_high, total_dist_nm)

    # --- Scenario 2: Climate optimised (lower altitude + mild southward bow) ---
    # Route dips slightly south and descends 2,000 ft to stay below ISSR base.
    climate_wps = _build_waypoints(orig_coords, dest_coords, fl_low,
                                   lat_offset=-1.2 * bow_scale)
    climate_profile = _build_altitude_profile(fl_low, total_dist_nm)

    # --- Scenario 3: Fuel optimised (large southward lateral offset at cruise FL) ---
    lateral_wps = _build_waypoints(orig_coords, dest_coords, fl_high,
                                   lat_offset=-2.8 * bow_scale)
    lateral_profile = _build_altitude_profile(fl_high, total_dist_nm)

    # estimated flight time in minutes
    est_time_min = int(total_dist_nm / _CRUISE_SPEED_KT * 60)

    issr = _build_issr_polygon(orig_coords, dest_coords, contrail_risk, contrail_impact_score)

    scenarios = [
        RouteScenario(
            id="current",
            label="Current Plan",
            badge=ScenarioBadge.CURRENT,
            action=f"Cruise as filed at FL{fl_high // 100} via standard track {origin}→{destination}.",
            waypoints=current_wps,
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
            altitude_profile=current_profile,
            recommendation_summary=RecommendationSummary(
                headline=f"Filed plan — {contrail_risk.title()} contrail risk.",
                why=(
                    f"Route {origin}→{destination} at FL{fl_high // 100} passes through a "
                    f"persistent ISSR layer during the cruise phase. "
                    f"Contrail formation probability: {issr.probability_pct:.0f}%."
                ),
                trade_offs=(
                    f"No additional fuel or schedule impact. "
                    f"However, contrail formation probability is {issr.probability_pct:.0f}% "
                    f"with significant climate forcing (RHi {issr.rhi_pct:.1f}%)."
                ),
                operational_notes=(
                    f"Not recommended. Green Vector AI assessment: climate impact "
                    f"{benefit_ratio:.1f}× higher than Climate Optimized alternative."
                ),
            ),
            is_recommended=False,
        ),
        RouteScenario(
            id="climate_optimized",
            label="Climate Optimized",
            badge=ScenarioBadge.RECOMMENDED,
            action=f"Step down to FL{fl_low // 100} through ISSR corridor to avoid contrail formation.",
            waypoints=climate_wps,
            metrics=ScenarioMetrics(
                fuel_delta_pct=round(1.2 + risk_factor * 0.8, 1),
                fuel_delta_kg=round(800.0 + risk_factor * 600.0, 0),
                co2e_reduction_kg=co2e_reduction,
                contrail_reduction_pct=contrail_reduction_pct,
                schedule_impact_min=2,
                climate_benefit_ratio=benefit_ratio,
                climate_benefit_score=benefit_score,
                dispatcher_impact="Low",
                pilot_workload="Increased",
                operational_confidence=0.91,
            ),
            altitude_profile=climate_profile,
            recommendation_summary=RecommendationSummary(
                headline="Recommended — Optimal climate-fuel balance.",
                why=(
                    f"Descending to FL{fl_low // 100} positions the aircraft below the ISSR base, "
                    f"eliminating {contrail_reduction_pct:.0f}% of contrail formation risk "
                    f"on the {origin}→{destination} corridor."
                ),
                trade_offs=(
                    f"Fuel penalty: +{round(800.0 + risk_factor * 600.0, 0):.0f} kg "
                    f"(+{round(1.2 + risk_factor * 0.8, 1):.1f}%). "
                    f"Schedule impact: +2 min. "
                    f"Climate benefit: {co2e_reduction:.0f} kg CO₂e avoided. "
                    f"Benefit ratio: {benefit_ratio:.1f}×."
                ),
                operational_notes=(
                    "ATC coordination required for step-down. "
                    "No NOTAM conflicts. RVSM compliant."
                ),
            ),
            is_recommended=True,
        ),
        RouteScenario(
            id="fuel_optimized",
            label="Fuel Optimized",
            badge=ScenarioBadge.ALTERNATIVE,
            action=f"Lateral offset south of standard {origin}→{destination} track, maintaining FL{fl_high // 100}.",
            waypoints=lateral_wps,
            metrics=ScenarioMetrics(
                fuel_delta_pct=round(2.8 + risk_factor * 0.6, 1),
                fuel_delta_kg=round(1600.0 + risk_factor * 600.0, 0),
                co2e_reduction_kg=round(co2e_reduction * 0.78, 0),
                contrail_reduction_pct=round(contrail_reduction_pct * 0.72, 1),
                schedule_impact_min=12,
                climate_benefit_ratio=round(benefit_ratio * 0.62, 1),
                climate_benefit_score=int(benefit_score * 0.72),
                dispatcher_impact="Medium",
                pilot_workload="Significant",
                operational_confidence=0.74,
            ),
            altitude_profile=lateral_profile,
            recommendation_summary=RecommendationSummary(
                headline="Alternative — Higher cost, moderate avoidance.",
                why=(
                    f"A southern lateral track avoids the ISSR zone without requiring an altitude "
                    f"change, which may be preferred when FL{fl_low // 100} is unavailable."
                ),
                trade_offs=(
                    f"Fuel penalty: +{round(1600.0 + risk_factor * 600.0, 0):.0f} kg "
                    f"(+{round(2.8 + risk_factor * 0.6, 1):.1f}%). "
                    f"Schedule impact: +12 min. "
                    f"Contrail reduction: {round(contrail_reduction_pct * 0.72, 0):.0f}% — "
                    f"less effective than altitude avoidance."
                ),
                operational_notes=(
                    "Requires oceanic clearance re-issue. Track re-entry adds controller "
                    "coordination workload. Not preferred unless altitude change unavailable."
                ),
            ),
            is_recommended=False,
        ),
    ]

    return ScenariosResponse(
        mission_id=mission_id,
        scenarios=scenarios,
        issr_polygon=issr,
        generated_by="green_vector_intelligence",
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
