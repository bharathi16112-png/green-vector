export interface User {
  id: string;
  email: string;
  name: string;
  role: string;
}

export interface Aircraft {
  id: string;
  tail_number: string;
  model: string;
}

export interface Flight {
  id: string;
  flight_number: string;
  origin: string;
  destination: string;
  departure_time: string;
  arrival_time: string;
}

export interface Weather {
  condition: string;
  temperature: number;
  wind_speed: number;
}

export interface Route {
  id: string;
  waypoints: string[];
}

export interface ContrailAnalysis {
  risk_level: string;
  impact_score: number;
}

export interface Recommendation {
  id: string;
  action: string;
  impact_score: number;
}

export interface Decision {
  status: string;
  reason?: string;
  timestamp: string;
}

export interface Verification {
  verified: boolean;
  notes?: string;
}

export interface Mission {
  id: string;
  status: string;
  priority: string;
  flight: Flight;
  aircraft?: Aircraft;
  weather?: Weather;
  weatherSummary?: string;
  route?: Route;
  contrail_analysis?: ContrailAnalysis;
  analysisStatus?: string;
  recommendations: Recommendation[];
  dispatcher_decision?: Decision;
  captain_decision?: Decision;
  verification?: Verification;
  lastUpdated: string;
}

export interface AgentResult {
  id: string;
  agent_name: string;
  status: string;
  data: Record<string, any>;
}
