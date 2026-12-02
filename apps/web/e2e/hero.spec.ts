import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

// Landing hero: cinematic intro, cursor/touch/keyboard interaction, ENTER KUAN and fallbacks (docs/LANDING_PAGE_AND_MOTION_SPEC.md §11).
// `?quality=low` keeps software-rendered CI fast; the scene and its interactions are the same at every quality.

const DETAILS = /Details of the selected/;

/** Screen position of a 3D-anchored label (the frame loop writes it as a CSS translate). */
async function anchor(page: Page, startsWith: string) {
  const p = await page.evaluate((text) => {
    const el = [...document.querySelectorAll<HTMLElement>("[role=application] [aria-hidden=true] > div")].find((e) => e.textContent?.trim().startsWith(text));
    const m = el ? /translate3d\(([-\d.]+)px, ([-\d.]+)px/.exec(el.style.transform) : null;
    return m ? { x: Number(m[1]), y: Number(m[2]) } : null;
  }, startsWith);
  expect(p, `label ${startsWith}`).not.toBeNull();
  return p!;
}

async function composed(page: Page, url = "/?quality=low") {
  await page.goto(url);
  await expect(page.locator("[role=application]")).toHaveAttribute("data-phase", "composed", { timeout: 120_000 });
  await page.waitForTimeout(400);
}

test.describe("desktop", () => {
  test.setTimeout(180_000);

  test("the intro plays automatically through every scene and settles on the composed hero", async ({ page }) => {
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto("/?quality=low");
    const scene = page.locator("[role=application]");
    await expect(scene).toHaveAttribute("data-webgl", "1");
    const seen = new Set<string>();
    for (let i = 0; i < 1200 && !seen.has("composed"); i++) {
      seen.add((await scene.getAttribute("data-phase")) ?? "");
      await page.waitForTimeout(100);
    }
    expect([...seen]).toEqual(expect.arrayContaining(["reveal", "living", "wells", "composed"]));
    await expect(page.locator("canvas")).toHaveCount(1);
    await expect(page.getByText(/FIG\. 01 — CALC-01 software-test benchmark cluster, not a real site\./)).toBeVisible();
    await expect(page.getByRole("button", { name: /Pause motion/ })).toBeVisible(); // WCAG 2.2.2: looping motion can be paused
    expect(errors).toEqual([]);
  });

  test("cursor: layer hover, borewell selection and deselection, aquifer readout; drags orbit without selecting", async ({ page }) => {
    await composed(page);
    const tooltip = page.getByRole("tooltip");
    const panel = page.getByRole("region", { name: DETAILS });

    const fis = await anchor(page, "Fissured layer");
    await page.mouse.move(fis.x + 30, fis.y + 4, { steps: 4 });
    await expect(tooltip).toContainText("Fissured (fractured) layer");
    await expect(tooltip).toContainText(/m thick here/);

    const w4 = await anchor(page, "W4");
    await page.mouse.move(w4.x, w4.y + 8, { steps: 4 });
    await expect(tooltip).toContainText("W4 · borewell");
    await page.mouse.click(w4.x, w4.y + 8);
    await expect(panel).toContainText("Borewell W4");
    await expect(panel).toContainText("504.0 m³/week");
    await page.waitForTimeout(1500); // the camera re-frames the block beside the open panel
    const w3 = await anchor(page, "W3");
    await page.mouse.click(w3.x, w3.y + 8);
    await expect(panel).toContainText("Borewell W3");
    await page.getByRole("button", { name: /Close details/ }).click();
    await expect(panel).toHaveText("");

    const wt = await anchor(page, "Water table");
    await page.mouse.move(wt.x - 40, wt.y + 30, { steps: 4 });
    await expect(tooltip).toContainText("Aquifer · water table");
    await expect(tooltip).toContainText(/modelled drawdown \d+\.\d\d m/);
    await page.mouse.click(wt.x - 40, wt.y + 30);
    await expect(panel).toContainText("does not run a simulation");
    await page.keyboard.press("Escape");
    await expect(panel).toHaveText("");

    const before = await anchor(page, "W1");
    await page.mouse.move(1000, 640);
    await page.mouse.down();
    await page.mouse.move(820, 610, { steps: 12 });
    await page.mouse.up();
    await page.waitForTimeout(1200);
    const after = await anchor(page, "W1");
    expect(Math.hypot(after.x - before.x, after.y - before.y)).toBeGreaterThan(40);
    await expect(panel).toHaveText(""); // the drag selected nothing
  });

  test("axe: the composed hero with its legend, controls and an open details panel has no critical or serious violations", async ({ page }) => {
    await composed(page);
    await page.getByRole("button", { name: "W2" }).click();
    await expect(page.getByRole("region", { name: DETAILS })).toContainText("curtailed");
    const results = await new AxeBuilder({ page }).analyze();
    const serious = results.violations.filter((v) => v.impact === "critical" || v.impact === "serious");
    expect(serious.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([]);
  });

  test("wheel zooms the scene and hands scrolling back to the page at the full view", async ({ page }) => {
    await composed(page);
    await page.mouse.move(1000, 420);
    for (let i = 0; i < 4; i++) await page.mouse.wheel(0, -120);
    await page.waitForTimeout(600);
    expect(await page.evaluate(() => window.scrollY)).toBe(0);
    for (let i = 0; i < 16; i++) {
      await page.mouse.wheel(0, 120);
      await page.waitForTimeout(60);
    }
    await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(0);
  });

  test("keyboard: the legend inspects every object; arrow keys orbit the focused scene; Escape closes", async ({ page }) => {
    await composed(page);
    await page.getByRole("button", { name: "Saprolite" }).focus();
    await page.keyboard.press("Enter");
    const panel = page.getByRole("region", { name: DETAILS });
    await expect(panel).toContainText("Weathered zone (saprolite)");
    await expect(panel).toContainText("Conceptual");
    await page.keyboard.press("Escape");
    await expect(panel).toHaveText("");
    await page.locator("[role=application]").focus();
    const before = await anchor(page, "W1");
    for (let i = 0; i < 3; i++) await page.keyboard.press("ArrowRight");
    await page.waitForTimeout(1200);
    const after = await anchor(page, "W1");
    expect(Math.hypot(after.x - before.x, after.y - before.y)).toBeGreaterThan(30);
  });

  test("ENTER KUAN dives into the aquifer, ignores repeat clicks and lands on /app/overview with the hero context released", async ({ page }) => {
    await composed(page);
    const cta = page.getByRole("link", { name: "Enter KUAN" });
    await cta.click();
    await cta.click({ force: true, timeout: 500 }).catch(() => undefined);
    await page.waitForURL("**/app/overview", { timeout: 20_000 });
    await expect(page.locator("canvas")).toHaveCount(0);
    await expect(page.getByText("Wells, pumps and demand")).toBeVisible({ timeout: 30_000 });
    expect(await page.evaluate(() => history.length)).toBe(3); // one navigation: about:blank → / → /app/overview
    await page.goBack();
    await expect(page.locator("[role=application]")).toHaveAttribute("data-phase", "composed"); // returning visitors skip the intro
  });

  test("one WebGL context at a time across in-app landing ↔ workspace round trips (hero and VTK.js released)", async ({ page }) => {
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
    const gl = () => page.evaluate(() => (window as unknown as { __gl: { created: number; lost: number } }).__gl);
    await page.goto("/?quality=low");
    for (let round = 0; round < 3; round++) {
      await expect(page.locator("[role=application]")).toHaveAttribute("data-ready", "1", { timeout: 120_000 });
      await expect(page.locator("canvas")).toHaveCount(1, { timeout: 20_000 }); // software WebGL can be slow to re-mount
      await page.getByRole("link", { name: "Enter KUAN" }).click();
      await page.waitForURL("**/app/overview", { timeout: 20_000 });
      await expect(page.locator("canvas")).toHaveCount(0);
      if (round === 1) {
        await page.getByRole("button", { name: "Run deterministic and robust plans" }).click();
        await page.waitForURL("**/app/compare");
        await page.getByRole("button", { name: "Open the difference in Aquifer 3D" }).click();
        await page.waitForURL("**/app/aquifer**");
        await expect(page.locator("canvas")).toHaveCount(1, { timeout: 90_000 }); // VTK.js workspace
        await page.goBack(); // compare
        await expect(page.locator("canvas")).toHaveCount(0);
        await page.goBack(); // overview
      }
      await page.goBack();
    }
    await expect(page.locator("[role=application]")).toHaveAttribute("data-ready", "1", { timeout: 120_000 });
    await expect(page.locator("canvas")).toHaveCount(1, { timeout: 20_000 });
    const counts = await gl();
    // Includes the capability probes and React StrictMode's development double-mounts. Every context except the live
    // hero (hero mounts, probes, the VTK.js workspace) must have been released.
    expect(counts.created).toBeGreaterThanOrEqual(5);
    expect(counts.created - counts.lost).toBe(1);
  });
});

test.describe("reduced motion", () => {
  test.setTimeout(120_000);
  test("no intro animation, motion paused, short crossfade into the workspace", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/?quality=low");
    const scene = page.locator("[role=application]");
    await expect(scene).toHaveAttribute("data-ready", "1", { timeout: 120_000 });
    await expect(scene).toHaveAttribute("data-phase", "composed");
    await expect(page.getByRole("button", { name: /Play motion/ })).toBeVisible();
    await page.getByRole("link", { name: "Enter KUAN" }).click();
    await page.waitForURL("**/app/overview", { timeout: 10_000 });
  });
});

test.describe("WebGL unavailable", () => {
  test("static cutaway, the legend still inspects objects, ENTER KUAN still works", async ({ page }) => {
    await page.addInitScript(() => {
      const orig = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, type: string, ...rest: unknown[]) {
        return /webgl/.test(type) ? null : (orig as (...a: unknown[]) => RenderingContext | null).call(this, type, ...rest);
      } as typeof orig;
    });
    await page.goto("/");
    await expect(page.getByRole("img", { name: /Static cutaway of the CALC-01 software-test benchmark cluster/ })).toBeVisible();
    await expect(page.locator("canvas")).toHaveCount(0);
    await page.getByRole("button", { name: "W4" }).click();
    await expect(page.getByRole("region", { name: DETAILS })).toContainText("Borewell W4");
    await page.getByRole("link", { name: "Enter KUAN" }).click();
    await page.waitForURL("**/app/overview");
  });
});

