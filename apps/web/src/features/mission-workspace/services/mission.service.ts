import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import type { MissionState, DispatcherDecision, DecisionResponse } from '../../../../../../packages/types';
import apiClient from '../../../lib/apiClient';

// ---------------------------------------------------------------------------
// API Functions
// ---------------------------------------------------------------------------

async function fetchMission(missionId: string): Promise<MissionState> {
  const res = await apiClient.get<MissionState>(`/missions/${missionId}`);
  return res.data;
}

async function postDecision(
  missionId: string,
  decision: DispatcherDecision
): Promise<DecisionResponse> {
  try {
    const res = await apiClient.post<DecisionResponse>(`/missions/${missionId}/decision`, decision);
    return res.data;
  } catch (err: any) {
    const status = err?.response?.status;
    const errorData = err?.response?.data ?? null;
    const detail = errorData?.detail ?? 'Failed to submit decision';
    const e = Object.assign(new Error(detail), { status, response: { data: errorData } });
    throw e;
  }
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
  const queryClient = useQueryClient();

  return useMutation<DecisionResponse, Error, DispatcherDecision>({
    mutationFn: (decision) => postDecision(missionId, decision),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['mission', missionId] });
      queryClient.invalidateQueries({ queryKey: ['timeline', missionId] });
      queryClient.invalidateQueries({ queryKey: ['governance', missionId] });
      queryClient.invalidateQueries({ queryKey: ['decisions', missionId] });
    },
  });
}
