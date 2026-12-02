import { expect, type Page } from "@playwright/test";

export const BENCHMARK = "clu_calc01_benchmark";
export const HYBRID = "davanagere-hybrid-01";
export const HYBRID_BANNER =
  "Regional hydrogeological priors cited from CGWB/NAQUIM Davanagere reports, applied to a hypothetical 500 m farm layout; not calibrated to any well.";

/** Select a built-in cluster with the header switcher (the choice persists for the tab's session). */
export async function selectCluster(page: Page, id: string): Promise<void> {
  if (!page.url().includes("/app/")) await page.goto("/app/overview");
  await page.getByTestId("cluster-switcher").selectOption(id);
  const banner = page.getByTestId("provenance-banner");
  await expect(banner).toContainText(id === BENCHMARK ? "Software-test benchmark" : "Cited regional priors · hypothetical layout", { timeout: 30_000 });
}
