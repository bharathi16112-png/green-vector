"""
Weather Intelligence Agent

MOCK IMPLEMENTATION — Module 03/04.

In Module 05, replace the body of `analyze()` with a real LangGraph node
that calls a weather API (e.g., ECMWF Open Data) and returns structured results.

The function signature and return type must NOT change — only the implementation.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class WeatherResult:
    origin_metar: str
    destination_metar: str
    enroute_significant_weather: str
    rhi_at_cruise_pct: float       # Relative Humidity over Ice at cruise altitude (%)
    issr_detected: bool
    issr_altitude_range: str
    wind_component_kts: float      # Negative = headwind
    confidence: float
    analyzed_at: datetime


async def analyze(mission_id: str, origin: str, destination: str, altitude_ft: int) -> WeatherResult:
    """
    Analyze weather conditions for a mission route.

    Module 05: Replace with real ECMWF / NOAA API call.
    """
    return WeatherResult(
        origin_metar="EGLL 271220Z 27010KT 9999 FEW025 14/08 Q1018",
        destination_metar="KJFK 271220Z 24015KT 9999 SCT045 22/14 A2992",
        enroute_significant_weather="Moderate turbulence FL300-FL400 over 50N-55N. Clear above FL410.",
        rhi_at_cruise_pct=103.2,
        issr_detected=True,
        issr_altitude_range="FL388–FL412",
        wind_component_kts=-65.0,
        confidence=0.96,
        analyzed_at=datetime.utcnow(),
    )
