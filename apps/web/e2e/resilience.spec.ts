import { expect, test, type Page } from "@playwright/test";

// M1 acceptance: ENTER KUAN by Enter and Space, a route-level Retry that recovers a failed chunk without a reload, and an
// isolated landing 3D boundary. Chunk failures are simulated by aborting the module request in the Vite dev server.

const ROUTER_ERROR = /Unexpected Application Error/;

/** Count WebGL contexts created and lost on the page (as in hero.spec.ts). */
async function countWebGL(page: Page) {
  await page.addInitScript(() => {
    const w = window as unknown as { __gl: { created: number; lost: number } };
    w.__gl = { created: 0, lost: 0 };
    const orig = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, type: string, ...rest: unknown[]) {
      const ctx = (orig as (...a: unknown[]) => RenderingContext | null).call(this, type, ...rest);
      if (ctx && /webgl/.test(type) && !this.dataset.counted) {
        this.dataset.counted = "1";
        w.__gl.created += 1;
        this.addEventListener("webglcontextlost", () => (w.__gl.lost += 1));
      }
      return ctx;
    } as typeof orig;
  });
  return () => page.evaluate(() => (window as unknown as { __gl: { created: number; lost: number } }).__gl);
}

test.describe("ENTER KUAN keyboard activation", () => {
  test.setTimeout(150_000);

  for (const key of ["Enter", "Space"] as const) {
    test(`${key} on the focused CTA runs the ENTER flow, releases the hero WebGL context and lands on /app/overview`, async ({ page }) => {
      const gl = await countWebGL(page);
      await page.goto("/?quality=low");
      await expect(page.locator("[role=application]")).toHaveAttribute("data-ready", "1", { timeout: 120_000 });
      const cta = page.getByRole("link", { name: "Enter KUAN" });
      for (let i = 0; i < 20 && !(await cta.evaluate((el) => el === document.activeElement)); i++) await page.keyboard.press("Tab");
      await expect(cta).toBeFocused();
      expect(await cta.evaluate((el) => el.matches(":focus-visible"))).toBe(true);
      expect((await gl()).created - (await gl()).lost).toBe(1); // the live hero context
      await page.keyboard.press(key);
      expect(await page.evaluate(() => window.scrollY)).toBe(0); // Space does not scroll the page
      await page.waitForURL("**/app/overview", { timeout: 20_000 });
      await expect(page.getByText("Wells, pumps and demand")).toBeVisible({ timeout: 30_000 });
      await expect(page.locator("canvas")).toHaveCount(0);
      await expect.poll(async () => (await gl()).created - (await gl()).lost).toBe(0); // hero context released
      expect(await page.evaluate(() => history.length)).toBe(3); // exactly one navigation
    });
  }
});

test.describe("chunk-load resilience", () => {
  test.setTimeout(150_000);

  test("a failed /app/overview chunk shows the KUAN Retry state, and Retry recovers without a page reload", async ({ page }) => {
    let blocked = 0;
    await page.route("**/src/routes/Overview.tsx*", (r) => {
      blocked += 1;
      return r.abort();
    });
    await page.goto("/app/overview");
    await expect(page.getByText("This screen could not be loaded")).toBeVisible({ timeout: 30_000 });
    await expect(page.getByText(ROUTER_ERROR)).toHaveCount(0);
    await expect(page.getByRole("navigation").first()).toBeVisible(); // the app shell stays usable
    expect(blocked).toBeGreaterThan(0);
    await page.evaluate(() => ((window as unknown as { __marker: string }).__marker = "same-document"));
    await page.unroute("**/src/routes/Overview.tsx*");
    await page.getByRole("button", { name: "Retry" }).click();
    await expect(page.getByText("Wells, pumps and demand")).toBeVisible({ timeout: 30_000 });
    expect(await page.evaluate(() => (window as unknown as { __marker?: string }).__marker)).toBe("same-document"); // no reload
  });

  test("a failed landing 3D chunk falls back to the static cutaway; headline, copy and ENTER KUAN keep working", async ({ page }) => {
    await page.route("**/src/features/landing/HeroScene.tsx*", (r) => r.abort());
    await page.goto("/");
    const scene = page.locator("[role=application]");
    await expect(scene).toHaveAttribute("data-fallback", "failed", { timeout: 30_000 });
    await expect(scene).toHaveAttribute("data-webgl", "0");
    await expect(scene.locator("svg").first()).toBeVisible(); // static cutaway
    await expect(page.locator("canvas")).toHaveCount(0);
    await expect(page.getByText(ROUTER_ERROR)).toHaveCount(0);
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("Understand the aquifer.Plan with evidence.");
    await expect(page.getByText(/KUAN turns uncertain well-to-well interference/)).toBeVisible();
    await page.getByRole("link", { name: "Enter KUAN" }).click();
    await page.waitForURL("**/app/overview", { timeout: 20_000 });
    await expect(page.getByText("Wells, pumps and demand")).toBeVisible({ timeout: 30_000 });
  });
});

test("og:image resolves to the local poster", async ({ page, request }) => {
  await page.goto("/");
  const href = await page.locator('meta[property="og:image"]').getAttribute("content");
  expect(href).toBe("/og-poster.svg");
  const res = await request.get(href!);
  expect(res.status()).toBe(200);
  expect(res.headers()["content-type"]).toContain("image/svg+xml");
  const body = await res.text();
  expect(body).toContain('viewBox="0 0 1200 630"');
  expect(body).not.toMatch(/(?:href|src)=["']https?:|@import|url\(\s*["']?https?:/); // no remote fonts or images
});
