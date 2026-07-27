import type { RouteScenario } from '../../../../../../packages/types';
import { useScenarioStore } from '../store/scenario.store';
import { CheckCircle, AlertTriangle, TrendingUp } from 'lucide-react';

export function ScenarioSelector({ scenarios }: { scenarios: RouteScenario[] }) {
  const { selectedScenarioId, setSelectedScenarioId } = useScenarioStore();

  return (
    <div className="flex flex-col gap-3">
      {scenarios.map((scenario) => {
        const isSelected = selectedScenarioId === scenario.id;

        return (
          <button
            key={scenario.id}
            onClick={() => setSelectedScenarioId(scenario.id)}
            className={`flex flex-col p-4 rounded-lg border transition-all text-left ${
              isSelected
                ? 'border-primary bg-primary/10 shadow-[0_0_15px_rgba(0,191,166,0.15)]'
                : 'border-border bg-card hover:border-primary/50'
            }`}
          >
            <div className="flex items-center justify-between mb-2">
              <span className={`font-semibold text-sm ${isSelected ? 'text-primary' : 'text-foreground'}`}>
                {scenario.label}
              </span>
              {scenario.badge === 'RECOMMENDED' && (
                <span className="flex items-center gap-1 text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded bg-primary text-primary-foreground">
                  <CheckCircle className="h-3 w-3" />
                  Recommended
                </span>
              )}
              {scenario.badge === 'CURRENT' && (
                <span className="flex items-center gap-1 text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded bg-muted-foreground/20 text-muted-foreground border border-border">
                  <AlertTriangle className="h-3 w-3" />
                  Current
                </span>
              )}
              {scenario.badge === 'ALTERNATIVE' && (
                <span className="flex items-center gap-1 text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded bg-warning/20 text-warning border border-warning/30">
                  <TrendingUp className="h-3 w-3" />
                  Alternative
                </span>
              )}
            </div>
            
            <p className="text-xs text-muted-foreground mb-3">{scenario.action}</p>

            {/* Quick Stats for the card */}
            <div className="grid grid-cols-2 gap-2 mt-auto pt-3 border-t border-border/50 text-xs">
               <div>
                  <span className="text-[10px] uppercase text-muted-foreground block mb-0.5">Fuel Δ</span>
                  <span className={`font-mono font-medium ${scenario.metrics.fuel_delta_kg > 0 ? 'text-warning' : ''}`}>
                    {scenario.metrics.fuel_delta_kg > 0 ? '+' : ''}{scenario.metrics.fuel_delta_kg.toLocaleString()} kg
                  </span>
               </div>
               <div>
                  <span className="text-[10px] uppercase text-muted-foreground block mb-0.5">CO₂e Saved</span>
                  <span className="font-mono font-medium text-primary">
                    {scenario.metrics.co2e_reduction_kg > 0 ? `${scenario.metrics.co2e_reduction_kg.toLocaleString()} kg` : '—'}
                  </span>
               </div>
            </div>
          </button>
        );
      })}
    </div>
  );
}
