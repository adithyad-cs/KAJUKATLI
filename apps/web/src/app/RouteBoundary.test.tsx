import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";

import { retryable } from "./retryableImport";
import { lazyScreen } from "./RouteBoundary";

function Ok() {
  return <p>Screen loaded</p>;
}

describe("lazyScreen (route error boundary with Retry)", () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("shows the KUAN Retry state for a failed chunk, and Retry loads the screen", async () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined); // React logs the caught error
    const factory = vi
      .fn()
      .mockRejectedValueOnce(new TypeError("Failed to fetch dynamically imported module: /src/routes/Ok.tsx"))
      .mockResolvedValueOnce({ default: Ok });
    const Screen = lazyScreen(retryable(factory as () => Promise<{ default: typeof Ok }>));
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );
    expect(await screen.findByText("This screen could not be loaded")).toBeTruthy();
    expect(screen.queryByText(/Unexpected Application Error/)).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(await screen.findByText("Screen loaded")).toBeTruthy();
    expect(factory).toHaveBeenCalledTimes(2);
  });

  it("catches runtime errors of a loaded screen and retries by re-mounting it", async () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    let broken = true;
    function Flaky() {
      if (broken) throw new Error("render failed");
      return <p>Recovered</p>;
    }
    const Screen = lazyScreen(retryable(() => Promise.resolve({ default: Flaky })));
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );
    expect(await screen.findByText("This screen stopped because of an error")).toBeTruthy();
    broken = false;
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(await screen.findByText("Recovered")).toBeTruthy();
  });
});
