import { useQuery } from '@tanstack/react-query';

export interface ReplaySnapshot {
  current_agent?: string;
  recommendation_status?: string;
  fuel_delta_pct?: number;
  contrail_risk?: string;
  co2e_reduction?: number;
  confidence?: number;
  dispatcher_decision?: string;
}

export interface ReplayFrameDetails {
  execution_id?: string;
  llm_metadata?: any;
  agent_metadata?: any;
  evidence?: any;
}

export interface ReplayFrame {
  sequence: number;
  timestamp: string;
  event_type: string;
  title: string;
  summary: string;
  duration_ms?: number;
  accumulated_duration_ms: number;
  snapshot: ReplaySnapshot;
  details: ReplayFrameDetails;
}

export interface ReplayMissionResponse {
  mission_id: string;
  execution_id: string;
  workflow_version: string;
  total_execution_time_ms: number;
  total_frames: number;
  replay_frames: ReplayFrame[];
}

const fetchReplay = async (missionId: string): Promise<ReplayMissionResponse> => {
  const response = await fetch(`/api/v1/missions/${missionId}/replay`);
  if (!response.ok) {
    throw new Error('Failed to fetch mission replay');
  }
  return response.json();
};

export function useReplay(missionId: string) {
  return useQuery({
    queryKey: ['mission-replay', missionId],
    queryFn: () => fetchReplay(missionId),
    staleTime: Infinity, // Replay is immutable, cache forever
  });
}
