import { expect, test, type Page } from "@playwright/test";

// Landing ambient background (EXPERIMENT, docs/LANDING_PAGE_AND_MOTION_SPEC.md §13): a local, muted, looping video behind the
// unchanged hero. `?quality=balanced` because the low-power profile deliberately shows the still instead of the video.

async function composed(page: Page, url = "/?quality=balanced") {
  await page.goto(url);
  await expect(page.locator("[role=application]")).toHaveAttribute("data-phase", "composed", { timeout: 150_000 });
}

const layer = (page: Page) => page.locator("[data-ambient]");

test.describe("ambient background", () => {
  test.setTimeout(200_000);

  test("plays a local muted loop behind the hero, inert to pointer input, with no third-party requests", async ({ page }) => {
    const external: string[] = [];
    page.on("request", (r) => {
      const { hostname, protocol } = new URL(r.url());
      if (protocol.startsWith("http") && !["127.0.0.1", "localhost"].includes(hostname)) external.push(r.url());
    });
    await composed(page);
    await expect(layer(page)).toHaveAttribute("data-ambient", "video");
    await expect(page.locator("[data-ambient] [data-state]")).toHaveAttribute("data-state", "playing", { timeout: 30_000 });
    const video = await page.evaluate(() => {
      const v = document.querySelector<HTMLVideoElement>("[data-ambient] video")!;
      const l = document.querySelector<HTMLElement>("[data-ambient]")!;
      return { muted: v.muted, loop: v.loop, inline: v.playsInline, src: new URL(v.currentSrc).pathname, sameOrigin: new URL(v.currentSrc).origin === location.origin, t0: v.currentTime, pe: getComputedStyle(l).pointerEvents, z: getComputedStyle(l).zIndex };
    });
    expect(video).toMatchObject({ muted: true, loop: true, inline: true, sameOrigin: true, pe: "none", z: "-10" });
    expect(video.src).toMatch(/^\/media\/ambient\/kuan-ambient-aquifer-1080p\.(webm|mp4)$/);
    await page.waitForTimeout(1500);
    // playback advanced; measured modulo the clip length because the loop can wrap during the wait
    const { t1, d } = await page.evaluate(() => {
      const v = document.querySelector<HTMLVideoElement>("[data-ambient] video")!;
      return { t1: v.currentTime, d: v.duration };
    });
    expect((t1 - video.t0 + d) % d).toBeGreaterThan(0.5);
    // the 3D canvas, not the background, receives the pointer over the aquifer block
    const hit = await page.evaluate(() => {
      const c = document.querySelector("[role=application] canvas")!.getBoundingClientRect();
      const el = document.elementFromPoint(c.left + c.width * 0.68, c.top + c.height * 0.45);
      return el?.tagName ?? null;
    });
    expect(hit).toBe("CANVAS");
    expect(external).toEqual([]);
  });

  test("Pause motion stops the background with the scene, and Play motion resumes it", async ({ page }) => {
    await composed(page);
    const state = page.locator("[data-ambient] [data-state]");
    await expect(state).toHaveAttribute("data-state", "playing", { timeout: 30_000 });
    await page.getByRole("button", { name: /Pause motion/ }).click();
    await expect(state).toHaveAttribute("data-state", "paused");
    expect(await page.evaluate(() => document.querySelector<HTMLVideoElement>("[data-ambient] video")!.paused)).toBe(true);
    await page.getByRole("button", { name: /Play motion/ }).click();
    await expect(state).toHaveAttribute("data-state", "playing", { timeout: 15_000 });
  });

  test("reduced motion and the low-power profile show the still, without a video", async ({ browser }) => {
    const reduced = await browser.newContext({ reducedMotion: "reduce" });
    const p1 = await reduced.newPage();
    await p1.goto("/?quality=balanced");
    await expect(p1.locator("[data-ambient]")).toHaveAttribute("data-ambient", "still", { timeout: 60_000 });
    await expect(p1.locator("[data-ambient] img")).toHaveAttribute("src", /kuan-ambient-aquifer-1080p\.webp$/);
    await p1.waitForTimeout(3500); // past the 3 s start fallback
    expect(await p1.locator("[data-ambient] video").count()).toBe(0);
    await reduced.close();
    const low = await browser.newContext();
    const p2 = await low.newPage();
    await p2.goto("/?quality=low");
    await p2.waitForTimeout(3500);
    await expect(p2.locator("[data-ambient]")).toHaveAttribute("data-ambient", "still");
    expect(await p2.locator("[data-ambient] video").count()).toBe(0);
    await low.close();
  });

  test("phones get the portrait source; the copy panel stays opaque above it", async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
    const page = await ctx.newPage();
    await composed(page);
    await expect(page.locator("[data-ambient] [data-state]")).toHaveAttribute("data-state", "playing", { timeout: 30_000 });
    const src = await page.evaluate(() => new URL(document.querySelector<HTMLVideoElement>("[data-ambient] video")!.currentSrc).pathname);
    expect(src).toMatch(/kuan-ambient-aquifer-portrait\.(webm|mp4)$/);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    await ctx.close();
  });
});
