import os

components_dir = r"c:\Users\Bharathi\.gemini\antigravity\scratch\GREEN-VECTOR\green-vector\apps\web\src\features\decision-center\components"
os.makedirs(components_dir, exist_ok=True)

files = {
    "MissionContextCard.tsx": """import { Plane } from "lucide-react";

export function MissionContextCard({ mission }: { mission: any }) {
  if (!mission) return null;
  return (
    <div className="bg-card border border-border p-4 rounded text-card-foreground">
      <div className="flex items-center gap-2 mb-2">
        <Plane className="h-5 w-5 text-primary" />
        <h3 className="font-semibold text-lg">{mission.flight_number}</h3>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
        <div>
          <div className="text-muted-foreground text-xs uppercase">Route</div>
          <div>{mission.origin} &rarr; {mission.destination}</div>
        </div>
        <div>
          <div className="text-muted-foreground text-xs uppercase">Aircraft</div>
          <div>{mission.aircraft_model}</div>
        </div>
        <div>
          <div className="text-muted-foreground text-xs uppercase">Status</div>
          <div>{mission.status}</div>
        </div>
      </div>
    </div>
  );
}
""",
    "RecommendationSnapshot.tsx": """export function RecommendationSnapshot({ recommendation }: { recommendation: any }) {
  if (!recommendation) return null;
  return (
    <div className="bg-card border border-border p-4 rounded text-card-foreground">
      <div className="flex justify-between items-center mb-4 border-b border-border pb-2">
        <h3 className="font-semibold text-lg text-primary">AI Recommendation: {recommendation.recommended_action}</h3>
        <div className="text-xs text-muted-foreground">Version: {recommendation.version}</div>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
        <div>
          <div className="text-muted-foreground text-xs uppercase">Confidence</div>
          <div className="font-medium text-green-500">{(recommendation.confidence * 100).toFixed(0)}%</div>
        </div>
        <div>
          <div className="text-muted-foreground text-xs uppercase">Generated</div>
          <div>{new Date(recommendation.generated_at).toLocaleTimeString()}</div>
        </div>
        <div className="col-span-2">
          <div className="text-muted-foreground text-xs uppercase">Reasoning</div>
          <div className="italic text-muted-foreground">{recommendation.reasoning_summary}</div>
        </div>
      </div>
    </div>
  );
}
""",
    "DecisionReadinessBadge.tsx": """export function DecisionReadinessBadge({ readiness }: { readiness: any }) {
  if (!readiness) return null;
  
  let colorClass = "bg-green-500/10 text-green-500 border-green-500/20";
  if (readiness.status === "REVIEW_REQUIRED") colorClass = "bg-yellow-500/10 text-yellow-500 border-yellow-500/20";
  if (readiness.status === "BLOCKED") colorClass = "bg-red-500/10 text-red-500 border-red-500/20";

  return (
    <div className={`p-3 rounded border flex items-start gap-3 ${colorClass} mb-4`}>
      <div className="flex-1">
        <div className="font-bold text-sm mb-1">{readiness.status}</div>
        <div className="text-xs opacity-90">{readiness.summary}</div>
        {readiness.blocking_reasons?.length > 0 && (
          <ul className="list-disc pl-4 mt-2 text-xs">
            {readiness.blocking_reasons.map((reason: string, i: number) => (
              <li key={i}>{reason}</li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
""",
    "TradeoffComparison.tsx": """export function TradeoffComparison({ tradeoffs }: { tradeoffs: any }) {
  if (!tradeoffs) return null;
  
  return (
    <div className="bg-card border border-border rounded text-card-foreground p-4">
      <h3 className="font-semibold text-md mb-3 text-primary">Trade-off Comparison</h3>
      <table className="w-full text-sm text-left">
        <thead className="text-xs uppercase text-muted-foreground border-b border-border">
          <tr>
            <th className="py-2">Metric</th>
            <th className="py-2">Current</th>
            <th className="py-2">Recommended</th>
            <th className="py-2 text-right">Delta</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          <tr>
            <td className="py-2 font-medium">Altitude (FL)</td>
            <td className="py-2">{tradeoffs.current_altitude_ft / 100}</td>
            <td className="py-2">{tradeoffs.recommended_altitude_ft / 100}</td>
            <td className="py-2 text-right">{(tradeoffs.altitude_change_ft / 100) > 0 ? '+' : ''}{tradeoffs.altitude_change_ft / 100}</td>
          </tr>
          <tr>
            <td className="py-2 font-medium">Fuel</td>
            <td className="py-2">Baseline</td>
            <td className="py-2">Modified</td>
            <td className={`py-2 text-right ${tradeoffs.fuel_delta_pct > 0 ? 'text-yellow-500' : 'text-green-500'}`}>
              {tradeoffs.fuel_delta_pct > 0 ? '+' : ''}{tradeoffs.fuel_delta_pct}%
            </td>
          </tr>
          <tr>
            <td className="py-2 font-medium">Contrail Risk</td>
            <td className="py-2">{tradeoffs.current_contrail_risk}</td>
            <td className="py-2 text-green-500">{tradeoffs.recommended_contrail_risk}</td>
            <td className="py-2 text-right text-green-500">{tradeoffs.contrail_reduction_pct > 0 ? '-' : ''}{tradeoffs.contrail_reduction_pct}%</td>
          </tr>
          <tr>
            <td className="py-2 font-medium">Schedule Delay</td>
            <td className="py-2">0 min</td>
            <td className="py-2">{tradeoffs.schedule_impact_minutes} min</td>
            <td className="py-2 text-right">{tradeoffs.schedule_impact_minutes > 0 ? '+' : ''}{tradeoffs.schedule_impact_minutes} min</td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}
""",
    "EvidencePanel.tsx": """import { useState } from 'react';
import { ChevronDown, ChevronRight, CheckCircle2, AlertTriangle } from 'lucide-react';

export function EvidencePanel({ evidence }: { evidence: any[] }) {
  if (!evidence || evidence.length === 0) return null;
  
  return (
    <div className="bg-card border border-border rounded text-card-foreground p-4">
      <h3 className="font-semibold text-md mb-3 text-primary">Evidence & Validation</h3>
      <div className="flex flex-col gap-2">
        {evidence.map((ev, i) => (
          <EvidenceItem key={i} ev={ev} />
        ))}
      </div>
    </div>
  );
}

function EvidenceItem({ ev }: { ev: any }) {
  const [expanded, setExpanded] = useState(false);
  const isVerified = ev.status === 'Verified';
  
  return (
    <div className="border border-border rounded text-sm overflow-hidden bg-background">
      <div 
        className="flex items-center justify-between p-3 cursor-pointer hover:bg-accent/50"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center gap-2">
          {isVerified ? (
            <CheckCircle2 className="h-4 w-4 text-green-500" />
          ) : (
            <AlertTriangle className="h-4 w-4 text-yellow-500" />
          )}
          <span className="font-medium">{ev.source}</span>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs text-muted-foreground">{new Date(ev.last_updated).toLocaleTimeString()}</span>
          <span className="text-xs font-semibold px-2 py-1 rounded bg-secondary">{(ev.confidence * 100).toFixed(0)}%</span>
          {expanded ? <ChevronDown className="h-4 w-4 text-muted-foreground" /> : <ChevronRight className="h-4 w-4 text-muted-foreground" />}
        </div>
      </div>
      {expanded && (
        <div className="p-3 pt-0 text-muted-foreground border-t border-border bg-accent/20">
          <p className="mt-2 text-sm">{ev.summary}</p>
        </div>
      )}
    </div>
  );
}
""",
    "OperationalImpactPanel.tsx": """export function OperationalImpactPanel({ impact }: { impact: any }) {
  if (!impact) return null;
  return (
    <div className="bg-card border border-border rounded text-card-foreground p-4">
      <h3 className="font-semibold text-md mb-3 text-primary">Operational Impact</h3>
      <div className="grid grid-cols-2 gap-4 text-sm">
        <div className="border border-border p-3 rounded">
          <div className="text-muted-foreground text-xs uppercase mb-1">Passengers</div>
          <div className="font-medium">{impact.passengers}</div>
        </div>
        <div className="border border-border p-3 rounded">
          <div className="text-muted-foreground text-xs uppercase mb-1">Schedule</div>
          <div className="font-medium">{impact.schedule}</div>
        </div>
        <div className="border border-border p-3 rounded">
          <div className="text-muted-foreground text-xs uppercase mb-1">Fuel</div>
          <div className="font-medium">{impact.fuel}</div>
        </div>
        <div className="border border-border p-3 rounded">
          <div className="text-muted-foreground text-xs uppercase mb-1">Crew</div>
          <div className="font-medium">{impact.crew}</div>
        </div>
      </div>
    </div>
  );
}
""",
    "DecisionConsole.tsx": """import { useDecisionStore } from '../store/decision.store';

export function DecisionConsole({ actions }: { actions: any[] }) {
  const { notes, setNotes, selectedAction, setSelectedAction, submitDecision, isSubmitting, confirmationVisible } = useDecisionStore();

  return (
    <div className="bg-card border border-border rounded text-card-foreground p-4 mt-6 border-l-4 border-l-primary">
      <h3 className="font-semibold text-lg mb-4 text-primary">Decision Console</h3>
      
      {confirmationVisible && (
        <div className="mb-4 p-3 bg-green-500/10 border border-green-500/20 text-green-500 rounded text-sm font-medium">
          Decision successfully recorded. (Simulation for Module 05)
        </div>
      )}

      <div className="mb-4">
        <label className="block text-xs uppercase text-muted-foreground mb-2">Decision Notes</label>
        <textarea 
          className="w-full bg-background border border-border rounded p-3 text-sm focus:outline-none focus:ring-1 focus:ring-primary min-h-[100px]"
          placeholder="Enter operational rationale..."
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
        />
      </div>

      <div className="flex gap-3">
        {actions.map((act) => (
          <button
            key={act.action}
            disabled={isSubmitting}
            onClick={() => {
              setSelectedAction(act.action);
              submitDecision();
            }}
            className={`flex-1 py-2 px-4 rounded font-medium text-sm transition-colors
              ${act.action === 'APPROVE' ? 'bg-primary text-primary-foreground hover:bg-primary/90' : 
                act.action === 'REJECT' ? 'bg-destructive text-destructive-foreground hover:bg-destructive/90' : 
                'bg-secondary text-secondary-foreground hover:bg-secondary/80'}
              ${isSubmitting ? 'opacity-50 cursor-not-allowed' : ''}
            `}
          >
            {isSubmitting && selectedAction === act.action ? 'Processing...' : act.label}
          </button>
        ))}
      </div>
    </div>
  );
}
""",
    "DecisionCenter.tsx": """import { useDecisionSummary } from '../services/decision.service';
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
          <DecisionConsole actions={summary.dispatcher_actions} />
        </div>
        <div className="space-y-6">
          <EvidencePanel evidence={summary.evidence} />
          <OperationalImpactPanel impact={summary.operational_impact} />
        </div>
      </div>
    </div>
  );
}
"""
}

for name, content in files.items():
    with open(os.path.join(components_dir, name), "w", encoding="utf-8") as f:
        f.write(content)

print("Created 8 components.")
