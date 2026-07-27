import { Activity, Bot, UserCheck, Flag, CheckCircle2 } from 'lucide-react';

export function TimelineLegend() {
  return (
    <div className="flex items-center gap-6 p-4 text-xs text-muted-foreground bg-card/30 border-t border-border">
      <span className="font-semibold uppercase tracking-wider">Legend</span>
      
      <div className="flex items-center gap-2">
        <Flag className="h-3.5 w-3.5 text-emerald-400" />
        <span>Mission Events</span>
      </div>
      
      <div className="flex items-center gap-2">
        <Activity className="h-3.5 w-3.5 text-blue-400" />
        <span>Deterministic Agents</span>
      </div>
      
      <div className="flex items-center gap-2">
        <Bot className="h-3.5 w-3.5 text-purple-400" />
        <span>LLM Synthesis</span>
      </div>
      
      <div className="flex items-center gap-2">
        <UserCheck className="h-3.5 w-3.5 text-orange-400" />
        <span>Dispatcher Action</span>
      </div>
    </div>
  );
}
