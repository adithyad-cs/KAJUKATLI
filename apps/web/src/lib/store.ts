// Client state (ADR-020): Zustand for UI selections; TanStack Query for server state.
import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";

import { clusterOption, CLUSTER_OPTIONS, DEFAULT_CLUSTER_ID } from "./api";
import { initialProfile, type QualityProfile } from "./capabilities";
import type { Formulation } from "./types";

interface WorkspaceState {
  clusterId: string;
  planningScenarioId: string;
  runsByScenario: Record<string, Partial<Record<Formulation, string>>>;
  quality: QualityProfile;
  theme: "dark" | "light";
  setCluster: (id: string) => void;
  setPlanningScenario: (id: string) => void;
  recordRun: (planningScenarioId: string, formulation: Formulation, runId: string) => void;
  forgetRuns: () => void;
  setQuality: (q: QualityProfile) => void;
  toggleTheme: () => void;
}

export const useWorkspace = create<WorkspaceState>()(
  persist(
    (set) => ({
      clusterId: DEFAULT_CLUSTER_ID,
      planningScenarioId: clusterOption(DEFAULT_CLUSTER_ID).planningId,
      runsByScenario: {},
      quality: typeof navigator !== "undefined" ? initialProfile() : "balanced",
      theme: "dark",
      // switching cluster selects that cluster's built-in planning scenario; runs stay recorded per scenario
      setCluster: (id) => set({ clusterId: clusterOption(id).id, planningScenarioId: clusterOption(id).planningId }),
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
      version: 2, // v2: per-cluster selection (older sessions start on the default cluster)
      storage: createJSONStorage(() => sessionStorage),
      migrate: (persisted) => {
        const p = (persisted ?? {}) as Partial<WorkspaceState>;
        return { ...p, clusterId: DEFAULT_CLUSTER_ID, planningScenarioId: clusterOption(DEFAULT_CLUSTER_ID).planningId, runsByScenario: {} } as WorkspaceState;
      },
      onRehydrateStorage: () => (state) => {
        if (state) {
          document.documentElement.dataset.theme = state.theme;
          if (!CLUSTER_OPTIONS.some((o) => o.id === state.clusterId)) state.setCluster(DEFAULT_CLUSTER_ID);
        }
      },
    },
  ),
);

export function useActiveRuns(): Partial<Record<Formulation, string>> {
  const { planningScenarioId, runsByScenario } = useWorkspace();
  return runsByScenario[planningScenarioId] ?? {};
}
