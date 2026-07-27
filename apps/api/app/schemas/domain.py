from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

class User(BaseModel):
    id: str
    email: str
    name: str
    role: str

class Aircraft(BaseModel):
    id: str
    tail_number: str
    model: str

class Flight(BaseModel):
    id: str
    flight_number: str
    origin: str
    destination: str
    departure_time: datetime
    arrival_time: datetime

class Weather(BaseModel):
    condition: str
    temperature: float
    wind_speed: float

class Route(BaseModel):
    id: str
    waypoints: List[str]

class ContrailAnalysis(BaseModel):
    risk_level: str
    impact_score: float

class Recommendation(BaseModel):
    id: str
    action: str
    impact_score: float

class Decision(BaseModel):
    status: str
    reason: Optional[str] = None
    timestamp: datetime

class Verification(BaseModel):
    verified: bool
    notes: Optional[str] = None

class Mission(BaseModel):
    id: str
    status: str
    priority: str
    flight: Flight
    aircraft: Optional[Aircraft] = None
    weather: Optional[Weather] = None
    weatherSummary: Optional[str] = None
    route: Optional[Route] = None
    contrail_analysis: Optional[ContrailAnalysis] = None
    analysisStatus: Optional[str] = None
    recommendations: List[Recommendation] = []
    dispatcher_decision: Optional[Decision] = None
    captain_decision: Optional[Decision] = None
    verification: Optional[Verification] = None
    lastUpdated: datetime

class AgentResult(BaseModel):
    id: str
    agent_name: str
    status: str
    data: Dict[str, Any]
