import type { AIRecommendation, TradeOffMetrics, Explainability, RecommendationOption, RiskLevel } from '../../../../../../../packages/types';
import { TrendingUp, Leaf, Gauge, AlertTriangle, CheckCircle, Wind } from 'lucide-react';

const RISK_BADGE: Record<RiskLevel, string> = {
  HIGH: 'bg-destructive/10 text-destructive border-destructive/30',
  MEDIUM: 'bg-warning/10 text-warning border-warning/30',
  LOW: 'bg-primary/10 text-primary border-primary/30',
  UNKNOWN: 'bg-muted text-muted-foreground border-border',
};

const IMPACT_COLORS: Record<string, string> = {
  HIGH: 'bg-destructive/10 text-destructive border-destructive/30',
  MEDIUM: 'bg-warning/10 text-warning border-warning/30',
  LOW: 'bg-primary/10 text-primary border-primary/30',
};

function OptionCard({ option, isRecommended }: { option: RecommendationOption; isRecommended: boolean }) {
  return (
    <div className={`rounded-lg border p-4 transition-colors ${isRecommended ? 'border-primary/50 bg-primary/5' : 'border-border bg-background'}`}>
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm font-semibold">{option.label}</span>
        {isRecommended && (
          <span className="px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider bg-primary/20 text-primary border border-primary/30 rounded">
            Recommended
          </span>
        )}
      </div>
      <p className="text-xs text-muted-foreground mb-3">{option.action}</p>
      <div className="grid grid-cols-2 gap-2 text-xs">
        <div>
          <span className="text-muted-foreground">Altitude</span>
          <div className="font-mono font-medium mt-0.5">FL{Math.round(option.altitude_ft / 100)}</div>
        </div>
        <div>
          <span className="text-muted-foreground">Fuel Δ</span>
          <div className={`font-mono font-medium mt-0.5 ${option.fuel_delta_pct > 0 ? 'text-warning' : 'text-muted-foreground'}`}>
            {option.fuel_delta_pct > 0 ? '+' : ''}{option.fuel_delta_pct}%
          </div>
        </div>
        <div>
          <span className="text-muted-foreground">CO₂e Saved</span>
          <div className="font-mono font-medium mt-0.5 text-primary">
            {option.co2e_reduction_kg > 0 ? `${option.co2e_reduction_kg.toLocaleString()} kg` : '—'}
          </div>
        </div>
        <div>
          <span className="text-muted-foreground">Contrail Risk</span>
          <div className="mt-0.5">
            <span className={`px-1.5 py-0.5 text-[10px] font-bold rounded border ${RISK_BADGE[option.contrail_risk]}`}>
              {option.contrail_risk}
            </span>
          </div>
        </div>
      </div>
      {option.confidence > 0 && (
        <div className="mt-3 pt-3 border-t border-border/50">
          <div className="flex items-center justify-between text-xs mb-1">
            <span className="text-muted-foreground">Confidence</span>
            <span className="font-medium">{Math.round(option.confidence * 100)}%</span>
          </div>
          <div className="h-1.5 bg-background rounded-full overflow-hidden">
            <div className="h-full bg-primary rounded-full" style={{ width: `${option.confidence * 100}%` }} />
          </div>
        </div>
      )}
      <p className="text-[10px] text-muted-foreground mt-2">{option.notes}</p>
    </div>
  );
}

function TradeOffRow({ label, current, recommended, icon: Icon }: {
  label: string; current: string; recommended: string; icon: React.ElementType;
}) {
  return (
    <div className="grid grid-cols-5 gap-3 py-2 border-b border-border/50 last:border-0 items-center text-sm">
      <div className="col-span-1 flex items-center gap-2 text-muted-foreground text-xs">
        <Icon className="h-3.5 w-3.5" />
        {label}
      </div>
      <div className="col-span-2 font-mono bg-destructive/5 border border-destructive/10 rounded px-2 py-1 text-center text-xs">{current}</div>
      <div className="col-span-2 font-mono bg-primary/5 border border-primary/20 rounded px-2 py-1 text-center text-xs text-primary font-medium">{recommended}</div>
    </div>
  );
}

