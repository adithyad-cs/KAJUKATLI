import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";

import Landing from "./Landing";

class IO {
  observe() {}
  disconnect() {}
}

function renderLanding() {
  vi.stubGlobal("IntersectionObserver", IO);
  const router = createMemoryRouter([{ path: "/", element: <Landing /> }]);
  render(
    <QueryClientProvider client={new QueryClient()}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
}

describe("Landing (AT-LP-02, AT-LP-03, AT-LP-06)", () => {
  afterEach(cleanup);

  it("shows the copy deck, ENTER KUAN as a real link, and the static fallback without WebGL", () => {
    renderLanding();
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Understand the aquifer.Plan with evidence.");
    expect(screen.getByText("KUAN — Integrated Aquifer Intelligence")).toBeTruthy();
    const cta = screen.getByRole("link", { name: "Enter KUAN" });
    expect(cta.getAttribute("href")).toBe("/app/overview");
    expect(screen.getByRole("link", { name: "Explore the method →" }).getAttribute("href")).toBe("#method");
    // jsdom has no WebGL: the static cutaway and its caption replace the 3D scene
    expect(screen.getByRole("img", { name: /Static cutaway of the CALC-01 software-test benchmark cluster/ })).toBeTruthy();
    expect(screen.getByText(/3D unavailable on this device\)\. Not a real site; layering conceptual\./)).toBeTruthy();
    expect(screen.getByText(/What KUAN will not claim/)).toBeTruthy();
  });

  it("lets keyboard and touch users inspect every object without the 3D scene (engine values, labelled software-test)", () => {
    renderLanding();
    const legend = screen.getByRole("navigation", { name: "Inspect the cutaway" });
    expect(legend.querySelectorAll("button")).toHaveLength(13); // 5 layers + water table + 5 wells + 2 receptors
    fireEvent.click(screen.getByRole("button", { name: "W2" }));
    const panel = screen.getByRole("region", { name: /Details of the selected/ });
    expect(panel.textContent).toContain("Borewell W2");
    expect(panel.textContent).toContain("Software test");
    expect(panel.textContent).toContain("0.0 m³/week — curtailed to protect receptors");
    expect(panel.textContent).toContain("541.2 m³/week"); // deterministic plan, for comparison
    fireEvent.click(screen.getByRole("button", { name: "R2" }));
    expect(panel.textContent).toContain("Protected receptor R2");
    expect(panel.textContent).toContain("0.450 m");
    expect(panel.textContent).toContain("binding");
    fireEvent.keyDown(document, { key: "Escape" });
    expect(panel.textContent).toBe("");
  });
});
