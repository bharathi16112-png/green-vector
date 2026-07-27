import { KPIStrip } from "./components/KPIStrip";
import { MissionQueue } from "./components/MissionQueue";
import { OperationalSummary } from "./components/OperationalSummary";
import { AIActivityPanel } from "./components/AIActivityPanel";

export function OperationsWorkspace() {
  return (
    <div className="flex-1 overflow-y-auto p-6 min-h-0">
    <div className="space-y-6 max-w-[1600px] mx-auto">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Operations Center Workspace</h1>
        <p className="text-muted-foreground">Monitor and manage active missions and network status.</p>
      </header>

      {/* KPI Strip - Full Width */}
      <KPIStrip />

      {/* Main Grid Layout */}
      <div className="grid grid-cols-12 gap-6 flex-1 min-h-0 pb-8">
        
        {/* Focal Point: Mission Queue (occupies 8 columns) */}
        <div className="col-span-12 xl:col-span-8 flex flex-col h-full bg-card rounded-lg border border-border shadow-sm overflow-hidden">
          <div className="p-4 border-b border-border bg-card/80">
            <h2 className="text-lg font-semibold">Mission Queue</h2>
          </div>
          <div className="flex-1 overflow-hidden p-4">
            <MissionQueue />
          </div>
        </div>

        {/* Supporting Modules (occupies 4 columns) */}
        <div className="col-span-12 xl:col-span-4 flex flex-col gap-6">
          <OperationalSummary />
          <AIActivityPanel />
        </div>

      </div>
    </div>
    </div>
  );
}
