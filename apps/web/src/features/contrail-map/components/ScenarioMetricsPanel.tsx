import type { ScenarioMetrics } from '../../../../../../packages/types';
import { Fuel, Leaf, Clock, Users, TrendingDown } from 'lucide-react';
import { ClimateGauge } from './ClimateGauge';

function MetricBox({ label, value, sub, icon: Icon, colorClass = "text-foreground", highlight = false }: { label: string, value: string, sub?: string, icon: React.ElementType, colorClass?: string, highlight?: boolean }) {
    return (
        <div className={`p-3 rounded border ${highlight ? 'bg-primary/5 border-primary/30' : 'bg-background border-border'}`}>
            <div className="flex items-center gap-2 mb-1">
                <Icon className={`h-3.5 w-3.5 text-muted-foreground`} />
                <span className="text-[10px] uppercase tracking-wider text-muted-foreground">{label}</span>
            </div>
            <div className={`text-lg font-bold font-mono ${colorClass}`}>{value}</div>
            {sub && <div className="text-[10px] text-muted-foreground mt-0.5">{sub}</div>}
        </div>
    )
}

export function ScenarioMetricsPanel({ metrics }: { metrics: ScenarioMetrics }) {
  return (
    <div className="flex flex-col gap-4">
        {/* Core Metrics Grid */}
        <div className="grid grid-cols-2 gap-3">
            <MetricBox 
                icon={Fuel} 
                label="Fuel Impact" 
                value={`${metrics.fuel_delta_kg > 0 ? '+' : ''}${metrics.fuel_delta_kg.toLocaleString()} kg`}
                sub={`${metrics.fuel_delta_pct > 0 ? '+' : ''}${metrics.fuel_delta_pct}% trip fuel`}
                colorClass={metrics.fuel_delta_kg > 0 ? 'text-warning' : 'text-foreground'}
            />
             <MetricBox 
                icon={Leaf} 
                label="CO₂e Avoided" 
                value={`${metrics.co2e_reduction_kg.toLocaleString()} kg`}
                sub={`Benefit ratio: ${metrics.climate_benefit_ratio.toFixed(1)}x`}
                colorClass="text-primary"
                highlight={metrics.co2e_reduction_kg > 0}
            />
             <MetricBox 
                icon={TrendingDown} 
                label="Contrail Reduction" 
                value={`${metrics.contrail_reduction_pct}%`}
                sub="Risk mitigated"
                colorClass={metrics.contrail_reduction_pct > 50 ? 'text-primary' : 'text-foreground'}
            />
             <MetricBox 
                icon={Clock} 
                label="Schedule Impact" 
                value={`${metrics.schedule_impact_min > 0 ? '+' : ''}${metrics.schedule_impact_min} min`}
                sub="Within tolerance"
            />
        </div>

        {/* Human Factors / Operational Impact */}
        <div className="bg-card border border-border rounded-lg p-4">
            <h4 className="text-[10px] uppercase tracking-wider text-muted-foreground mb-3 flex items-center gap-2">
                <Users className="h-3.5 w-3.5" />
                Human Factors & Operations
            </h4>
            <div className="grid grid-cols-3 gap-2 text-xs">
                <div>
                    <div className="text-muted-foreground mb-1">Dispatcher Impact</div>
                    <div className="font-medium">{metrics.dispatcher_impact}</div>
                </div>
                 <div>
                    <div className="text-muted-foreground mb-1">Pilot Workload</div>
                    <div className={`font-medium ${metrics.pilot_workload === 'Standard' ? '' : 'text-warning'}`}>{metrics.pilot_workload}</div>
                </div>
                 <div>
                    <div className="text-muted-foreground mb-1">System Confidence</div>
                    <div className="font-mono text-primary font-medium">{Math.round(metrics.operational_confidence * 100)}%</div>
                </div>
            </div>
        </div>

        {/* Climate Gauge */}
        <div className="mt-2">
           <ClimateGauge score={metrics.climate_benefit_score} co2eAvoided={metrics.co2e_reduction_kg} />
        </div>
    </div>
  );
}
