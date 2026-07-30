import type { MissionState } from '../../../../../../packages/types';
import { useMissionStore } from '../store/mission.store';
import { OverviewTab } from './tabs/OverviewTab';
import { RecommendationTab } from './tabs/RecommendationTab';
import { ExecutionTab } from './tabs/ExecutionTab';
import { AuditTab } from './tabs/AuditTab';
import { ContrailIntelligencePanel } from '../../contrail-map/components/ContrailIntelligencePanel';
import { TimelinePanel } from '../../timeline/components/TimelinePanel';
import { ReplayPanel } from '../../replay/components/ReplayPanel';
import { DecisionCenter } from '../../decision-center/components/DecisionCenter';

const TABS = [
  { id: 'decision' as const, label: 'Decision Center' },
  { id: 'overview' as const, label: 'Overview' },
  { id: 'recommendation' as const, label: 'Old Recommendation' },
  { id: 'map' as const, label: 'Contrail Map' },
  { id: 'timeline' as const, label: 'Timeline' },
  { id: 'replay' as const, label: 'Replay' },
  { id: 'execution' as const, label: 'Execution' },
  { id: 'audit' as const, label: 'Audit' },
];

export function MissionBody({ state }: { state: MissionState }) {
  const { activeTab, setActiveTab } = useMissionStore();

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      {/* Tab Bar */}
      <div className="border-b border-border bg-card/50 px-6 flex gap-1 shrink-0">
        {TABS.map(tab => (
          <button
            key={tab.id}
            id={`tab-${tab.id}`}
            onClick={() => setActiveTab(tab.id)}
            className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors -mb-px ${
              activeTab === tab.id
                ? 'border-primary text-primary'
                : 'border-transparent text-muted-foreground hover:text-foreground'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      <div className="flex-1 overflow-y-auto p-6">
        {activeTab === 'decision' && (
          <DecisionCenter missionId={state.mission.mission_id} />
        )}
        {activeTab === 'overview' && (
          <OverviewTab mission={state.mission} impact={state.impact} />
        )}
        {activeTab === 'recommendation' && (
          <RecommendationTab
            recommendation={state.recommendation}
            tradeoff={state.tradeoff}
            explainability={state.explainability}
          />
        )}
        {activeTab === 'map' && (
          <ContrailIntelligencePanel
            missionId={state.mission.mission_id}
            flightNumber={state.mission.flight_number}
          />
        )}
        {activeTab === 'timeline' && (
          <TimelinePanel missionId={state.mission.mission_id} flightNumber={state.mission.flight_number} />
        )}
        {activeTab === 'replay' && (
          <ReplayPanel missionId={state.mission.mission_id} />
        )}
        {activeTab === 'execution' && (
          <ExecutionTab agents={state.agents} orchestrator={state.orchestrator} />
        )}
        {activeTab === 'audit' && (
          <AuditTab audit={state.audit} orchestrator={state.orchestrator} />
        )}
      </div>
    </div>
  );
}