test.describe("phone (touch)", () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
  test.setTimeout(180_000);
  test("tap inspects, horizontal swipe orbits, vertical swipe scrolls the page; no horizontal overflow", async ({ page }) => {
    await composed(page);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
    await expect(page.getByRole("link", { name: "Enter KUAN" })).toBeInViewport();
    const w4 = await anchor(page, "W4");
    await page.touchscreen.tap(w4.x, w4.y + 6);
    await expect(page.getByRole("region", { name: DETAILS })).toContainText("Borewell W4");
    await page.getByRole("button", { name: /Close details/ }).tap();
    const cdp = await page.context().newCDPSession(page);
    const swipe = async (x0: number, y0: number, x1: number, y1: number) => {
      await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x: x0, y: y0 }] });
      for (let i = 1; i <= 10; i++)
        await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x: x0 + ((x1 - x0) * i) / 10, y: y0 + ((y1 - y0) * i) / 10 }] });
      await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
    };
    const before = await anchor(page, "W1");
    await swipe(300, 250, 120, 255);
    await page.waitForTimeout(1000);
    const after = await anchor(page, "W1");
    expect(Math.hypot(after.x - before.x, after.y - before.y)).toBeGreaterThan(20);
    await swipe(200, 300, 205, 80);
    await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(0);
  });
});
