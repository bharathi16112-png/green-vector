import { useTimeline } from '../services/timeline.service';
import { TimelineHeader } from './TimelineHeader';
import { TimelineSummary } from './TimelineSummary';
import { TimelineList } from './TimelineList';
import { TimelineLegend } from './TimelineLegend';
import { TimelineSkeleton } from './TimelineSkeleton';
import { AlertCircle } from 'lucide-react';

export function TimelinePanel({ missionId, flightNumber }: { missionId: string, flightNumber: string }) {
  const { data, isLoading, error } = useTimeline(missionId);

  if (isLoading) {
    return <TimelineSkeleton />;
  }

  if (error || !data) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center gap-3 p-12 text-muted-foreground">
        <AlertCircle className="h-8 w-8 text-destructive" />
        <p className="text-sm text-destructive">Failed to load execution timeline.</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full bg-background">
      <TimelineHeader summary={data.summary} flightNumber={flightNumber} />
      <TimelineSummary summary={data.summary} />
      
      <div className="flex-1 overflow-y-auto">
        <TimelineList events={data.events} />
      </div>

      <TimelineLegend />
    </div>
  );
}
