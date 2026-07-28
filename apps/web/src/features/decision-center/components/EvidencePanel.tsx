import { useState } from 'react';
import { ChevronDown, ChevronRight, CheckCircle2, AlertTriangle } from 'lucide-react';
import type { EvidenceSummaryDTO } from '../services/decision.service';

export function EvidencePanel({ evidence }: { evidence: EvidenceSummaryDTO[] }) {
  if (!evidence || evidence.length === 0) return null;
  
  return (
    <div className="bg-card border border-border rounded text-card-foreground p-4">
      <h3 className="font-semibold text-md mb-3 text-primary">Evidence & Validation</h3>
      <div className="flex flex-col gap-2">
        {evidence.map((ev, i) => (
          <EvidenceItem key={i} ev={ev} />
        ))}
      </div>
    </div>
  );
}

function EvidenceItem({ ev }: { ev: EvidenceSummaryDTO }) {
  const [expanded, setExpanded] = useState(false);
  const isVerified = ev.status === 'Verified';
  
  return (
    <div className="border border-border rounded text-sm overflow-hidden bg-background">
      <div 
        className="flex items-center justify-between p-3 cursor-pointer hover:bg-accent/50"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center gap-2">
          {isVerified ? (
            <CheckCircle2 className="h-4 w-4 text-green-500" />
          ) : (
            <AlertTriangle className="h-4 w-4 text-yellow-500" />
          )}
          <span className="font-medium">{ev.source}</span>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs text-muted-foreground">{new Date(ev.last_updated).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</span>
          <span className="text-xs font-semibold px-2 py-1 rounded bg-secondary">{(ev.confidence * 100).toFixed(0)}%</span>
          {expanded ? <ChevronDown className="h-4 w-4 text-muted-foreground" /> : <ChevronRight className="h-4 w-4 text-muted-foreground" />}
        </div>
      </div>
      {expanded && (
        <div className="p-3 pt-0 text-muted-foreground border-t border-border bg-accent/20">
          <p className="mt-2 text-sm">{ev.summary}</p>
        </div>
      )}
    </div>
  );
}
