// Global application shell (docs/APPLICATION_UX_SPECIFICATION.md §1): navigation rail, top bar, cluster switcher and
// the provenance banner of the selected cluster.
// Phase gating (status doc §4): only implemented routes appear in the navigation.
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";
import { NavLink, Outlet, useLocation } from "react-router";

import { CLUSTER_OPTIONS, request, resolveDataMode, snapshotFallbackReason, snapshotMeta, subscribeDataMode, useDataMode } from "../lib/api";
import { useCluster } from "../lib/queries";
import { useWorkspace } from "../lib/store";

const NAV = [
  { group: "Understand", items: [{ to: "/app/overview", label: "Overview" }, { to: "/app/aquifer", label: "Aquifer 3D" }] },
  {
    group: "Decide",
    items: [
      { to: "/app/scenarios", label: "Scenario Builder" },
      { to: "/app/optimization", label: "Optimization" },
      { to: "/app/compare", label: "Compare" },
    ],
  },
  { group: "Investigate", items: [{ to: "/app/evidence", label: "Evidence & next measurement" }] },
];

function ServiceStatus() {
  const mode = useDataMode();
  const resolved = useQuery({ queryKey: ["data-mode"], queryFn: resolveDataMode, staleTime: Infinity });
  const health = useQuery({
    queryKey: ["health"],
    queryFn: () => request<{ status: string; database: string }>("GET", "/api/v1/health/ready"),
    enabled: resolved.data === "live" && mode === "live",
    refetchInterval: 30_000,
    retry: 0,
  });
  const snap = useQuery({ queryKey: ["snapshot-meta", mode], queryFn: snapshotMeta, enabled: mode === "snapshot" });
  if (mode === "snapshot") {
    const reason = snapshotFallbackReason();
    return (
      <span className="label-mono text-warning" title={[snap.data?.note, reason ? `Fallback: ${reason}. Reload to retry the live service.` : null].filter(Boolean).join(" ")}>
        Offline snapshot — computed {snap.data?.computed_at?.slice(0, 16).replace("T", " ") ?? "…"} UTC
      </span>
    );
  }
  if (health.isError) return <span className="label-mono text-danger">Can't reach the KUAN service</span>;
  return <span className="label-mono text-muted">{health.data ? `Live · ${health.data.database}` : "Connecting…"}</span>;
}

/** Header select for the built-in clusters (the Davanagere hybrid cluster is the default). */
function ClusterSwitcher() {
  const { clusterId, setCluster } = useWorkspace();
  return (
    <label className="flex items-center gap-2">
      <span className="label-mono text-muted">Cluster</span>
      <select
        value={clusterId}
        onChange={(e) => setCluster(e.target.value)}
        className="rounded-sm border border-hair bg-surface-2 px-2 py-1 text-sm text-main"
        data-testid="cluster-switcher"
      >
        {CLUSTER_OPTIONS.map((o) => (
          <option key={o.id} value={o.id}>
            {o.label}
          </option>
        ))}
      </select>
    </label>
  );
}

/** Provenance banner: always visible, worded per cluster kind (the hybrid cluster's notice comes from the API). */
function ProvenanceBanner() {
  const cluster = useCluster();
  const c = cluster.data;
  if (!c) return null;
  const [title, text] =
    c.cluster_kind === "software_test_benchmark"
      ? ["Software-test benchmark", "CALC-01 software-test values in a local frame — not field data, not advice."]
      : c.cluster_kind === "cited_prior_hybrid"
        ? ["Cited regional priors · hypothetical layout", c.notice ?? ""]
        : [null, c.notice ?? ""];
  if (!title && !text) return null;
  return (
    <div className="hatched border-b border-hair px-4 py-1.5 text-center" data-testid="provenance-banner">
      {title ? <span className="label-mono text-warning">{title}</span> : null}
      <span className="ml-2 text-xs text-muted">{text}</span>
    </div>
  );
}

export function AppShell() {
  const cluster = useCluster();
  const { theme, toggleTheme, forgetRuns } = useWorkspace();
  const location = useLocation();
  const qc = useQueryClient();
  // If the session falls back to the offline snapshot, live run IDs are meaningless there: forget them and refetch.
  useEffect(
    () =>
      subscribeDataMode(() => {
        forgetRuns();
        void qc.resetQueries();
      }),
    [forgetRuns, qc],
  );
  return (
    <div className="flex min-h-full flex-col bg-app">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:bg-surface-1 focus:p-2">
        Skip to content
      </a>
      <header className="flex h-14 items-center justify-between gap-4 border-b border-hair bg-surface-1 px-4">
        <div className="flex items-center gap-4">
          <NavLink to="/" className="font-display text-2xl leading-none tracking-tight text-main" aria-label="KUAN home">
            KUAN
          </NavLink>
          <span className="hidden text-sm text-muted md:inline">{cluster.data?.name ?? "Loading cluster…"}</span>
        </div>
        <div className="flex items-center gap-4">
          <ClusterSwitcher />
          <ServiceStatus />
          <button type="button" onClick={toggleTheme} className="label-mono rounded-sm border border-hair px-2 py-1 text-muted hover:text-main" aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}>
            {theme === "dark" ? "Light" : "Dark"} theme
          </button>
        </div>
      </header>
      <ProvenanceBanner />
      <div className="flex min-h-0 flex-1 flex-col md:flex-row">
        <nav aria-label="Workspace" className="border-b border-hair bg-surface-1 md:w-56 md:shrink-0 md:border-b-0 md:border-r">
          <ul className="flex gap-1 overflow-x-auto p-2 md:flex-col md:gap-4 md:p-4">
            {NAV.map((g) => (
              <li key={g.group} className="flex gap-1 md:block">
                <p className="label-mono hidden px-2 pb-1 text-muted md:block">{g.group}</p>
                <ul className="flex gap-1 md:flex-col">
                  {g.items.map((it) => (
                    <li key={it.to}>
                      <NavLink
                        to={it.to}
                        className={({ isActive }) =>
                          `block whitespace-nowrap rounded-sm px-2 py-1.5 text-sm ${isActive ? "bg-surface-2 text-main" : "text-muted hover:text-main"}`
                        }
                      >
                        {it.label}
                      </NavLink>
                    </li>
                  ))}
                </ul>
              </li>
            ))}
          </ul>
          <p className="hidden px-6 pb-4 text-xs text-muted md:block">
            Spatial uncertainty maps, multi-period planning and decision records are Phase 2–3 and hidden until implemented.
          </p>
        </nav>
        <main id="main" key={location.pathname} className="min-w-0 flex-1 p-4 md:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
