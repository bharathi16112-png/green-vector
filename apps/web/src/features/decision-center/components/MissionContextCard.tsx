import { Plane } from "lucide-react";
import type { DecisionSummaryResponse } from '../services/decision.service';

type MissionContextProps = Pick<DecisionSummaryResponse, 'flight_number' | 'origin' | 'destination' | 'aircraft_model' | 'status'>;

export function MissionContextCard({ mission }: { mission: MissionContextProps }) {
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
