import type { MissionOverview, OperationalImpact } from '../../../../../../../packages/types';
import { Fuel, Leaf, Clock, Users, Shield, Plane, ArrowRight } from 'lucide-react';

function InfoRow({ label, value, mono = false }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="flex items-start justify-between py-2 border-b border-border/50 last:border-0">
      <span className="text-xs text-muted-foreground uppercase tracking-wider">{label}</span>
      <span className={`text-sm font-medium text-right ${mono ? 'font-mono' : ''}`}>{value}</span>
    </div>
  );
}

function ImpactCard({ icon: Icon, label, value, sub, color }: {
  icon: React.ElementType; label: string; value: string; sub?: string; color: string;
}) {
  return (
    <div className="bg-background border border-border rounded p-3">
      <div className="flex items-center gap-2 text-muted-foreground mb-2">
        <Icon className={`h-4 w-4 ${color}`} />
        <span className="text-xs uppercase tracking-wider">{label}</span>
      </div>
      <div className={`text-xl font-bold ${color}`}>{value}</div>
      {sub && <div className="text-xs text-muted-foreground mt-0.5">{sub}</div>}
    </div>
  );
}

function EventLog() {
  const events = [
    { label: 'Mission Created', time: '13:40 UTC', done: true },
    { label: 'Weather Intelligence', time: '13:41 UTC', done: true },
    { label: 'Contrail Intelligence', time: '13:41 UTC', done: true },
    { label: 'Fuel Analysis', time: '13:41 UTC', done: true },
    { label: 'Safety Validation', time: '13:42 UTC', done: true },
    { label: 'Dispatcher Reviewing', time: '13:42 UTC', done: false },
  ];

  return (
    <div className="bg-card border border-border rounded-lg p-4">
      <h3 className="text-sm font-semibold mb-3 text-muted-foreground uppercase tracking-wider">Event Log</h3>
      <div className="relative">
        <div className="absolute left-1.5 top-0 bottom-0 w-px bg-border" />
        <div className="space-y-3">
          {events.map((ev, i) => (
            <div key={i} className="flex items-center gap-3 pl-5 relative">
              <div className={`absolute left-0 h-3 w-3 rounded-full border-2 ${ev.done ? 'bg-primary border-primary' : 'bg-background border-muted-foreground'}`} />
              <span className="text-sm flex-1">{ev.label}</span>
              <span className="text-xs text-muted-foreground font-mono">{ev.time}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function OverviewTab({ mission, impact }: { mission: MissionOverview; impact: OperationalImpact }) {
  return (
    <div className="grid grid-cols-12 gap-6">
      {/* Mission Overview */}
      <div className="col-span-12 lg:col-span-5 bg-card border border-border rounded-lg p-5">
        <h3 className="text-sm font-semibold mb-4 text-muted-foreground uppercase tracking-wider">Mission Overview</h3>
        <InfoRow label="Mission ID" value={mission.mission_id} mono />
        <InfoRow label="Route" value={`${mission.origin} → ${mission.destination}`} />
        <InfoRow label="Aircraft" value={`${mission.aircraft_model} (${mission.tail_number})`} />
        <InfoRow label="Departure" value={`${new Date(mission.departure_time).toISOString().substring(11, 16)} UTC`} />
        <InfoRow label="Dispatcher" value={mission.assigned_dispatcher} />
        <InfoRow label="Priority" value={mission.priority} />
        <InfoRow label="Contrail Risk" value={mission.contrail_risk} />
        <InfoRow label="Status" value={mission.status.replace('_', ' ')} />
      </div>

      {/* Operational Impact */}
      <div className="col-span-12 lg:col-span-7 bg-card border border-border rounded-lg p-5">
        <h3 className="text-sm font-semibold mb-4 text-muted-foreground uppercase tracking-wider">Operational Impact</h3>
        <div className="grid grid-cols-2 gap-3 mb-4">
          <ImpactCard icon={Fuel} label="Fuel Increase" value={`+${impact.fuel_increase_kg.toLocaleString()} kg`} sub="+1.8%" color="text-warning" />
          <ImpactCard icon={Leaf} label="CO₂e Reduction" value={`${impact.co2e_reduction_kg.toLocaleString()} kg`} sub="Climate benefit 4.2×" color="text-primary" />
          <ImpactCard icon={Clock} label="Schedule Impact" value={`+${impact.schedule_impact_min} min`} sub="Within tolerance" color="text-muted-foreground" />
          <ImpactCard icon={Users} label="Passengers" value="No Impact" sub={impact.passenger_impact} color="text-muted-foreground" />
        </div>
        <div className="flex items-center gap-2 p-3 bg-primary/5 border border-primary/20 rounded text-sm">
          <Shield className="h-4 w-4 text-primary" />
          <span className="text-primary font-medium">{impact.safety_assessment}</span>
        </div>
      </div>

      {/* Event Log */}
      <div className="col-span-12">
        <EventLog />
      </div>
    </div>
  );
}
