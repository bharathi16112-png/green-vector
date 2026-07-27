/**
 * Green Vector Mission Control — Shared TypeScript Interfaces
 *
 * LOCKED API CONTRACT (Module 03+)
 * These interfaces mirror the Pydantic models in apps/api/app/schemas/domain.py.
 * They are designed to be LangGraph-ready. In Module 05, only the backend
 * orchestration implementation changes — not these interfaces.
 */

// ---------------------------------------------------------------------------
// Enums
// ---------------------------------------------------------------------------

export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'UNKNOWN';

export type MissionStatus =
  | 'DRAFT'
  | 'ANALYZING'
  | 'PENDING_REVIEW'
  | 'IN_PROGRESS'
  | 'DISPATCHED'
  | 'CLOSED';

export type AgentStatusEnum = 'WAITING' | 'RUNNING' | 'COMPLETED' | 'FAILED';

export type DecisionEnum = 'APPROVE' | 'REJECT' | 'REQUEST_SCENARIO';

export type ImpactLevel = 'LOW' | 'MEDIUM' | 'HIGH';

// ---------------------------------------------------------------------------
// Core Mission Models (Operations Center List)
// ---------------------------------------------------------------------------

export interface Flight {
  id: string;
  flight_number: string;
  origin: string;
  destination: string;
  departure_time: string;
  arrival_time: string;
}

export interface Aircraft {
  id: string;
  tail_number: string;
  model: string;
}

export interface ContrailAnalysis {
  risk_level: RiskLevel;
  impact_score: number;
}

export interface Mission {
  id: string;
  status: MissionStatus;
  priority: string;
  flight: Flight;
  aircraft?: Aircraft;
  weatherSummary?: string;
  contrail_analysis?: ContrailAnalysis;
  analysisStatus?: string;
  lastUpdated?: string;
}

// ---------------------------------------------------------------------------
// LangGraph-Ready Detail Models (Mission Workspace)
// ---------------------------------------------------------------------------

export interface MissionOverview {
  mission_id: string;
  flight_number: string;
  origin: string;
  destination: string;
  aircraft_model: string;
  tail_number: string;
  departure_time: string;
  assigned_dispatcher: string;
  status: MissionStatus;
  contrail_risk: RiskLevel;
  priority: string;
}

export interface RecommendationOption {
  label: string;           // "Current Plan", "Alternative A", "Alternative B"
  action: string;
  altitude_ft: number;
  fuel_delta_pct: number;  // % change vs current
  co2e_reduction_kg: number;
  contrail_risk: RiskLevel;
  confidence: number;      // 0.0 to 1.0
  notes: string;
}

export interface AIRecommendation {
  recommended_option: string;
  reasoning_summary: string;
  options: RecommendationOption[];
  confidence: number;
  uncertainty: string;
  generated_at: string;
}

export interface TradeOffMetrics {
  current_altitude_ft: number;
  recommended_altitude_ft: number;
  current_fuel_kg: number;
  recommended_fuel_kg: number;
  fuel_delta_pct: number;
  current_contrail_risk: RiskLevel;
  recommended_contrail_risk: RiskLevel;
  current_climate_impact: string;
  recommended_climate_impact: string;
  current_flight_time_min: number;
  recommended_flight_time_min: number;
}

export interface ExplainabilityEvidence {
  source: string;
  finding: string;
  confidence: number;
  impact: ImpactLevel;
}

export interface Explainability {
  summary: string;
  evidence: ExplainabilityEvidence[];
}

export interface OperationalImpact {
  fuel_increase_kg: number;
  co2e_reduction_kg: number;
  schedule_impact_min: number;
  passenger_impact: string;
  safety_assessment: string;
}

export interface AgentStatus {
  agent_name: string;
  status: AgentStatusEnum;
  started_at?: string;
  finished_at?: string;
  duration_ms?: number;
  confidence?: number;
  summary?: string;
}

export interface OrchestratorMetadata {
  workflow_version: string;
  execution_id: string;
  total_execution_time_ms: number;
  completed_at: string;
  state: string;
  mock_mode: boolean;
}

export interface AuditMetadata {
  mission_id: string;
  created_at: string;
  last_updated: string;
  decisions: Record<string, unknown>[];
}

// ---------------------------------------------------------------------------
// MissionState — The Locked Top-Level Contract
// ---------------------------------------------------------------------------

export interface MissionState {
  mission: MissionOverview;
  recommendation: AIRecommendation;
  tradeoff: TradeOffMetrics;
  impact: OperationalImpact;
  explainability: Explainability;
  agents: AgentStatus[];
  orchestrator: OrchestratorMetadata;
  audit: AuditMetadata;
  mock_mode: boolean;
}

// ---------------------------------------------------------------------------
// Decision Models
// ---------------------------------------------------------------------------

export interface DispatcherDecision {
  decision: DecisionEnum;
  notes: string;
  reviewer: string;
  timestamp: string;
  override_reason?: string;
}

export interface DecisionResponse {
  mission_id: string;
  decision: DecisionEnum;
  status: string;
  audit_id: string;
  timestamp: string;
  mock_mode: boolean;
}

// ---------------------------------------------------------------------------
// Module 04 — Scenario & Contrail Intelligence Types
// ---------------------------------------------------------------------------

export type ScenarioBadge = 'CURRENT' | 'RECOMMENDED' | 'ALTERNATIVE';

export interface RouteWaypoint {
  latitude: number;
  longitude: number;
  altitude_ft: number;
  timestamp_min: number; // Replay-ready: minutes from departure
}

export interface ISSRPolygon {
  coordinates: RouteWaypoint[];
  risk_level: RiskLevel;
  rhi_pct: number;
  probability_pct: number;
  forecast_duration_min: number;
  confidence: number;
  tooltip_title: string;
  tooltip_description: string;
}

export interface ScenarioMetrics {
  fuel_delta_pct: number;
  fuel_delta_kg: number;
  co2e_reduction_kg: number;
  contrail_reduction_pct: number;
  schedule_impact_min: number;
  climate_benefit_ratio: number;
  climate_benefit_score: number; // 0-100
  // Human factors
  dispatcher_impact: string;
  pilot_workload: string;
  operational_confidence: number;
}

export interface RecommendationSummary {
  headline: string;
  why: string;
  trade_offs: string;
  operational_notes: string;
}

export interface AltitudeProfilePoint {
  segment: string;
  altitude_ft: number;
  distance_nm: number;
}

export interface RouteScenario {
  id: string;
  label: string;
  badge: ScenarioBadge;
  action: string;
  waypoints: RouteWaypoint[];
  metrics: ScenarioMetrics;
  altitude_profile: AltitudeProfilePoint[];
  recommendation_summary: RecommendationSummary;
  is_recommended: boolean;
}

export interface ScenariosResponse {
  mission_id: string;
  scenarios: RouteScenario[];
  issr_polygon: ISSRPolygon;
  generated_by: string;
  workflow_version: string;
  generated_at: string;
  mock_mode: boolean;
}

// Zustand store shape (exported for reuse in Replay/Analytics)
export interface ScenarioStoreState {
  selectedScenarioId: string;
  comparisonScenarioId: string;
  mapViewport: {
    longitude: number;
    latitude: number;
    zoom: number;
  };
}
