import type { TradeOffSummaryDTO } from '../services/decision.service';

export function TradeoffComparison({ tradeoffs }: { tradeoffs: TradeOffSummaryDTO }) {
  if (!tradeoffs) return null;
  
  return (
    <div className="bg-card border border-border rounded text-card-foreground p-4">
      <h3 className="font-semibold text-md mb-3 text-primary">Trade-off Comparison</h3>
      <table className="w-full text-sm text-left">
        <thead className="text-xs uppercase text-muted-foreground border-b border-border">
          <tr>
            <th className="py-2">Metric</th>
            <th className="py-2">Current</th>
            <th className="py-2">Recommended</th>
            <th className="py-2 text-right">Delta</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          <tr>
            <td className="py-2 font-medium">Altitude (FL)</td>
            <td className="py-2">{tradeoffs.current_altitude_ft / 100}</td>
            <td className="py-2">{tradeoffs.recommended_altitude_ft / 100}</td>
            <td className="py-2 text-right">{(tradeoffs.altitude_change_ft / 100) > 0 ? '+' : ''}{tradeoffs.altitude_change_ft / 100}</td>
          </tr>
          <tr>
            <td className="py-2 font-medium">Fuel</td>
            <td className="py-2">Baseline</td>
            <td className="py-2">Modified</td>
            <td className={`py-2 text-right ${tradeoffs.fuel_delta_pct > 0 ? 'text-yellow-500' : 'text-green-500'}`}>
              {tradeoffs.fuel_delta_pct > 0 ? '+' : ''}{tradeoffs.fuel_delta_pct}%
            </td>
          </tr>
          <tr>
            <td className="py-2 font-medium">Contrail Risk</td>
            <td className="py-2">{tradeoffs.current_contrail_risk}</td>
            <td className="py-2 text-green-500">{tradeoffs.recommended_contrail_risk}</td>
            <td className="py-2 text-right text-green-500">{tradeoffs.contrail_reduction_pct > 0 ? '-' : ''}{tradeoffs.contrail_reduction_pct}%</td>
          </tr>
          <tr>
            <td className="py-2 font-medium">Schedule Delay</td>
            <td className="py-2">0 min</td>
            <td className="py-2">{tradeoffs.schedule_impact_minutes} min</td>
            <td className="py-2 text-right">{tradeoffs.schedule_impact_minutes > 0 ? '+' : ''}{tradeoffs.schedule_impact_minutes} min</td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}
