import type { DispatcherActionDTO } from '../services/decision.service';
import { useDecisionStore } from '../store/decision.store';
import { useSubmitDecision } from '../../mission-workspace/services/mission.service';

interface DecisionConsoleProps {
  actions: DispatcherActionDTO[];
  missionId: string;
}

export function DecisionConsole({ actions, missionId }: DecisionConsoleProps) {
  const {
    notes,
    setNotes,
    selectedAction,
    setSelectedAction,
    isSubmitting,
    setIsSubmitting,
    confirmationVisible,
    setConfirmationVisible,
    errorMessage,
    setErrorMessage,
    setAuditId,
    auditId,
  } = useDecisionStore();

  const submitDecision = useSubmitDecision(missionId);

  const handleSubmit = (action: DispatcherActionDTO['action']) => {
    setSelectedAction(action);
    setErrorMessage(null);
    setIsSubmitting(true);

    submitDecision.mutate(
      {
        decision: action,
        notes,
        reviewer: 'Dispatcher', // populated from user identity in future; fixed per Req 2.7
        timestamp: new Date().toISOString(),
      },
      {
        onSuccess: (data) => {
          setAuditId(data.audit_id);
          setIsSubmitting(false);
          setConfirmationVisible(true);
        },
        onError: (error) => {
          const detail =
            (error as any).response?.data?.detail ?? error.message ?? 'Submission failed';
          setErrorMessage(detail);
          setIsSubmitting(false);
        },
      }
    );
  };

  return (
    <div className="bg-card border border-border rounded text-card-foreground p-4 mt-6 border-l-4 border-l-primary">
      <h3 className="font-semibold text-lg mb-4 text-primary">Decision Console</h3>

      {confirmationVisible && (
        <div className="mb-4 p-3 bg-green-500/10 border border-green-500/20 text-green-500 rounded text-sm font-medium">
          Decision successfully recorded.{auditId ? ` Audit ID: ${auditId}` : ''}
        </div>
      )}

      {errorMessage && (
        <div className="mb-4 p-3 bg-destructive/10 border border-destructive/20 text-destructive rounded text-sm font-medium">
          {errorMessage}
        </div>
      )}

      <div className="mb-4">
        <label className="block text-xs uppercase text-muted-foreground mb-2">Decision Notes</label>
        <textarea
          className="w-full bg-background border border-border rounded p-3 text-sm focus:outline-none focus:ring-1 focus:ring-primary min-h-[100px]"
          placeholder="Enter operational rationale..."
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          disabled={isSubmitting}
        />
      </div>

      <div className="flex gap-3">
        {actions.map((act) => (
          <button
            key={act.action}
            disabled={isSubmitting}
            onClick={() => handleSubmit(act.action)}
            className={`flex-1 py-2 px-4 rounded font-medium text-sm transition-colors
              ${act.action === 'APPROVE' ? 'bg-primary text-primary-foreground hover:bg-primary/90' :
                act.action === 'REJECT' ? 'bg-destructive text-destructive-foreground hover:bg-destructive/90' :
                'bg-secondary text-secondary-foreground hover:bg-secondary/80'}
              ${isSubmitting ? 'opacity-50 cursor-not-allowed' : ''}
            `}
          >
            {isSubmitting && selectedAction === act.action ? 'Processing...' : act.label}
          </button>
        ))}
      </div>
    </div>
  );
}
