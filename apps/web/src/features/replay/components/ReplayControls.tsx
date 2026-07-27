import { Play, Pause, SkipBack, SkipForward, RotateCcw } from 'lucide-react';
import { useReplayStore } from '../store/replay.store';

export function ReplayControls() {
  const { isPlaying, play, pause, restart, nextFrame, prevFrame, currentFrameIndex, totalFrames } = useReplayStore();

  const isEnd = currentFrameIndex >= totalFrames - 1;
  const isStart = currentFrameIndex === 0;

  return (
    <div className="flex items-center gap-2">
      <button 
        onClick={restart}
        disabled={isStart && !isPlaying}
        className="p-2 text-muted-foreground hover:text-foreground disabled:opacity-50 disabled:hover:text-muted-foreground transition-colors"
        title="Restart"
      >
        <RotateCcw className="h-4 w-4" />
      </button>

      <button 
        onClick={prevFrame}
        disabled={isStart}
        className="p-2 text-muted-foreground hover:text-foreground disabled:opacity-50 disabled:hover:text-muted-foreground transition-colors"
        title="Previous Frame"
      >
        <SkipBack className="h-4 w-4" />
      </button>

      <button 
        onClick={isPlaying ? pause : play}
        disabled={isEnd && !isPlaying}
        className="p-3 bg-primary text-primary-foreground rounded-full hover:bg-primary/90 transition-colors disabled:opacity-50 shadow-sm"
        title={isPlaying ? "Pause" : "Play"}
      >
        {isPlaying ? <Pause className="h-5 w-5" /> : <Play className="h-5 w-5 ml-0.5" />}
      </button>

      <button 
        onClick={nextFrame}
        disabled={isEnd}
        className="p-2 text-muted-foreground hover:text-foreground disabled:opacity-50 disabled:hover:text-muted-foreground transition-colors"
        title="Next Frame"
      >
        <SkipForward className="h-4 w-4" />
      </button>
    </div>
  );
}
