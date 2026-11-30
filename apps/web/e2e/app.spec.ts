import { expect, test } from "@playwright/test";

// Application resilience: error and loading states, recovery, deep-link refresh (docs/APPLICATION_UX_SPECIFICATION.md).

test("an API failure shows an error state with Retry, and the screen recovers when the API is back", async ({ page }) => {
  let fail = true;
  await page.route("**/api/v1/clusters/**", (route) => (fail ? route.fulfill({ status: 503, contentType: "application/problem+json", body: JSON.stringify({ type: "/api/v1/problems/unavailable", title: "Service unavailable", status: 503, detail: "API down for the test" }) }) : route.continue()));
  await page.goto("/app/overview");
  await expect(page.getByText("Something went wrong")).toBeVisible({ timeout: 20_000 });
  await expect(page.getByText("/api/v1/problems/unavailable")).toBeVisible();
  fail = false;
  await page.getByRole("button", { name: "Retry" }).click();
  await expect(page.getByText("Wells, pumps and demand")).toBeVisible({ timeout: 20_000 });
});

test("refreshing deep links renders each screen (SPA fallback and client routing)", async ({ page }) => {
  for (const [path, text] of [
    ["/app/overview", "Wells, pumps and demand"],
    ["/app/scenarios", "Data-quality report"],
    ["/app/optimization", "Weekly allocation —"],
  ] as const) {
    await page.goto(path);
    await page.reload();
    await expect(page.getByText(text).first()).toBeVisible({ timeout: 30_000 });
  }
  await page.goto("/app/does-not-exist");
  await expect(page.getByRole("heading", { name: "Page not found" })).toBeVisible();
});
