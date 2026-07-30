import { useScenarios } from '../services/scenario.service';
import { useScenarioStore } from '../store/scenario.store';
import { ContrailMap } from './ContrailMap';
import { ScenarioSelector } from './ScenarioSelector';
import { ScenarioMetricsPanel } from './ScenarioMetricsPanel';
import { AltitudeProfile } from './AltitudeProfile';
import { MapLegend } from './MapLegend';
import { Loader2, AlertCircle } from 'lucide-react';
import type { RouteScenario } from '../../../../../../packages/types';

export function ContrailIntelligencePanel({ missionId, flightNumber }: { missionId: string; flightNumber?: string }) {
  const { data, isLoading, error } = useScenarios(missionId);
  const { selectedScenarioId } = useScenarioStore();

  if (isLoading) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center gap-3 text-muted-foreground min-h-[400px]">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
        <p className="text-sm">Loading contrail intelligence & scenarios...</p>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center gap-3 text-muted-foreground min-h-[400px]">
        <AlertCircle className="h-8 w-8 text-destructive" />
        <p className="text-sm text-destructive">Failed to load scenario data.</p>
      </div>
    );
  }

  // Find the selected scenario (default to the first one if not found)
  const currentScenario = data.scenarios.find((s: RouteScenario) => s.id === 'current') || data.scenarios[0];
  const selectedScenario = data.scenarios.find((s: RouteScenario) => s.id === selectedScenarioId) || currentScenario;

  return (
    <div className="flex flex-col h-full gap-4">
      {/* Top Split: Map & Scenario Selector */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 h-[55vh] min-h-[400px]">
        
        {/* Main Map Area (2/3 width) */}
        <div className="lg:col-span-2 relative rounded-lg border border-border overflow-hidden bg-background" style={{ minHeight: '400px' }}>
          {/*
            key forces a full remount whenever the mission changes so the map
            is never stale between mission navigations.
          */}
          <ContrailMap
            key={`${missionId}-${data.issr_polygon.risk_level}`}
            currentRoute={currentScenario.waypoints}
            recommendedRoute={selectedScenario.waypoints}
            issrPolygon={data.issr_polygon}
            selectedScenario={selectedScenario}
            showWeather={true}
            showWaypoints={true}
            showAircraftMarker={true}
            flightNumber={flightNumber}
          />
          <MapLegend />
        </div>

        {/* Scenario Cards (1/3 width, scrollable) */}
        <div className="lg:col-span-1 flex flex-col overflow-y-auto pr-1">
          <h3 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground mb-3 sticky top-0 bg-background/90 backdrop-blur py-2 z-10">Route Scenarios</h3>
          <ScenarioSelector scenarios={data.scenarios} />
        </div>
      </div>

      {/* Bottom Split: Metrics & Details */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 flex-1">
         {/* Metrics & Human Factors (1/3 width) */}
         <div className="lg:col-span-1">
            <ScenarioMetricsPanel metrics={selectedScenario.metrics} />
         </div>

         {/* Recommendation Summary & Profile (2/3 width) */}
         <div className="lg:col-span-2 flex flex-col gap-4">
             {/* Structured Recommendation */}
             <div className="bg-card border border-border rounded-lg p-5">
                 <h4 className="text-sm font-semibold mb-3">{selectedScenario.recommendation_summary.headline}</h4>
                 
                 <div className="grid grid-cols-2 gap-4 text-sm">
                     <div>
                         <span className="text-[10px] uppercase text-muted-foreground block mb-1">Why</span>
                         <p className="text-muted-foreground">{selectedScenario.recommendation_summary.why}</p>
                     </div>
                     <div>
                         <span className="text-[10px] uppercase text-muted-foreground block mb-1">Trade-Offs</span>
                         <p className="text-muted-foreground">{selectedScenario.recommendation_summary.trade_offs}</p>
                     </div>
                 </div>
                 
                 <div className="mt-4 pt-3 border-t border-border/50 text-xs">
                     <span className="text-[10px] uppercase text-muted-foreground block mb-1">Operational Notes</span>
                     <p className="text-muted-foreground">{selectedScenario.recommendation_summary.operational_notes}</p>
                 </div>
             </div>

             {/* Altitude Profile */}
             <AltitudeProfile 
                profile={selectedScenario.altitude_profile} 
                baseProfile={currentScenario.altitude_profile}
             />
         </div>
      </div>
    </div>
  );
}
