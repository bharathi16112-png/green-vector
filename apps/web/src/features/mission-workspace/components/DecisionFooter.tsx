import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import type { MissionState, DecisionEnum } from '../../../../../../../packages/types';
import { useSubmitDecision } from '../services/mission.service';
import { useMissionStore } from '../store/mission.store';
import { CheckCircle, XCircle, RefreshCw, ChevronUp, ChevronDown } from 'lucide-react';

export function DecisionFooter({ state }: { state: MissionState }) {
  const navigate = useNavigate();
  const { currentUser } = useMissionStore();
  const submitDecision = useSubmitDecision(state.mission.mission_id);
  const [notes, setNotes] = useState('');
  const [expanded, setExpanded] = useState(false);
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' } | null>(null);
  const [submitting, setSubmitting] = useState<DecisionEnum | null>(null);

  const showToast = (message: string, type: 'success' | 'error') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 4000);
  };

  const handleDecision = async (decision: DecisionEnum) => {
    setSubmitting(decision);
    try {
      await submitDecision.mutateAsync({
        decision,
        notes,
        reviewer: currentUser,
        timestamp: new Date().toISOString(),
        override_reason: decision === 'REJECT' ? notes : undefined,
      });

      const labels: Record<DecisionEnum, string> = {
        APPROVE: 'Recommendation approved. Mission released.',
        REJECT: 'Recommendation rejected. Mission returned to queue.',
        REQUEST_SCENARIO: 'Alternative scenario requested.',
      };
      showToast(labels[decision], 'success');

      if (decision === 'APPROVE' || decision === 'REJECT') {
        setTimeout(() => navigate('/ops'), 2000);
      }
    } catch {
      showToast('Failed to submit decision. Please try again.', 'error');
    } finally {
      setSubmitting(null);
    }
  };

  return (
    <div className="border-t border-border bg-card shrink-0">
      {/* Toast */}
      {toast && (
        <div className={`absolute bottom-24 right-6 px-4 py-3 rounded border text-sm font-medium z-50 ${
          toast.type === 'success'
            ? 'bg-primary/10 text-primary border-primary/30'
            : 'bg-destructive/10 text-destructive border-destructive/30'
        }`}>
          {toast.message}
        </div>
      )}

      {/* Notes expandable */}
      <button
        className="w-full flex items-center justify-between px-6 py-2 text-xs text-muted-foreground hover:text-foreground border-b border-border/50"
        onClick={() => setExpanded(e => !e)}
      >
        <span>Decision Notes (optional)</span>
        {expanded ? <ChevronDown className="h-3 w-3" /> : <ChevronUp className="h-3 w-3" />}
      </button>

      {expanded && (
        <div className="px-6 py-3 border-b border-border/50">
          <textarea
            value={notes}
            onChange={e => setNotes(e.target.value)}
            placeholder="Enter decision rationale or override reason..."
            rows={3}
            className="w-full bg-background border border-border rounded px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-primary resize-none"
          />
        </div>
      )}

      {/* Action Buttons */}
      <div className="px-6 py-4 flex items-center justify-between">
        <div className="text-xs text-muted-foreground">
          Dispatcher: <span className="text-foreground font-medium">{currentUser}</span>
          {state.mock_mode && (
            <span className="ml-3 px-2 py-0.5 rounded border border-warning/30 bg-warning/10 text-warning text-[10px] font-bold uppercase tracking-wider">
              Mock Mode
            </span>
          )}
        </div>

        <div className="flex items-center gap-3">
          <button
            id="btn-reject"
            onClick={() => handleDecision('REJECT')}
            disabled={!!submitting}
            className="flex items-center gap-2 px-4 py-2 rounded border border-destructive/50 text-destructive hover:bg-destructive/10 transition-colors text-sm font-medium disabled:opacity-50"
          >
            <XCircle className="h-4 w-4" />
            {submitting === 'REJECT' ? 'Rejecting...' : 'Reject Recommendation'}
          </button>

          <button
            id="btn-request-scenario"
            onClick={() => handleDecision('REQUEST_SCENARIO')}
            disabled={!!submitting}
            className="flex items-center gap-2 px-4 py-2 rounded border border-warning/50 text-warning hover:bg-warning/10 transition-colors text-sm font-medium disabled:opacity-50"
          >
            <RefreshCw className="h-4 w-4" />
            {submitting === 'REQUEST_SCENARIO' ? 'Requesting...' : 'Request New Scenario'}
          </button>

          <button
            id="btn-approve"
            onClick={() => handleDecision('APPROVE')}
            disabled={!!submitting}
            className="flex items-center gap-2 px-5 py-2 rounded bg-primary text-primary-foreground hover:bg-primary/90 transition-colors text-sm font-semibold disabled:opacity-50"
          >
            <CheckCircle className="h-4 w-4" />
            {submitting === 'APPROVE' ? 'Approving...' : 'Approve Recommendation'}
          </button>
        </div>
      </div>
    </div>
  );
}
