import { create } from 'zustand/react';

interface MissionWorkspaceState {
  selectedMissionId: string | null;
  currentUser: string;
  activeTab: 'decision' | 'overview' | 'recommendation' | 'map' | 'timeline' | 'replay' | 'execution' | 'audit';
  setSelectedMissionId: (id: string | null) => void;
  setActiveTab: (tab: MissionWorkspaceState['activeTab']) => void;
}

export const useMissionStore = create<MissionWorkspaceState>((set) => ({
  selectedMissionId: null,
  currentUser: 'J. Davies',
  activeTab: 'decision',
  setSelectedMissionId: (id) => set({ selectedMissionId: id }),
  setActiveTab: (tab) => set({ activeTab: tab }),
}));
