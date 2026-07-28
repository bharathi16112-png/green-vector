import { create } from 'zustand';

export type DispatcherAction = 'APPROVE' | 'REJECT' | 'REQUEST_SCENARIO' | null;

interface DecisionState {
  selectedAction: DispatcherAction;
  notes: string;
  isSubmitting: boolean;
  confirmationVisible: boolean;

  setSelectedAction: (action: DispatcherAction) => void;
  setNotes: (notes: string) => void;
  submitDecision: () => void;
  resetDecision: () => void;
  dismissConfirmation: () => void;
}

export const useDecisionStore = create<DecisionState>((set) => ({
  selectedAction: null,
  notes: '',
  isSubmitting: false,
  confirmationVisible: false,

  setSelectedAction: (action) => set({ selectedAction: action }),
  setNotes: (notes) => set({ notes }),
  submitDecision: () => {
    set({ isSubmitting: true });
    // Simulate async submission (persistence in Module 06)
    setTimeout(() => {
      set({ isSubmitting: false, confirmationVisible: true });
    }, 800);
  },
  resetDecision: () => set({ selectedAction: null, notes: '', confirmationVisible: false }),
  dismissConfirmation: () => set({ confirmationVisible: false }),
}));
