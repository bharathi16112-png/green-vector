import { create } from 'zustand/react';
import type { ScenarioStoreState } from '../../../../../../packages/types';

interface ScenarioStore extends ScenarioStoreState {
  setSelectedScenarioId: (id: string) => void;
  setComparisonScenarioId: (id: string) => void;
  setMapViewport: (viewport: ScenarioStoreState['mapViewport']) => void;
}

export const useScenarioStore = create<ScenarioStore>((set) => ({
  selectedScenarioId: 'climate_optimized',   // Default to recommended
  comparisonScenarioId: 'current',
  mapViewport: {
    longitude: -36.0,  // Center of North Atlantic
    latitude: 52.0,
    zoom: 3.2,
  },
  setSelectedScenarioId: (id) => set({ selectedScenarioId: id }),
  setComparisonScenarioId: (id) => set({ comparisonScenarioId: id }),
  setMapViewport: (viewport) => set({ mapViewport: viewport }),
}));
