import { useEffect } from 'react';
import { useReplay } from '../services/replay.service';
import { useReplayStore } from '../store/replay.store';
import { ReplayControls } from './ReplayControls';
import { PlaybackProgress } from './PlaybackProgress';
import { PlaybackSpeedSelector } from './PlaybackSpeedSelector';
import { ReplayTimeline } from './ReplayTimeline';
import { ReplayViewport } from './ReplayViewport';
import { ReplaySummary } from './ReplaySummary';

export function ReplayPanel({ missionId }: { missionId: string }) {
  const { data: replay, isLoading, isError } = useReplay(missionId);
  const { currentFrameIndex, isPlaying, playbackSpeed, setTotalFrames, nextFrame } = useReplayStore();

  useEffect(() => {
    if (replay?.total_frames) {
      setTotalFrames(replay.total_frames);
    }
  }, [replay, setTotalFrames]);

  useEffect(() => {
    let interval: number;
    if (isPlaying) {
      // Base speed is let's say 1.5 seconds per frame for 1x
      const intervalMs = 1500 / playbackSpeed;
      interval = window.setInterval(() => {
        nextFrame();
      }, intervalMs);
    }
    return () => clearInterval(interval);
  }, [isPlaying, playbackSpeed, nextFrame]);

  if (isLoading) {
    return (
      <div className="flex h-96 items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  if (isError || !replay) {
    return (
      <div className="p-8 text-center text-destructive">
        <p>Failed to load mission replay data.</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full animate-in fade-in duration-300">
      <div className="flex items-center justify-between p-4 bg-background border-b border-border mb-6 shadow-sm">
        <div className="flex items-center gap-4">
          <ReplayControls />
          <div className="h-6 w-px bg-border mx-2" />
          <PlaybackSpeedSelector />
        </div>
        <PlaybackProgress />
      </div>

      <ReplaySummary replay={replay} />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 h-full">
        <div className="lg:col-span-1 border-r border-border pr-6">
          <h3 className="text-lg font-semibold mb-4 flex items-center justify-between">
            Execution Timeline
            <span className="text-xs font-normal text-muted-foreground bg-muted px-2 py-1 rounded">
              {currentFrameIndex + 1} / {replay.total_frames}
            </span>
          </h3>
          <ReplayTimeline frames={replay.replay_frames} />
        </div>
        <div className="lg:col-span-2">
          <ReplayViewport activeFrame={replay.replay_frames[currentFrameIndex]} />
        </div>
      </div>
    </div>
  );
}
