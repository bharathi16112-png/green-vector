export function MapLegend() {
  return (
    <div className="absolute bottom-4 left-4 bg-card/90 backdrop-blur border border-border rounded p-3 text-[10px] uppercase tracking-wider text-muted-foreground shadow-lg z-10">
      <div className="font-semibold mb-2 text-foreground">Map Legend</div>
      <div className="flex flex-col gap-2">
        <div className="flex items-center gap-2">
          <div className="w-4 h-1.5 bg-blue-500 rounded-sm" />
          <span>Current Route</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-4 h-1.5 bg-primary rounded-sm" />
          <span>Selected Scenario</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-4 h-3 bg-destructive/30 border border-destructive border-dashed rounded-sm" />
          <span>ISSR Zone (Contrail Risk)</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full border border-primary bg-white" />
          <span>Waypoints</span>
        </div>
      </div>
    </div>
  );
}
