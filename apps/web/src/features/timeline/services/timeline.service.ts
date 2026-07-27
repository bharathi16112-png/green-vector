import { useQuery } from '@tanstack/react-query';
import type { AgentStatusEnum, ExplainabilityEvidence } from '../../../../../../packages/types';

export const TimelineEventType = {
  MISSION_CREATED: "MISSION_CREATED",
  AGENT_STARTED: "AGENT_STARTED",
  AGENT_COMPLETED: "AGENT_COMPLETED",
  LLM_STARTED: "LLM_STARTED",
  LLM_COMPLETED: "LLM_COMPLETED",
  DISPATCHER_DECISION: "DISPATCHER_DECISION",
  MISSION_COMPLETED: "MISSION_COMPLETED"
} as const;

export type TimelineEventType = typeof TimelineEventType[keyof typeof TimelineEventType];

export interface TimelineEventMetadata {
  execution_id?: string;
  llm_metadata?: any;
  confidence?: number;
  token_usage?: number;
  evidence?: ExplainabilityEvidence[];
  decision_action?: string;
  reasoning?: string;
}

export interface TimelineEvent {
  id: string;
  sequence: number;
  timestamp: string;
  event_type: TimelineEventType;
  title: string;
  summary: string;
  agent_name?: string;
  status: AgentStatusEnum;
  duration_ms?: number;
  metadata: TimelineEventMetadata;
}

export interface TimelineSummary {
  workflow_version: string;
  execution_time_ms: number;
  total_agents: number;
  successful_agents: number;
  failed_agents: number;
  llm_calls: number;
  dispatcher_decision?: string;
}

export interface ExecutionTimelineResponse {
  mission_id: string;
  execution_id: string;
  summary: TimelineSummary;
  events: TimelineEvent[];
}

const fetchTimeline = async (missionId: string): Promise<ExecutionTimelineResponse> => {
  const response = await fetch(`/api/v1/missions/${missionId}/timeline`);
  if (!response.ok) {
    throw new Error('Failed to fetch mission timeline');
  }
  return response.json();
};

export function useTimeline(missionId: string) {
  return useQuery({
    queryKey: ['mission-timeline', missionId],
    queryFn: () => fetchTimeline(missionId),
    staleTime: 5000,
  });
}
