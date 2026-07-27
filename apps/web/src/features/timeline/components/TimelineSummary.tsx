import { CheckCircle2, XCircle, Bot, Activity } from 'lucide-react';
import type { TimelineSummary as SummaryType } from '../services/timeline.service';

export function TimelineSummary({ summary }: { summary: SummaryType }) {
  return (
    <div className="grid grid-cols-4 gap-4 p-6 bg-card border-b border-border">
      <div className="flex flex-col gap-1">
        <span className="text-xs font-medium text-muted-foreground uppercase tracking-wider">Agents Executed</span>
        <div className="flex items-center gap-2">
          <Activity className="h-5 w-5 text-blue-400" />
          <span className="text-xl font-semibold">{summary.total_agents}</span>
        </div>
      </div>
      
      <div className="flex flex-col gap-1">
        <span className="text-xs font-medium text-muted-foreground uppercase tracking-wider">Successful</span>
        <div className="flex items-center gap-2">
          <CheckCircle2 className="h-5 w-5 text-emerald-400" />
          <span className="text-xl font-semibold">{summary.successful_agents}</span>
        </div>
      </div>

      <div className="flex flex-col gap-1">
        <span className="text-xs font-medium text-muted-foreground uppercase tracking-wider">Failed</span>
        <div className="flex items-center gap-2">
          <XCircle className="h-5 w-5 text-red-400" />
          <span className="text-xl font-semibold">{summary.failed_agents}</span>
        </div>
      </div>

      <div className="flex flex-col gap-1">
        <span className="text-xs font-medium text-muted-foreground uppercase tracking-wider">LLM Calls</span>
        <div className="flex items-center gap-2">
          <Bot className="h-5 w-5 text-purple-400" />
          <span className="text-xl font-semibold">{summary.llm_calls}</span>
        </div>
      </div>
    </div>
  );
}
