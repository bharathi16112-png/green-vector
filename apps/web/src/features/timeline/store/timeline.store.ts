import { create } from 'zustand/react';

interface TimelineState {
  selectedEventId: string | null;
  expandedEventIds: Set<string>;
  setSelectedEventId: (id: string | null) => void;
  toggleEventExpanded: (id: string) => void;
  expandAll: (ids: string[]) => void;
  collapseAll: () => void;
}

export const useTimelineStore = create<TimelineState>((set) => ({
  selectedEventId: null,
  expandedEventIds: new Set<string>(),
  
  setSelectedEventId: (id) => set({ selectedEventId: id }),
  
  toggleEventExpanded: (id) => set((state) => {
    const newSet = new Set(state.expandedEventIds);
    if (newSet.has(id)) {
      newSet.delete(id);
    } else {
      newSet.add(id);
    }
    return { expandedEventIds: newSet };
  }),
  
  expandAll: (ids) => set({ expandedEventIds: new Set(ids) }),
  collapseAll: () => set({ expandedEventIds: new Set() })
}));
