import type { OperationalImpactDTO } from '../services/decision.service';

export function OperationalImpactPanel({ impact }: { impact: OperationalImpactDTO }) {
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
