import { expect, test, type Page } from "@playwright/test";

import { BENCHMARK, HYBRID, HYBRID_BANNER, selectCluster } from "./clusters";

// The Davanagere hybrid scenario cluster (default): cited regional priors on a hypothetical layout. Numbers are not
// hard-coded here: the assertions check provenance, structure and the engine's own consistency checks.
const ROUTES = ["/app/overview", "/app/scenarios", "/app/optimization", "/app/compare", "/app/aquifer", "/app/evidence"];

async function noLegacyLabel(page: Page) {
  const html = await page.content();
  expect(html.match(/synthetic/gi) ?? []).toEqual([]);
}

test("the Davanagere hybrid cluster is the default, with the exact provenance banner and cited priors", async ({ page }) => {
  await page.goto("/app/overview");
  await expect(page.getByTestId("cluster-switcher")).toHaveValue(HYBRID);
  await expect(page.getByTestId("provenance-banner")).toContainText(HYBRID_BANNER, { timeout: 30_000 });
  const labels = page.getByTestId("provenance-labels");
  await expect(labels).toContainText("Cited regional prior · CGWB/NAQUIM");
  await expect(labels).toContainText("Hypothetical layout");
  await expect(labels).toContainText("Derived");
  const priors = page.getByRole("region", { name: "Cited regional priors" });
  await expect(priors).toContainText("85.65 %");
  await expect(priors).toContainText("91 %");
  await expect(priors).toContainText("171");
  await expect(page.getByRole("region", { name: "Hypothetical layout" })).toContainText("Arecanut");
  await expect(page.getByText(/EPSG:32643/).first()).toBeVisible();
  await noLegacyLabel(page);
});

test("live plans on the hybrid cluster: P-SCN holds every documented scenario, P-DET does not; 3D fields agree with the optimizer", async ({ page }) => {
  await page.goto("/app/overview");
  await expect(page.getByTestId("provenance-banner")).toContainText(HYBRID_BANNER, { timeout: 30_000 });
  await page.getByRole("button", { name: "Run deterministic and robust plans" }).click();
  await page.waitForURL("**/app/compare");
  const violations = page.getByRole("row", { name: /Documented scenarios exceeding a limit/ });
  await expect(violations).toContainText("0 of 18", { timeout: 60_000 });
  await expect(violations).toContainText(/[1-9]\d* of 18/);
  await expect(violations).toContainText("in-sample");
  await page.getByRole("button", { name: "Open the difference in Aquifer 3D" }).click();
  await page.waitForURL("**/app/aquifer**");
  await expect(page.getByText(/field = optimizer at receptors · max error/i)).toBeVisible({ timeout: 60_000 });
  await expect(page.getByText("Cited priors · hypothetical layout").first()).toBeVisible();
  await expect(page.locator("canvas")).toHaveCount(1); // one WebGL context
});

test("Evidence on the hybrid cluster: hypothetical logs, the N < 30 gate and the documented pumping test in the EVSI ranking", async ({ page }) => {
  await page.goto("/app/evidence");
  const gate = page.getByTestId("interpolation-gate");
  await expect(gate).toContainText("interpolation blocked", { timeout: 30_000 });
  await expect(gate).toContainText("5 of 30 needed");
  const logs = page.getByTestId("borehole-log");
  await expect(logs).toHaveCount(5);
  await logs.first().locator("summary").click();
  await expect(logs.first().getByRole("region")).toContainText("hypothetical");
  await page.getByRole("button", { name: "Run the scenario-robust plan" }).click();
  const ranking = page.getByTestId("voi-ranking");
  await expect(ranking).toContainText("Recommended next measurement", { timeout: 60_000 });
  await expect(ranking).toContainText("pending hydrogeologist review");
  await expect(ranking.locator('tr[data-action="dvg_D1"]')).toBeVisible();
  await expect(page.locator("canvas")).toHaveCount(0);
});

test("the switcher keeps CALC-01 selectable, and no route of either cluster says 'synthetic'", async ({ page }) => {
  for (const cluster of [HYBRID, BENCHMARK]) {
    await selectCluster(page, cluster);
    for (const path of ROUTES) {
      await page.goto(path);
      await page.waitForLoadState("networkidle");
      await page.waitForTimeout(500);
      await noLegacyLabel(page);
    }
  }
  await page.goto("/app/overview");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("CALC-01 software-test benchmark");
  await page.goto("/");
  await noLegacyLabel(page);
});
