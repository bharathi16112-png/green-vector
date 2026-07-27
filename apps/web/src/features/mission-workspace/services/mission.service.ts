import { useQuery, useMutation } from '@tanstack/react-query';
import type { MissionState, DispatcherDecision, DecisionResponse } from '../../../../../../packages/types';

const API_BASE = 'http://localhost:8000/api/v1';

// ---------------------------------------------------------------------------
// API Functions
// ---------------------------------------------------------------------------

async function fetchMission(missionId: string): Promise<MissionState> {
  const res = await fetch(`${API_BASE}/missions/${missionId}`);
  if (!res.ok) throw new Error(`Failed to fetch mission ${missionId}`);
  return res.json();
}

async function postDecision(
  missionId: string,
  decision: DispatcherDecision
): Promise<DecisionResponse> {
  const res = await fetch(`${API_BASE}/missions/${missionId}/decision`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(decision),
  });
  if (!res.ok) throw new Error('Failed to submit decision');
  return res.json();
}

// ---------------------------------------------------------------------------
// TanStack Query Hooks
// ---------------------------------------------------------------------------

export function useMission(missionId: string) {
  return useQuery<MissionState>({
    queryKey: ['mission', missionId],
    queryFn: () => fetchMission(missionId),
    staleTime: 30_000,
    retry: 1,
  });
}

export function useSubmitDecision(missionId: string) {
  return useMutation<DecisionResponse, Error, DispatcherDecision>({
    mutationFn: (decision) => postDecision(missionId, decision),
  });
}
