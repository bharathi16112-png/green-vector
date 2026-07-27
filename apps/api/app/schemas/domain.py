from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class User(BaseModel):
    id: str
    email: str
    name: str
    role: str

class Flight(BaseModel):
    id: str
    flight_number: str
    origin: str
    destination: str
    departure_time: datetime
    arrival_time: datetime
    status: str

class Scenario(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    parameters: dict

class Recommendation(BaseModel):
    id: str
    scenario_id: str
    action: str
    impact_score: float

class AgentResult(BaseModel):
    id: str
    agent_name: str
    status: str
    data: dict

class Mission(BaseModel):
    id: str
    flight_id: str
    status: str
    scenarios: List[Scenario] = []
