// Server-state hooks (TanStack Query). The selected cluster is seeded idempotently on first use.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "./api";
import { useWorkspace } from "./store";
import type { Formulation, PlanningScenario, Run } from "./types";

export function useCluster() {
  const clusterId = useWorkspace((s) => s.clusterId);
  return useQuery({
    queryKey: ["cluster", clusterId],
    queryFn: async () => {
      await api.seedCluster(clusterId); // idempotent; in snapshot mode this returns the stored cluster
      return api.cluster(clusterId);
    },
    staleTime: Infinity,
  });
}

export function usePlanningScenarios(enabled = true) {
  const clusterId = useWorkspace((s) => s.clusterId);
  return useQuery({
    queryKey: ["planning", clusterId],
    queryFn: () => api.planningList(clusterId),
    enabled,
  });
}

export function usePlanning(id: string | undefined) {
  return useQuery({ queryKey: ["planning-detail", id], queryFn: () => api.planning(id!), enabled: !!id });
}

export function useRun(id: string | undefined) {
  return useQuery({ queryKey: ["run", id], queryFn: () => api.run(id!), enabled: !!id, staleTime: Infinity, retry: 1 });
}

export function useRunPlan() {
  const qc = useQueryClient();
  const recordRun = useWorkspace((s) => s.recordRun);
  return useMutation({
    mutationFn: ({ planningScenarioId, formulation, options }: { planningScenarioId: string; formulation: Formulation; options?: Record<string, unknown> }) =>
      api.createRun(planningScenarioId, formulation, options),
    onSuccess: (run: Run) => {
      qc.setQueryData(["run", run.run_id], run);
      recordRun(run.planning_scenario_id, run.formulation, run.run_id);
    },
  });
}

export function useCreatePlanning() {
  const qc = useQueryClient();
  const clusterId = useWorkspace((s) => s.clusterId);
  return useMutation({
    mutationFn: async ({ name, overrides }: { name: string; overrides: PlanningScenario["overrides"] }) => {
      const created = await api.createPlanning(clusterId, name, overrides);
      return api.validatePlanning(created.planning_scenario_id);
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["planning", clusterId] }),
  });
}
