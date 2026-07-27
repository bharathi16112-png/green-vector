import { useReplayStore } from '../store/replay.store';
import { ReplayFrameCard } from './ReplayFrameCard';
import type { ReplayFrame } from '../services/replay.service';
import { useEffect, useRef } from 'react';

export function ReplayTimeline({ frames }: { frames: ReplayFrame[] }) {
  const { currentFrameIndex, setCurrentFrame } = useReplayStore();
  const activeRef = useRef<HTMLDivElement>(null);

  // Auto-scroll timeline to active frame
  useEffect(() => {
    if (activeRef.current) {
      activeRef.current.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }, [currentFrameIndex]);

  return (
    <div className="flex flex-col gap-4 overflow-y-auto pr-4 h-[600px] scrollbar-thin scrollbar-thumb-border">
      {frames.map((frame, idx) => (
        <div 
          key={`${frame.sequence}-${idx}`} 
          ref={idx === currentFrameIndex ? activeRef : null}
          onClick={() => setCurrentFrame(idx)}
        >
          <ReplayFrameCard 
            frame={frame} 
            isActive={idx === currentFrameIndex} 
          />
        </div>
      ))}
    </div>
  );
}
