import { Box, Clock, Activity, Flag } from 'lucide-react';
import type { ReplayMissionResponse } from '../services/replay.service';

function formatDuration(ms: number) {
  return `${(ms / 1000).toFixed(2)}s`;
}

export function ReplaySummary({ replay }: { replay: ReplayMissionResponse }) {
  return (
    <div className="grid grid-cols-4 gap-4 mb-6">
      <div className="bg-card border border-border p-4 rounded-lg shadow-sm">
        <div className="flex items-center gap-2 text-muted-foreground mb-2">
          <Box className="w-4 h-4" />
          <span className="text-sm font-medium">Workflow Version</span>
        </div>
        <p className="text-xl font-semibold text-foreground">{replay.workflow_version}</p>
      </div>

      <div className="bg-card border border-border p-4 rounded-lg shadow-sm">
        <div className="flex items-center gap-2 text-muted-foreground mb-2">
          <Clock className="w-4 h-4" />
          <span className="text-sm font-medium">Execution Time</span>
        </div>
        <p className="text-xl font-semibold text-foreground">{formatDuration(replay.total_execution_time_ms)}</p>
      </div>

      <div className="bg-card border border-border p-4 rounded-lg shadow-sm">
        <div className="flex items-center gap-2 text-muted-foreground mb-2">
          <Activity className="w-4 h-4" />
          <span className="text-sm font-medium">Total Frames</span>
        </div>
        <p className="text-xl font-semibold text-foreground">{replay.total_frames}</p>
      </div>
      
      <div className="bg-card border border-border p-4 rounded-lg shadow-sm">
        <div className="flex items-center gap-2 text-muted-foreground mb-2">
          <Flag className="w-4 h-4" />
          <span className="text-sm font-medium">Status</span>
        </div>
        <p className="text-xl font-semibold text-foreground">Completed</p>
      </div>
    </div>
  );
}
