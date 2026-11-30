// Client state (ADR-020): Zustand for UI selections; TanStack Query for server state.
import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";

import { DEMO_PLANNING_ID } from "./api";
import { initialProfile, type QualityProfile } from "./capabilities";
import type { Formulation } from "./types";

interface WorkspaceState {
  planningScenarioId: string;
  runsByScenario: Record<string, Partial<Record<Formulation, string>>>;
  quality: QualityProfile;
  theme: "dark" | "light";
  setPlanningScenario: (id: string) => void;
  recordRun: (planningScenarioId: string, formulation: Formulation, runId: string) => void;
  forgetRuns: () => void;
  setQuality: (q: QualityProfile) => void;
  toggleTheme: () => void;
}

export const useWorkspace = create<WorkspaceState>()(
  persist(
    (set) => ({
      planningScenarioId: DEMO_PLANNING_ID,
      runsByScenario: {},
      quality: typeof navigator !== "undefined" ? initialProfile() : "balanced",
      theme: "dark",
      setPlanningScenario: (id) => set({ planningScenarioId: id }),
      recordRun: (ps, f, runId) =>
        set((s) => ({ runsByScenario: { ...s.runsByScenario, [ps]: { ...s.runsByScenario[ps], [f]: runId } } })),
      forgetRuns: () => set({ runsByScenario: {} }),
      setQuality: (quality) => set({ quality }),
      toggleTheme: () =>
        set((s) => {
          const theme = s.theme === "dark" ? "light" : "dark";
          document.documentElement.dataset.theme = theme;
          return { theme };
        }),
    }),
    {
      name: "kuan-workspace",
      storage: createJSONStorage(() => sessionStorage),
      onRehydrateStorage: () => (state) => {
        if (state) document.documentElement.dataset.theme = state.theme;
      },
    },
  ),
);

export function useActiveRuns(): Partial<Record<Formulation, string>> {
  const { planningScenarioId, runsByScenario } = useWorkspace();
  return runsByScenario[planningScenarioId] ?? {};
}
