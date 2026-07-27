import { useQuery } from '@tanstack/react-query';
import type { ScenariosResponse } from '../../../../../../packages/types';

const API_BASE = 'http://localhost:8000/api/v1';

async function fetchScenarios(missionId: string): Promise<ScenariosResponse> {
  const res = await fetch(`${API_BASE}/missions/${missionId}/scenarios`);
  if (!res.ok) throw new Error(`Failed to fetch scenarios for ${missionId}`);
  return res.json();
}

export function useScenarios(missionId: string) {
  return useQuery<ScenariosResponse>({
    queryKey: ['scenarios', missionId],
    queryFn: () => fetchScenarios(missionId),
    staleTime: 60_000,
    retry: 1,
  });
}
