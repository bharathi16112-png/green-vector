import type { AgentStatus, OrchestratorMetadata, AgentStatusEnum } from '../../../../../../../packages/types';
import { CheckCircle, Loader2, Clock, AlertCircle, Cpu, Zap } from 'lucide-react';

const STATUS_CONFIG: Record<AgentStatusEnum, { icon: React.ElementType; color: string; label: string }> = {
  COMPLETED: { icon: CheckCircle, color: 'text-primary', label: 'Completed' },
  RUNNING: { icon: Loader2, color: 'text-warning', label: 'Running' },
  WAITING: { icon: Clock, color: 'text-muted-foreground', label: 'Waiting' },
  FAILED: { icon: AlertCircle, color: 'text-destructive', label: 'Failed' },
};

function AgentCard({ agent, index }: { agent: AgentStatus; index: number }) {
  const cfg = STATUS_CONFIG[agent.status];
  const Icon = cfg.icon;

  return (
    <div className="flex gap-4">
      {/* Step connector */}
      <div className="flex flex-col items-center">
        <div className={`h-8 w-8 rounded-full border-2 flex items-center justify-center shrink-0 ${
          agent.status === 'COMPLETED' ? 'border-primary bg-primary/10' :
          agent.status === 'RUNNING' ? 'border-warning bg-warning/10' :
          agent.status === 'FAILED' ? 'border-destructive bg-destructive/10' :
          'border-border bg-background'
        }`}>
          <Icon className={`h-4 w-4 ${cfg.color} ${agent.status === 'RUNNING' ? 'animate-spin' : ''}`} />
        </div>
        {index < 4 && <div className="w-px flex-1 bg-border mt-1 mb-1" />}
      </div>

      {/* Agent details */}
      <div className="flex-1 pb-5">
        <div className="bg-card border border-border rounded-lg p-4">
          <div className="flex items-start justify-between mb-2">
            <div>
              <span className="font-semibold text-sm">{agent.agent_name}</span>
              <span className={`ml-2 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider rounded border ${
                agent.status === 'COMPLETED' ? 'bg-primary/10 text-primary border-primary/30' :
                agent.status === 'RUNNING' ? 'bg-warning/10 text-warning border-warning/30' :
                agent.status === 'FAILED' ? 'bg-destructive/10 text-destructive border-destructive/30' :
                'bg-muted text-muted-foreground border-border'
              }`}>
                {cfg.label}
              </span>
            </div>
            <div className="flex items-center gap-4 text-xs text-muted-foreground">
              {agent.duration_ms && (
                <span className="flex items-center gap-1 font-mono">
                  <Zap className="h-3 w-3" />
                  {agent.duration_ms} ms
                </span>
              )}
              {agent.confidence !== undefined && (
                <span className="flex items-center gap-1">
                  <Cpu className="h-3 w-3" />
                  {Math.round(agent.confidence * 100)}% conf
                </span>
              )}
            </div>
          </div>
          {agent.summary && (
            <p className="text-sm text-muted-foreground">{agent.summary}</p>
          )}
          {agent.started_at && (
            <div className="flex gap-4 mt-2 pt-2 border-t border-border/50 text-xs text-muted-foreground font-mono">
              <span>Start: {new Date(agent.started_at).toISOString().substring(11, 23)}</span>
              {agent.finished_at && (
                <span>End: {new Date(agent.finished_at).toISOString().substring(11, 23)}</span>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export function ExecutionTab({ agents, orchestrator }: {
  agents: AgentStatus[];
  orchestrator: OrchestratorMetadata;
}) {
  return (
    <div className="space-y-6">
      {/* Orchestrator Metadata */}
      <div className="bg-card border border-border rounded-lg p-5">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">Orchestrator</h3>
          <div className="flex items-center gap-2">
            {orchestrator.mock_mode && (
              <span className="px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider rounded border border-warning/30 bg-warning/10 text-warning">
                Mock Mode
              </span>
            )}
            <span className={`px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider rounded border ${
              orchestrator.state === 'COMPLETED' ? 'border-primary/30 bg-primary/10 text-primary' : 'border-border bg-muted text-muted-foreground'
            }`}>
              {orchestrator.state}
            </span>
          </div>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { label: 'Execution ID', value: orchestrator.execution_id, mono: true },
            { label: 'Workflow Version', value: `v${orchestrator.workflow_version}`, mono: true },
            { label: 'Total Time', value: `${orchestrator.total_execution_time_ms} ms`, mono: true },
            { label: 'Completed At', value: new Date(orchestrator.completed_at).toISOString().substring(11, 19) + ' UTC', mono: true },
          ].map(item => (
            <div key={item.label} className="bg-background rounded border border-border px-3 py-2">
              <div className="text-[10px] uppercase tracking-wider text-muted-foreground mb-1">{item.label}</div>
              <div className={`text-sm font-medium ${item.mono ? 'font-mono' : ''}`}>{item.value}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Agent Timeline */}
      <div>
        <h3 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground mb-4">Agent Timeline</h3>
        <div className="pl-2">
          {agents.map((agent, i) => (
            <AgentCard key={agent.agent_name} agent={agent} index={i} />
          ))}
        </div>
      </div>
    </div>
  );
}