export function RecommendationTab({
  recommendation, tradeoff, explainability
}: {
  recommendation: AIRecommendation;
  tradeoff: TradeOffMetrics;
  explainability: Explainability;
}) {
  return (
    <div className="space-y-6">
      {/* Recommendation Confidence */}
      <div className="bg-card border border-border rounded-lg p-5">
        <div className="flex items-start justify-between mb-4">
          <div>
            <h3 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground mb-1">AI Recommendation</h3>
            <p className="text-base font-medium max-w-2xl">{recommendation.reasoning_summary}</p>
          </div>
          <div className="text-right shrink-0 ml-6">
            <div className="text-3xl font-bold text-primary">{Math.round(recommendation.confidence * 100)}%</div>
            <div className="text-xs text-muted-foreground">Confidence</div>
          </div>
        </div>
        <p className="text-xs text-muted-foreground border-t border-border/50 pt-3">{recommendation.uncertainty}</p>
      </div>

      {/* Recommendation Options */}
      <div>
        <h3 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground mb-3">Plan Options</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {recommendation.options.map((option: any) => (
            <OptionCard
              key={option.label}
              option={option}
              isRecommended={option.label === recommendation.recommended_option}
            />
          ))}
        </div>
      </div>

      {/* Trade-off Analysis */}
      <div className="bg-card border border-border rounded-lg p-5">
        <h3 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground mb-4">Trade-off Analysis</h3>
        <div className="grid grid-cols-5 gap-3 mb-2">
          <div className="col-span-1" />
          <div className="col-span-2 text-center text-xs font-bold text-muted-foreground uppercase tracking-wider py-1 bg-destructive/5 rounded border border-destructive/10">Current Plan</div>
          <div className="col-span-2 text-center text-xs font-bold text-primary uppercase tracking-wider py-1 bg-primary/5 rounded border border-primary/20">Recommended</div>
        </div>
        <TradeOffRow label="Altitude" icon={Wind}
          current={`FL${Math.round(tradeoff.current_altitude_ft / 100)}`}
          recommended={`FL${Math.round(tradeoff.recommended_altitude_ft / 100)}`} />
        <TradeOffRow label="Fuel" icon={Gauge}
          current={`${tradeoff.current_fuel_kg.toLocaleString()} kg`}
          recommended={`${tradeoff.recommended_fuel_kg.toLocaleString()} kg (+${tradeoff.fuel_delta_pct}%)`} />
        <TradeOffRow label="Contrail Risk" icon={AlertTriangle}
          current={tradeoff.current_contrail_risk}
          recommended={tradeoff.recommended_contrail_risk} />
        <TradeOffRow label="Climate" icon={Leaf}
          current={tradeoff.current_climate_impact}
          recommended={tradeoff.recommended_climate_impact} />
        <TradeOffRow label="Flight Time" icon={TrendingUp}
          current={`${tradeoff.current_flight_time_min} min`}
          recommended={`${tradeoff.recommended_flight_time_min} min`} />
      </div>

      {/* Explainability Panel */}
      <div className="bg-card border border-border rounded-lg p-5">
        <h3 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground mb-2">Explainability</h3>
        <p className="text-sm text-muted-foreground mb-4">{explainability.summary}</p>
        <div className="space-y-3">
          {explainability.evidence.map((ev: any, i: number) => (
            <div key={i} className="flex items-start gap-4 p-3 bg-background rounded border border-border/60">
              <div className="flex items-center gap-2 shrink-0">
                <CheckCircle className="h-4 w-4 text-primary" />
                <span className="text-sm font-semibold">{ev.source}</span>
                <span className={`px-2 py-0.5 text-[10px] font-bold uppercase rounded border ${IMPACT_COLORS[ev.impact]}`}>
                  {ev.impact}
                </span>
              </div>
              <div className="flex-1">
                <p className="text-sm text-muted-foreground">{ev.finding}</p>
              </div>
              <div className="shrink-0 text-right">
                <div className="text-xs text-muted-foreground mb-0.5">Confidence</div>
                <div className="text-sm font-mono font-semibold">{Math.round(ev.confidence * 100)}%</div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
