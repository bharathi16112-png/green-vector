import { useQuery } from '@tanstack/react-query';
import apiClient from '../../../lib/apiClient';

export interface DecisionReadiness {
  status: 'READY' | 'REVIEW_REQUIRED' | 'BLOCKED';
  summary: string;
  blocking_reasons: string[];
}

export interface RecommendationSummaryDTO {
  title: string;
  recommended_action: string;
  confidence: number;
  reasoning_summary: string;
  recommendation_status: string;
  version: string;
  generated_at: string;
  workflow_version: string;
}

export interface TradeOffSummaryDTO {
  current_altitude_ft: number;
  recommended_altitude_ft: number;
  fuel_delta_pct: number;
  co2e_delta_kg: number;
  contrail_reduction_pct: number;
  altitude_change_ft: number;
  schedule_impact_minutes: number;
  climate_benefit_score?: number;
  current_contrail_risk: string;
  recommended_contrail_risk: string;
}

export interface EvidenceSummaryDTO {
  source: string;
  status: string;
  confidence: number;
  summary: string;
  impact: string;
  last_updated: string;
}

export interface OperationalImpactDTO {
  passengers: string;
  schedule: string;
  fuel: string;
  crew: string;
  safety: string;
}

export interface DispatcherActionDTO {
  action: 'APPROVE' | 'REJECT' | 'REQUEST_SCENARIO';
  label: string;
  description: string;
}

export interface DecisionSummaryResponse {
  mission_id: string;
  flight_number: string;
  origin: string;
  destination: string;
  aircraft_model: string;
  status: string;
  readiness: DecisionReadiness;
  recommendation: RecommendationSummaryDTO;
  tradeoffs: TradeOffSummaryDTO;
  evidence: EvidenceSummaryDTO[];
  operational_impact: OperationalImpactDTO;
  confidence: number;
  dispatcher_actions: DispatcherActionDTO[];
}

const fetchDecisionSummary = async (missionId: string): Promise<DecisionSummaryResponse> => {
  const res = await apiClient.get<DecisionSummaryResponse>(`/missions/${missionId}/decision-summary`);
  return res.data;
};

export function useDecisionSummary(missionId: string) {
  return useQuery({
    queryKey: ['decision-summary', missionId],
    queryFn: () => fetchDecisionSummary(missionId),
    staleTime: 30_000,
  });
}
