from pydantic import BaseModel
from typing import Optional

class WeatherOutput(BaseModel):
    temperature: float
    humidity: float
    wind_speed: float
    turbulence: str

class ContrailOutput(BaseModel):
    risk_level: str
    probability: float
    affected_area: str
    recommendation: str

class FuelOutput(BaseModel):
    fuel_saved_kg: int
    estimated_cost_saved: float
    optimal_altitude: int

class SafetyOutput(BaseModel):
    hazard_detected: bool
    severity: str
    mitigation: str

class ExplainabilityOutput(BaseModel):
    reasoning: str
    confidence: float
    factors: list[str]
