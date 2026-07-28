import type { RecommendationSummaryDTO } from '../services/decision.service';

export function RecommendationSnapshot({ recommendation }: { recommendation: RecommendationSummaryDTO }) {
  if (!recommendation) return null;
  return (
    <div className="bg-card border border-border p-4 rounded text-card-foreground">
      <div className="flex justify-between items-center mb-4 border-b border-border pb-2">
        <h3 className="font-semibold text-lg text-primary">AI Recommendation: {recommendation.recommended_action}</h3>
        <div className="text-xs text-muted-foreground flex gap-3 items-center">
          <span className="bg-primary/20 text-primary px-2 py-0.5 rounded text-[10px] font-bold tracking-wider">
            {recommendation.version}
          </span>
          <span>
            {new Date(recommendation.generated_at).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})} UTC
          </span>
        </div>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
        <div>
          <div className="text-muted-foreground text-xs uppercase">Confidence</div>
          <div className="font-medium text-green-500">{(recommendation.confidence * 100).toFixed(0)}%</div>
        </div>
        <div className="col-span-3">
          <div className="text-muted-foreground text-xs uppercase">Reasoning</div>
          <div className="italic text-muted-foreground">{recommendation.reasoning_summary}</div>
        </div>
      </div>
    </div>
  );
}
