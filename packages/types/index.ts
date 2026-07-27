export interface User {
  id: string;
  email: string;
  name: string;
  role: string;
}

export interface Flight {
  id: string;
  flight_number: string;
  origin: string;
  destination: string;
  departure_time: string;
  arrival_time: string;
  status: string;
}

export interface Scenario {
  id: string;
  name: string;
  description?: string;
  parameters: Record<string, any>;
}

export interface Recommendation {
  id: string;
  scenario_id: string;
  action: string;
  impact_score: number;
}

export interface AgentResult {
  id: string;
  agent_name: string;
  status: string;
  data: Record<string, any>;
}

export interface Mission {
  id: string;
  flight_id: string;
  status: string;
  scenarios: Scenario[];
}
