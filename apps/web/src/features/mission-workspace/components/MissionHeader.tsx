import type { MissionOverview } from '../../../../../../../packages/types';
import { Plane, ArrowRight, AlertTriangle, Clock, Shield, User } from 'lucide-react';

const RISK_COLORS: Record<string, string> = {
  HIGH: 'text-destructive border-destructive/30 bg-destructive/10',
  MEDIUM: 'text-warning border-warning/30 bg-warning/10',
  LOW: 'text-primary border-primary/30 bg-primary/10',
  UNKNOWN: 'text-muted-foreground border-border bg-muted',
};

export function MissionHeader({ mission }: { mission: MissionOverview }) {
  return (
    <div className="border-b border-border bg-card px-6 py-4 flex items-center justify-between shrink-0">
      <div className="flex items-center gap-6">
        <div className="flex items-center gap-3">
          <div className="bg-background border border-border rounded px-3 py-1.5 font-bold text-base tracking-widest flex items-center gap-2">
            <Plane className="h-4 w-4 text-muted-foreground" />
            {mission.flight_number}
          </div>
          <div className="flex items-center gap-2 text-sm font-medium">
            <span>{mission.origin}</span>
            <ArrowRight className="h-4 w-4 text-muted-foreground" />
            <span>{mission.destination}</span>
          </div>
        </div>

        <div className="h-4 w-px bg-border" />

        <div className="text-sm text-muted-foreground flex items-center gap-1.5">
          <Shield className="h-4 w-4" />
          {mission.aircraft_model} · {mission.tail_number}
        </div>

        <div className="text-sm text-muted-foreground flex items-center gap-1.5">
          <Clock className="h-4 w-4" />
          {new Date(mission.departure_time).toISOString().substring(11, 16)} UTC
        </div>

        <div className="text-sm text-muted-foreground flex items-center gap-1.5">
          <User className="h-4 w-4" />
          {mission.assigned_dispatcher}
        </div>
      </div>

      <div className="flex items-center gap-3">
        <span className={`px-2.5 py-1 text-xs font-bold uppercase tracking-wider rounded border flex items-center gap-1.5 ${RISK_COLORS[mission.contrail_risk]}`}>
          <AlertTriangle className="h-3 w-3" />
          Contrail {mission.contrail_risk}
        </span>
        <span className="px-2.5 py-1 text-xs font-bold uppercase tracking-wider rounded border bg-primary/10 text-primary border-primary/30">
          {mission.status.replace('_', ' ')}
        </span>
        <span className="text-xs text-muted-foreground font-mono border border-border rounded px-2 py-1">
          {mission.mission_id}
        </span>
      </div>
    </div>
  );
}
