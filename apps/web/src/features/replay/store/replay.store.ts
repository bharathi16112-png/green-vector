import { create } from 'zustand/react';

interface ReplayState {
  currentFrameIndex: number;
  playbackSpeed: number;
  isPlaying: boolean;
  totalFrames: number;
  
  setCurrentFrame: (index: number) => void;
  setPlaybackSpeed: (speed: number) => void;
  setTotalFrames: (total: number) => void;
  play: () => void;
  pause: () => void;
  restart: () => void;
  nextFrame: () => void;
  prevFrame: () => void;
}

export const useReplayStore = create<ReplayState>((set) => ({
  currentFrameIndex: 0,
  playbackSpeed: 1,
  isPlaying: false,
  totalFrames: 0,
  
  setCurrentFrame: (index) => set((state) => ({ 
    currentFrameIndex: Math.max(0, Math.min(index, state.totalFrames - 1)) 
  })),
  setPlaybackSpeed: (speed) => set({ playbackSpeed: speed }),
  setTotalFrames: (total) => set({ totalFrames: total }),
  play: () => set((state) => ({ isPlaying: state.currentFrameIndex < state.totalFrames - 1 })),
  pause: () => set({ isPlaying: false }),
  restart: () => set({ currentFrameIndex: 0, isPlaying: false }),
  nextFrame: () => set((state) => {
    const nextIdx = state.currentFrameIndex + 1;
    if (nextIdx >= state.totalFrames) {
      return { isPlaying: false };
    }
    return { currentFrameIndex: nextIdx };
  }),
  prevFrame: () => set((state) => ({
    currentFrameIndex: Math.max(0, state.currentFrameIndex - 1)
  })),
}));
