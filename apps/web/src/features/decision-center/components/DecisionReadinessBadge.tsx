import type { DecisionReadiness } from '../services/decision.service';

export function DecisionReadinessBadge({ readiness }: { readiness: DecisionReadiness }) {
  if (!readiness) return null;
  
  let colorClass = "bg-green-500/10 text-green-500 border-green-500/20";
  if (readiness.status === "REVIEW_REQUIRED") colorClass = "bg-yellow-500/10 text-yellow-500 border-yellow-500/20";
  if (readiness.status === "BLOCKED") colorClass = "bg-red-500/10 text-red-500 border-red-500/20";

  return (
    <div className={`p-3 rounded border flex items-start gap-3 ${colorClass} mb-4`}>
      <div className="flex-1">
        <div className="font-bold text-sm mb-1">{readiness.status.replace('_', ' ')}</div>
        <div className="text-xs opacity-90">{readiness.summary}</div>
        {readiness.blocking_reasons?.length > 0 && (
          <ul className="list-disc pl-4 mt-2 text-xs">
            {readiness.blocking_reasons.map((reason: string, i: number) => (
              <li key={i}>{reason}</li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
