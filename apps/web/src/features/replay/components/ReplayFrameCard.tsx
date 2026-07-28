import type { ReplayFrame } from '../services/replay.service';
import { TimelineStatusBadge } from '../../timeline/components/TimelineStatusBadge';
import { TimelineEventType } from '../../timeline/services/timeline.service';
import type { AgentStatusEnum } from '../../../../../../packages/types';
import { Activity, UserCheck, Flag, CheckCircle2, Bot } from 'lucide-react';
import { useState } from 'react';

function getIconForEventType(eventType: string) {
  switch (eventType) {
    case TimelineEventType.MISSION_CREATED: return <Activity className="w-5 h-5 text-blue-500" />;
    case TimelineEventType.AGENT_STARTED:
    case TimelineEventType.AGENT_COMPLETED: return <Bot className="w-5 h-5 text-purple-500" />;
    case TimelineEventType.LLM_STARTED:
    case TimelineEventType.LLM_COMPLETED: return <Activity className="w-5 h-5 text-orange-500" />;
    case TimelineEventType.DISPATCHER_DECISION: return <UserCheck className="w-5 h-5 text-green-500" />;
    case TimelineEventType.MISSION_COMPLETED: return <Flag className="w-5 h-5 text-green-500" />;
    default: return <CheckCircle2 className="w-5 h-5 text-muted-foreground" />;
  }
}

function getStatusBadge(eventType: string): AgentStatusEnum {
  if (eventType.includes('STARTED')) return 'RUNNING';
  if (eventType.includes('COMPLETED') || eventType === TimelineEventType.DISPATCHER_DECISION) return 'COMPLETED';
  return 'PENDING' as any;
}

export function ReplayFrameCard({ frame, isActive }: { frame: ReplayFrame, isActive: boolean }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className={`p-4 border rounded-lg transition-all duration-300 ${
      isActive ? 'border-primary bg-primary/5 shadow-md scale-[1.02]' : 'border-border bg-card hover:border-muted-foreground/30'
    }`}>
      <div className="flex items-start justify-between cursor-pointer" onClick={() => setExpanded(!expanded)}>
        <div className="flex items-start gap-4">
          <div className="mt-1 p-2 bg-background rounded-full border border-border">
            {getIconForEventType(frame.event_type)}
          </div>
          <div>
            <div className="flex items-center gap-2 mb-1">
              <h4 className="font-semibold text-foreground">{frame.title}</h4>
              <TimelineStatusBadge status={getStatusBadge(frame.event_type)} />
            </div>
            <p className="text-sm text-muted-foreground">{frame.summary}</p>
          </div>
        </div>
        <div className="text-right">
          <div className="text-sm font-medium text-foreground">
            +{frame.duration_ms ? (frame.duration_ms / 1000).toFixed(2) : '0.00'}s
          </div>
          <div className="text-xs text-muted-foreground">
            {new Date(frame.timestamp).toLocaleTimeString()}
          </div>
        </div>
      </div>

      {expanded && (
        <div className="mt-4 pt-4 border-t border-border grid grid-cols-2 gap-4 text-sm animate-in fade-in slide-in-from-top-2">
          <div className="bg-background p-3 rounded border border-border">
            <h5 className="font-medium mb-2 text-foreground">Snapshot State</h5>
            <pre className="text-xs text-muted-foreground overflow-auto">
              {JSON.stringify(frame.snapshot, null, 2)}
            </pre>
          </div>
          <div className="bg-background p-3 rounded border border-border">
            <h5 className="font-medium mb-2 text-foreground">Frame Details</h5>
            <pre className="text-xs text-muted-foreground overflow-auto">
              {JSON.stringify(frame.details, null, 2)}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}
