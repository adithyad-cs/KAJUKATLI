import { cleanup, render } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AmbientBackground } from "./AmbientBackground";

const layer = (c: HTMLElement) => c.querySelector<HTMLElement>("[data-ambient]")!;

describe("AmbientBackground (landing experiment)", () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("shows only the local still, decorative and inert, when motion is not allowed", () => {
    const { container } = render(<AmbientBackground shape="wide" animated={false} start play fadeIn={false} />);
    const el = layer(container);
    expect(el.dataset.ambient).toBe("still");
    expect(el.getAttribute("aria-hidden")).toBe("true");
    expect(el.className).toContain("pointer-events-none");
    expect(el.className).toContain("-z-10");
    expect(container.querySelector("video")).toBeNull();
    expect(container.querySelector("img")?.getAttribute("src")).toMatch(/^\/media\/ambient\/kuan-ambient-aquifer-1080p\.webp$/);
  });

  it("does not load the video before it is due", () => {
    const { container } = render(<AmbientBackground shape="tall" animated start={false} play fadeIn={false} />);
    expect(container.querySelector("video")).toBeNull();
    expect(container.querySelector("img")?.getAttribute("src")).toContain("kuan-ambient-aquifer-portrait.webp");
  });

  it("plays a muted, looping, inline local video and releases it on unmount", () => {
    const play = vi.spyOn(HTMLMediaElement.prototype, "play");
    const load = vi.spyOn(HTMLMediaElement.prototype, "load");
    const { container, unmount } = render(<AmbientBackground shape="wide" animated start play fadeIn={false} />);
    const v = container.querySelector("video")!;
    expect(v).toBeTruthy();
    expect(v.muted && v.loop && v.playsInline).toBe(true);
    expect(v.getAttribute("aria-hidden")).toBe("true");
    expect(v.getAttribute("src")).toMatch(/^\/media\/ambient\/kuan-ambient-aquifer-1080p\.(webm|mp4)$/); // no third-party URL
    expect(v.poster).toContain("kuan-ambient-aquifer-1080p.webp");
    expect(play).toHaveBeenCalled();
    unmount();
    expect(v.hasAttribute("src")).toBe(false);
    expect(load).toHaveBeenCalled();
    expect(v.isConnected).toBe(false);
  });

  it("pauses with the hero (Pause motion, off-screen) and resumes", () => {
    const pause = vi.spyOn(HTMLMediaElement.prototype, "pause");
    const play = vi.spyOn(HTMLMediaElement.prototype, "play");
    const { rerender } = render(<AmbientBackground shape="wide" animated start play fadeIn={false} />);
    const plays = play.mock.calls.length;
    rerender(<AmbientBackground shape="wide" animated start play={false} fadeIn={false} />);
    expect(pause).toHaveBeenCalled();
    rerender(<AmbientBackground shape="wide" animated start play fadeIn={false} />);
    expect(play.mock.calls.length).toBeGreaterThan(plays);
  });
});
