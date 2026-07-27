import { Plane, CloudLightning, Clock, Info } from "lucide-react";

export function OperationalSummary() {
  const items = [
    { label: "Aircraft Ready", value: "118 / 125", status: "good", icon: Plane },
    { label: "Missions Today", value: "342", status: "neutral", icon: Info },
    { label: "Weather Alerts", value: "4 Active", status: "warning", icon: CloudLightning },
    { label: "Average Delay", value: "12 mins", status: "neutral", icon: Clock },
  ];

  return (
    <div className="bg-card border border-border rounded-lg overflow-hidden flex flex-col">
      <div className="px-4 py-3 border-b border-border bg-card/80 flex items-center justify-between">
        <h3 className="font-semibold text-sm">Operational Summary</h3>
      </div>
      <div className="p-4 grid grid-cols-2 gap-4">
        {items.map((item) => {
          const Icon = item.icon;
          return (
            <div key={item.label} className="bg-background rounded p-3 border border-border/50">
              <div className="flex items-center gap-2 text-muted-foreground mb-1">
                <Icon className="h-3 w-3" />
                <span className="text-xs font-medium uppercase tracking-wider">{item.label}</span>
              </div>
              <div className={`text-lg font-bold ${
                item.status === 'warning' ? 'text-warning' : 
                item.status === 'good' ? 'text-primary' : ''
              }`}>
                {item.value}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
