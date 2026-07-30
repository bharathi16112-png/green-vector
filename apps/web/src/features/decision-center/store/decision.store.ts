import { create } from 'zustand/react';

export type DispatcherAction = 'APPROVE' | 'REJECT' | 'REQUEST_SCENARIO' | null;

interface DecisionState {
  selectedAction: DispatcherAction;
  notes: string;
  isSubmitting: boolean;
  confirmationVisible: boolean;
  errorMessage: string | null;
  auditId: string | null;

  setSelectedAction: (action: DispatcherAction) => void;
  setNotes: (notes: string) => void;
  setIsSubmitting: (isSubmitting: boolean) => void;
  setConfirmationVisible: (visible: boolean) => void;
  setErrorMessage: (message: string | null) => void;
  setAuditId: (auditId: string | null) => void;
  resetDecision: () => void;
  dismissConfirmation: () => void;
}

export const useDecisionStore = create<DecisionState>((set) => ({
  selectedAction: null,
  notes: '',
  isSubmitting: false,
  confirmationVisible: false,
  errorMessage: null,
  auditId: null,

  setSelectedAction: (action) => set({ selectedAction: action }),
  setNotes: (notes) => set({ notes }),
  setIsSubmitting: (isSubmitting) => set({ isSubmitting }),
  setConfirmationVisible: (visible) => set({ confirmationVisible: visible }),
  setErrorMessage: (message) => set({ errorMessage: message }),
  setAuditId: (auditId) => set({ auditId }),
  resetDecision: () => set({ 
    selectedAction: null, 
    notes: '', 
    confirmationVisible: false, 
    errorMessage: null,
    auditId: null 
  }),
  dismissConfirmation: () => set({ confirmationVisible: false }),
}));
