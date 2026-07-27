from pydantic import BaseModel, Field
from typing import Optional

from .agent_outputs import (
    WeatherOutput,
    ContrailOutput,
    FuelOutput,
    SafetyOutput,
    ExplainabilityOutput
)

class AgentContext(BaseModel):
    weather: Optional[WeatherOutput] = None
    contrail: Optional[ContrailOutput] = None
    fuel: Optional[FuelOutput] = None
    safety: Optional[SafetyOutput] = None
    explainability: Optional[ExplainabilityOutput] = None
