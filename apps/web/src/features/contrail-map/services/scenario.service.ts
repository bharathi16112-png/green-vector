import { useQuery } from '@tanstack/react-query';
import type { ScenariosResponse } from '../../../../../../packages/types';
import apiClient from '../../../lib/apiClient';

async function fetchScenarios(missionId: string): Promise<ScenariosResponse> {
  const res = await apiClient.get<ScenariosResponse>(`/missions/${missionId}/scenarios`);
  return res.data;
}

export function useScenarios(missionId: string) {
  return useQuery<ScenariosResponse>({
    queryKey: ['scenarios', missionId],
    queryFn: () => fetchScenarios(missionId),
    staleTime: 60_000,
    retry: 1,
  });
}
