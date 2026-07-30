import { useDecisionSummary } from '../services/decision.service';
import { MissionContextCard } from './MissionContextCard';
import { RecommendationSnapshot } from './RecommendationSnapshot';
import { DecisionReadinessBadge } from './DecisionReadinessBadge';
import { TradeoffComparison } from './TradeoffComparison';
import { EvidencePanel } from './EvidencePanel';
import { OperationalImpactPanel } from './OperationalImpactPanel';
import { DecisionConsole } from './DecisionConsole';

export function DecisionCenter({ missionId }: { missionId: string }) {
  const { data: summary, isLoading, error } = useDecisionSummary(missionId);

  if (isLoading) return <div className="p-8 text-center text-muted-foreground">Loading Decision Center...</div>;
  if (error || !summary) return <div className="p-8 text-center text-destructive">Failed to load Decision Center.</div>;

  return (
    <div className="max-w-5xl mx-auto space-y-6 animate-in fade-in duration-500">
      <DecisionReadinessBadge readiness={summary.readiness} />
      
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <MissionContextCard mission={summary} />
          <RecommendationSnapshot recommendation={summary.recommendation} />
          <TradeoffComparison tradeoffs={summary.tradeoffs} />
          <DecisionConsole actions={summary.dispatcher_actions} missionId={missionId} />
        </div>
        <div className="space-y-6">
          <EvidencePanel evidence={summary.evidence} />
          <OperationalImpactPanel impact={summary.operational_impact} />
        </div>
      </div>
    </div>
  );
}
