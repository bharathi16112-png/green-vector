import { Clock, Box, PlayCircle, CheckCircle2, XCircle } from 'lucide-react';
import type { TimelineSummary } from '../services/timeline.service';

export function TimelineHeader({ summary, flightNumber }: { summary: TimelineSummary, flightNumber: string }) {
  return (
    <div className="flex items-center justify-between border-b border-border p-6 bg-card/30">
      <div>
        <h2 className="text-lg font-semibold text-foreground tracking-tight">Mission Timeline</h2>
        <p className="text-sm text-muted-foreground mt-1">
          Flight {flightNumber} — Execution history
        </p>
      </div>

      <div className="flex items-center gap-6">
        <div className="flex flex-col items-end">
          <span className="text-xs text-muted-foreground uppercase tracking-wider mb-1">Execution</span>
          <div className="flex items-center gap-1.5 text-foreground">
            <Clock className="h-4 w-4 text-primary" />
            <span className="font-mono text-sm">{(summary.execution_time_ms / 1000).toFixed(2)}s</span>
          </div>
        </div>

        <div className="w-px h-8 bg-border"></div>

        <div className="flex flex-col items-end">
          <span className="text-xs text-muted-foreground uppercase tracking-wider mb-1">Workflow</span>
          <div className="flex items-center gap-1.5 text-foreground">
            <Box className="h-4 w-4 text-blue-400" />
            <span className="text-sm font-medium">{summary.workflow_version}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
