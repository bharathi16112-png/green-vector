import { useReplayStore } from '../store/replay.store';

const SPEEDS = [0.5, 1, 2, 4];

export function PlaybackSpeedSelector() {
  const { playbackSpeed, setPlaybackSpeed } = useReplayStore();

  return (
    <div className="flex bg-card/50 border border-border rounded overflow-hidden shadow-sm">
      {SPEEDS.map(speed => (
        <button
          key={speed}
          onClick={() => setPlaybackSpeed(speed)}
          className={`px-3 py-1.5 text-xs font-medium transition-colors border-r border-border last:border-r-0 ${
            playbackSpeed === speed
              ? 'bg-primary text-primary-foreground'
              : 'text-muted-foreground hover:bg-card hover:text-foreground'
          }`}
        >
          {speed}x
        </button>
      ))}
    </div>
  );
}
