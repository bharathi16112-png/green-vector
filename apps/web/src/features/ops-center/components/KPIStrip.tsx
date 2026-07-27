import { Activity, AlertTriangle, CheckCircle, Droplets, Leaf } from "lucide-react";

export function KPIStrip() {
  const kpis = [
    { title: "Active Missions", value: "24", icon: Activity, color: "text-blue-400" },
    { title: "High Contrail Risk", value: "3", icon: AlertTriangle, color: "text-destructive" },
    { title: "Recommendations Pending", value: "5", icon: CheckCircle, color: "text-warning" },
    { title: "Avg Fuel Delta", value: "+1.2%", icon: Droplets, color: "text-primary" },
    { title: "Est. CO₂e Reduction", value: "42t", icon: Leaf, color: "text-primary" },
  ];

  return (
    <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
      {kpis.map((kpi) => {
        const Icon = kpi.icon;
        return (
          <div key={kpi.title} className="bg-card border border-border rounded-lg p-4 flex flex-col justify-between">
            <div className="flex items-center justify-between text-muted-foreground mb-2">
              <span className="text-sm font-medium">{kpi.title}</span>
              <Icon className={`h-4 w-4 ${kpi.color}`} />
            </div>
            <div className="text-2xl font-bold">{kpi.value}</div>
          </div>
        );
      })}
    </div>
  );
}
