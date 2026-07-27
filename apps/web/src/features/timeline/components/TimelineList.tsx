import type { TimelineEvent } from '../services/timeline.service';
import { TimelineEventCard } from './TimelineEventCard';

export function TimelineList({ events }: { events: TimelineEvent[] }) {
  if (!events || events.length === 0) {
    return (
      <div className="p-12 text-center text-muted-foreground">
        No execution timeline available.
      </div>
    );
  }

  return (
    <div className="p-8 pb-12">
      {events.map((evt, index) => (
        <TimelineEventCard 
          key={evt.id} 
          event={evt} 
          isLast={index === events.length - 1} 
        />
      ))}
    </div>
  );
}
