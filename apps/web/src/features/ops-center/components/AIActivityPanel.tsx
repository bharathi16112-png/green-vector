import { Cloud, Droplets, Shield, Wind } from "lucide-react";

export function AIActivityPanel() {
  const agents = [
    { name: "Weather Agent", icon: Cloud, status: "active", latency: "42ms" },
    { name: "Contrail Agent", icon: Wind, status: "analyzing", latency: "1.2s" },
    { name: "Fuel Agent", icon: Droplets, status: "idle", latency: "-" },
    { name: "Safety Agent", icon: Shield, status: "active", latency: "8ms" },
  ];

  return (
    <div className="bg-card border border-border rounded-lg overflow-hidden flex flex-col flex-1">
      <div className="px-4 py-3 border-b border-border bg-card/80 flex items-center justify-between">
        <h3 className="font-semibold text-sm">AI Agent Activity</h3>
        <div className="flex items-center gap-2">
          <span className="relative flex h-2 w-2">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2 w-2 bg-primary"></span>
          </span>
          <span className="text-xs text-muted-foreground uppercase tracking-wider">System Live</span>
        </div>
      </div>
      <div className="p-2 flex-1 overflow-y-auto">
        <div className="space-y-1">
          {agents.map((agent) => {
            const Icon = agent.icon;
            return (
              <div key={agent.name} className="flex items-center justify-between p-2 hover:bg-background rounded transition-colors">
                <div className="flex items-center gap-3">
                  <div className={`p-1.5 rounded bg-background border border-border ${
                    agent.status === 'analyzing' ? 'text-warning' :
                    agent.status === 'active' ? 'text-primary' : 'text-muted-foreground'
                  }`}>
                    <Icon className="h-4 w-4" />
                  </div>
                  <div>
                    <div className="text-sm font-medium">{agent.name}</div>
                    <div className="text-xs text-muted-foreground capitalize flex items-center gap-1">
                      {agent.status === 'analyzing' && (
                        <span className="h-1.5 w-1.5 rounded-full bg-warning animate-pulse" />
                      )}
                      {agent.status}
                    </div>
                  </div>
                </div>
                <div className="text-xs text-muted-foreground font-mono">
                  {agent.latency}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
