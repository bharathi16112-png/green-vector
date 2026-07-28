import type { ReplayFrame } from '../services/replay.service';
import { TimelineStatusBadge } from '../../timeline/components/TimelineStatusBadge';
import { TimelineEventType } from '../../timeline/services/timeline.service';
import type { AgentStatusEnum } from '../../../../../../packages/types';
import { Database, Zap } from 'lucide-react';

function getStatusBadge(eventType: string): AgentStatusEnum {
  if (eventType.includes('STARTED')) return 'RUNNING';
  if (eventType.includes('COMPLETED') || eventType === TimelineEventType.DISPATCHER_DECISION) return 'COMPLETED';
  return 'PENDING' as any;
}

export function ReplayViewport({ activeFrame }: { activeFrame: ReplayFrame }) {
  if (!activeFrame) return null;

  return (
    <div className="bg-card border border-border rounded-lg shadow-sm h-[600px] flex flex-col">
      <div className="p-6 border-b border-border bg-muted/20">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-2xl font-bold text-foreground">{activeFrame.title}</h2>
          <TimelineStatusBadge status={getStatusBadge(activeFrame.event_type)} />
        </div>
        <p className="text-muted-foreground">{activeFrame.summary}</p>
      </div>

      <div className="p-6 flex-1 overflow-y-auto grid grid-cols-2 gap-6">
        {/* Synthetic Mission State Snapshot */}
        <div className="space-y-4">
          <h3 className="text-lg font-semibold flex items-center gap-2">
            <Database className="w-5 h-5" /> Mission State
          </h3>
          <div className="bg-background rounded-lg border border-border p-4 space-y-3">
            {Object.entries(activeFrame.snapshot).map(([key, value]) => {
              if (value === undefined || value === null) return null;
              return (
                <div key={key} className="flex justify-between border-b border-border/50 pb-2 last:border-0 last:pb-0">
                  <span className="text-muted-foreground capitalize">{key.replace(/_/g, ' ')}</span>
                  <span className="font-medium">{String(value)}</span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Frame Details / Metadata */}
        <div className="space-y-4">
          <h3 className="text-lg font-semibold flex items-center gap-2">
            <Zap className="w-5 h-5" /> Execution Details
          </h3>
          <div className="bg-background rounded-lg border border-border p-4 space-y-3">
            {Object.entries(activeFrame.details).map(([key, value]) => {
              if (value === undefined || value === null) return null;
              return (
                <div key={key} className="space-y-1 border-b border-border/50 pb-2 last:border-0 last:pb-0">
                  <span className="text-muted-foreground capitalize text-sm block">{key.replace(/_/g, ' ')}</span>
                  <pre className="text-xs bg-muted/50 p-2 rounded overflow-auto max-h-32">
                    {typeof value === 'object' ? JSON.stringify(value, null, 2) : String(value)}
                  </pre>
                </div>
              );
            })}
          </div>
        </div>
      </div>
      
      <div className="p-4 border-t border-border bg-muted/10 flex justify-between text-sm text-muted-foreground">
        <span>Timestamp: {new Date(activeFrame.timestamp).toISOString()}</span>
        <span>Accumulated Execution: {(activeFrame.accumulated_duration_ms / 1000).toFixed(2)}s</span>
      </div>
    </div>
  );
}
