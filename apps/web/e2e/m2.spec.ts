import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

import { BENCHMARK, selectCluster } from "./clusters";

// M2 / Phase 3 journeys on the engine (live stack, or the offline snapshot via KUAN_E2E_BASE_URL):
// P-POLY against P-SCN / P-BOX, the N < 30 borehole gate, the EVSI "what to measure next" ranking, and offline guarantees.
const LOCAL = new Set(["127.0.0.1", "localhost"]);
const ROUTES = ["/", "/app/overview", "/app/scenarios", "/app/optimization", "/app/compare", "/app/aquifer", "/app/evidence"];

test("P-POLY preset: run, vertex verification, one-click comparison with P-SCN and P-BOX", async ({ page }) => {
  await selectCluster(page, BENCHMARK); // CALC-01 golden values
  await page.goto("/app/optimization");
  await page.getByText("Polyhedral-robust", { exact: true }).click();
  await expect(page.getByTestId("poly-preset")).toContainText("Pairwise coupling caps");
  await page.getByRole("button", { name: "Run polyhedral-robust plan" }).click();
  const verification = page.getByTestId("poly-verification");
  await expect(verification).toContainText(/0 of \d+ vertices exceed a protected limit/, { timeout: 60_000 });
  await expect(verification.getByText("verified")).toHaveCount(2);
  await expect(page.getByRole("region", { name: "Polyhedral-robust (LP duality)" })).toContainText("72.26");
  await page.getByRole("button", { name: "Run and compare with scenario- and box-robust" }).click();
  await page.waitForURL("**/app/compare?plans=scn,box,poly");
  const table = page.locator("table").first();
  await expect(table).toContainText("73.59", { timeout: 60_000 });
  await expect(table).toContainText("69.01");
  await expect(table).toContainText("72.26");
  await expect(page.getByRole("row", { name: /Worst case checked at every vertex/ })).toContainText(/0 of \d+ vertices exceed/);
  const violations = page.getByRole("row", { name: /Documented scenarios exceeding a limit/ });
  await expect(violations).toContainText("0 of 18");
  await expect(violations).toContainText("in-sample");
});

test("Evidence: software-test logs, the N < 30 gate and the EVSI ranking (no 3D on this screen)", async ({ page }) => {
  await selectCluster(page, BENCHMARK); // CALC-02 golden values
  await page.goto("/app/evidence");
  const gate = page.getByTestId("interpolation-gate");
  await expect(gate).toContainText("interpolation blocked", { timeout: 30_000 });
  await expect(gate).toContainText(/\d+ of 30 needed/);
  await expect(gate).toContainText("V-SD-01");
  await expect(page.getByText(/discrete structural scenarios/).first()).toBeVisible();
  const logs = page.getByTestId("borehole-log");
  expect(await logs.count()).toBeGreaterThanOrEqual(5);
  await logs.first().locator("summary").click();
  await expect(logs.first().getByRole("region")).toContainText("software test");
  await expect(logs.first().getByRole("region")).toContainText("SAP");
  await expect(page.locator("canvas")).toHaveCount(0); // single-WebGL-context discipline: none here

  await page.getByRole("button", { name: "Run the scenario-robust plan" }).click();
  const ranking = page.getByTestId("voi-ranking");
  await expect(ranking).toContainText("Recommended next measurement", { timeout: 60_000 });
  await expect(ranking).toContainText("pending hydrogeologist review");
  await expect(ranking.locator('tr[data-action="inv_A1"]')).toContainText("74.25");
  await expect(ranking.locator('tr[data-action="inv_A2"]')).toContainText("0.00");
  const ranks = await ranking.locator("tbody tr td:first-child").allInnerTexts();
  expect(ranks.slice(0, 3)).toEqual(["1", "2", "3"]);
});

test("0 third-party requests across every route", async ({ page }) => {
  const external: string[] = [];
  page.on("request", (r) => {
    const { hostname, protocol } = new URL(r.url());
    if (protocol.startsWith("http") && !LOCAL.has(hostname)) external.push(r.url());
  });
  for (const path of ROUTES) {
    await page.goto(path);
    await page.waitForLoadState("networkidle");
  }
  expect(external).toEqual([]);
});

test("axe: no critical or serious violations on /app/evidence", async ({ page }) => {
  await page.goto("/app/evidence");
  await page.waitForLoadState("networkidle");
  await expect(page.getByTestId("interpolation-gate")).toBeVisible({ timeout: 30_000 });
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  const bad = results.violations.filter((v) => v.impact === "critical" || v.impact === "serious");
  expect(bad.map((v) => `${v.id}: ${v.nodes.length} node(s) — ${v.nodes[0]?.target.join(" ")}`)).toEqual([]);
});
