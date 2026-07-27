import type { AuditMetadata, OrchestratorMetadata } from '../../../../../../../packages/types';
import { FileText, Clock } from 'lucide-react';

export function AuditTab({ audit, orchestrator }: {
  audit: AuditMetadata;
  orchestrator: OrchestratorMetadata;
}) {
  return (
    <div className="space-y-6">
      {/* Audit Metadata */}
      <div className="bg-card border border-border rounded-lg p-5">
        <h3 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground mb-4">Audit Record</h3>
        <div className="grid grid-cols-2 gap-4 text-sm">
          {[
            { label: 'Mission ID', value: audit.mission_id },
            { label: 'Created At', value: new Date(audit.created_at).toISOString().replace('T', ' ').substring(0, 19) + ' UTC' },
            { label: 'Last Updated', value: new Date(audit.last_updated).toISOString().replace('T', ' ').substring(0, 19) + ' UTC' },
            { label: 'Execution ID', value: orchestrator.execution_id },
            { label: 'Workflow Version', value: `v${orchestrator.workflow_version}` },
            { label: 'Mock Mode', value: orchestrator.mock_mode ? 'Active (LangGraph pending)' : 'Disabled (LangGraph live)' },
          ].map(item => (
            <div key={item.label} className="flex flex-col gap-1 bg-background border border-border rounded px-3 py-2">
              <span className="text-[10px] uppercase tracking-wider text-muted-foreground">{item.label}</span>
              <span className="font-mono text-sm">{item.value}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Decision History */}
      <div className="bg-card border border-border rounded-lg p-5">
        <h3 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground mb-4">Decision History</h3>
        {audit.decisions.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-12 text-muted-foreground gap-2">
            <Clock className="h-8 w-8" />
            <p className="text-sm">No decisions recorded yet.</p>
            <p className="text-xs">Submit a decision from the panel below.</p>
          </div>
        ) : (
          <div className="space-y-2">
            {audit.decisions.map((dec: any, i: number) => (
              <div key={i} className="flex items-center gap-3 p-3 bg-background border border-border rounded">
                <FileText className="h-4 w-4 text-muted-foreground" />
                <pre className="text-xs font-mono text-muted-foreground">{JSON.stringify(dec, null, 2)}</pre>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
