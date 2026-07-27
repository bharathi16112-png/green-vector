import { useReplayStore } from '../store/replay.store';

export function PlaybackProgress() {
  const { currentFrameIndex, totalFrames } = useReplayStore();
  
  if (totalFrames <= 1) return null;

  const progressPct = (currentFrameIndex / (totalFrames - 1)) * 100;

  return (
    <div className="flex-1 max-w-md mx-6">
      <div className="flex justify-between text-xs text-muted-foreground mb-2">
        <span>Frame {currentFrameIndex + 1}</span>
        <span>{totalFrames} Frames</span>
      </div>
      <div className="h-2 w-full bg-card border border-border rounded-full overflow-hidden">
        <div 
          className="h-full bg-primary transition-all duration-300 ease-linear"
          style={{ width: `${progressPct}%` }}
        />
      </div>
    </div>
  );
}
