import { useParams, useNavigate } from 'react-router-dom';
import { useMission } from './services/mission.service';
import { MissionHeader } from './components/MissionHeader';
import { MissionBody } from './components/MissionBody';
import { DecisionFooter } from './components/DecisionFooter';
import { ArrowLeft, Loader2, AlertCircle } from 'lucide-react';

export function MissionWorkspace() {
  const { missionId } = useParams<{ missionId: string }>();
  const navigate = useNavigate();
  const { data: state, isLoading, error } = useMission(missionId!);

  if (isLoading) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center gap-3 text-muted-foreground">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
        <p className="text-sm">Loading mission workspace...</p>
        <p className="text-xs font-mono">{missionId}</p>
      </div>
    );
  }

  if (error || !state) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center gap-3 text-muted-foreground">
        <AlertCircle className="h-8 w-8 text-destructive" />
        <p className="text-sm text-destructive">Failed to load mission data.</p>
        <button onClick={() => navigate('/ops')} className="text-xs text-primary hover:underline">
          ← Return to Operations Center
        </button>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full">
      {/* Back Navigation */}
      <div className="px-6 py-2 shrink-0 flex items-center gap-2">
        <button
          onClick={() => navigate('/ops')}
          className="flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground transition-colors"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Operations Center
        </button>
        <span className="text-border">/</span>
        <span className="text-xs text-foreground font-medium">{state.mission.flight_number} — Mission Workspace</span>
      </div>

      {/* Header */}
      <MissionHeader mission={state.mission} />

      {/* Tabbed Body */}
      <MissionBody state={state} />

      {/* Sticky Decision Footer */}
      <DecisionFooter state={state} />
    </div>
  );
}
