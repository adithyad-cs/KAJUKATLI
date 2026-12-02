import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

import { BENCHMARK, HYBRID_BANNER, selectCluster } from "./clusters";

// J1 — the competition demo journey (docs/VALIDATION_AND_TEST_STRATEGY.md §7) on the live engine.
test("J1: landing → ENTER KUAN → plans → compare (9 vs 0) → Aquifer 3D difference with consistent fields", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await expect(page.getByText(/FIG\. 01 — (CALC-01 software-test benchmark cluster|Static cutaway)/)).toBeVisible();
  await page.getByRole("link", { name: "Enter KUAN" }).click();
  await page.waitForURL("**/app/overview");
  await expect(page.locator("canvas")).toHaveCount(0); // hero WebGL context disposed (AT-LP-08)
  await expect(page.getByTestId("provenance-banner")).toContainText(HYBRID_BANNER); // AT-UX-04: default cluster, provenance shown
  await selectCluster(page, BENCHMARK); // the CALC-01 golden journey runs on the software-test benchmark
  await page.getByRole("button", { name: "Run deterministic and robust plans" }).click();
  await page.waitForURL("**/app/compare");
  const table = page.locator("table").first();
  await expect(table).toContainText("100.00");
  await expect(table).toContainText("73.59");
  await expect(table).toContainText("26.41");
  const violations = page.getByRole("row", { name: /Documented scenarios exceeding a limit/ });
  await expect(violations).toContainText("9 of 18");
  await expect(violations).toContainText("0 of 18");
  await expect(violations).toContainText("in-sample");
  await page.getByRole("button", { name: "Open the difference in Aquifer 3D" }).click();
  await page.waitForURL("**/app/aquifer**");
  await expect(page.getByText(/field = optimizer at receptors · max error/i)).toBeVisible({ timeout: 60_000 });
  await page.getByLabel("Difference A − B").check();
  await expect(page.getByText("Drawdown difference A − B")).toBeVisible();
  expect(errors).toEqual([]);
});

test("Infeasible week is reported, never relaxed (J7 / AT-UX-05)", async ({ page, request }) => {
  await request.post("/api/v1/clusters/demo");
  const ps = await (await request.post("/api/v1/clusters/clu_calc01_benchmark/planning-scenarios", { data: { name: "e2e infeasible", overrides: { baseline_drawdown_m: { rcp_R1: 0.6 } } } })).json();
  await request.post(`/api/v1/planning-scenarios/${ps.planning_scenario_id}/validate`);
  const run = await (await request.post("/api/v1/optimization-runs", { data: { planning_scenario_id: ps.planning_scenario_id, formulation: "scn" } })).json();
  expect(run.solver_status).toBe("infeasible");
  expect(run.schedule).toEqual([]);
  await page.goto("/app/overview");
  expect(run.diagnostic.exportable).toBe(false);
});

for (const path of ["/", "/app/overview", "/app/scenarios", "/app/optimization", "/app/compare", "/app/aquifer"]) {
  test(`axe: no critical or serious violations on ${path} (AT-UX-08, AT-LP-11)`, async ({ page }) => {
    await page.goto(path);
    await page.waitForLoadState("networkidle");
    await page.waitForTimeout(1500);
    const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
    const bad = results.violations.filter((v) => v.impact === "critical" || v.impact === "serious");
    expect(bad.map((v) => `${v.id}: ${v.nodes.length} node(s) — ${v.nodes[0]?.target.join(" ")}`)).toEqual([]);
  });
}
