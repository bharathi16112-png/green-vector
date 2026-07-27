import type { TimelineEvent } from '../services/timeline.service';
import { TimelineEventType } from '../services/timeline.service';
import { TimelineStatusBadge } from './TimelineStatusBadge';
import { ChevronDown, ChevronRight, Activity, Bot, UserCheck, Flag, CheckCircle2 } from 'lucide-react';
import { useTimelineStore } from '../store/timeline.store';

export function TimelineEventCard({ event, isLast }: { event: TimelineEvent, isLast: boolean }) {
  const { expandedEventIds, toggleEventExpanded } = useTimelineStore();
  const isExpanded = expandedEventIds.has(event.id);

  const getIcon = () => {
    switch (event.event_type) {
      case TimelineEventType.MISSION_CREATED:
        return <Flag className="h-5 w-5 text-emerald-400" />;
      case TimelineEventType.AGENT_COMPLETED:
        return <Activity className="h-5 w-5 text-blue-400" />;
      case TimelineEventType.LLM_COMPLETED:
        return <Bot className="h-5 w-5 text-purple-400" />;
      case TimelineEventType.DISPATCHER_DECISION:
        return <UserCheck className="h-5 w-5 text-orange-400" />;
      case TimelineEventType.MISSION_COMPLETED:
        return <CheckCircle2 className="h-5 w-5 text-emerald-500" />;
      default:
        return <Activity className="h-5 w-5 text-slate-400" />;
    }
  };

  return (
    <div className="flex gap-4 relative">
      {/* Timeline track */}
      {!isLast && (
        <div className="absolute left-[19px] top-[32px] bottom-0 w-px bg-border -mb-6 z-0" />
      )}
      
      {/* Icon */}
      <div className="relative z-10 flex items-center justify-center h-10 w-10 rounded-full bg-card border border-border mt-1">
        {getIcon()}
      </div>

      {/* Content */}
      <div className="flex-1 bg-card/50 border border-border rounded-lg overflow-hidden mt-1 mb-6">
        <div 
          className="flex items-start justify-between p-4 cursor-pointer hover:bg-card transition-colors"
          onClick={() => toggleEventExpanded(event.id)}
        >
          <div className="flex flex-col gap-1">
            <div className="flex items-center gap-2">
              <h3 className="font-semibold text-foreground">{event.title}</h3>
              <TimelineStatusBadge status={event.status} />
            </div>
            <p className="text-sm text-muted-foreground">{event.summary}</p>
          </div>

          <div className="flex items-center gap-4 text-sm text-muted-foreground">
            {event.duration_ms !== undefined && (
              <span className="font-mono">{(event.duration_ms / 1000).toFixed(2)}s</span>
            )}
            <span>{new Date(event.timestamp).toLocaleTimeString()}</span>
            {isExpanded ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
          </div>
        </div>

        {isExpanded && (
          <div className="p-4 bg-background/50 border-t border-border">
            <h4 className="text-xs font-semibold text-muted-foreground uppercase mb-2">Metadata Details</h4>
            <div className="bg-card border border-border rounded-md p-3 text-xs font-mono overflow-x-auto whitespace-pre-wrap text-muted-foreground">
              {JSON.stringify(event.metadata, null, 2)}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
