import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { DataClassBadge } from "./ui";

describe("data-class badges", () => {
  afterEach(cleanup);

  it("name every provenance class in words for screen readers and tooltips", () => {
    render(
      <>
        <DataClassBadge cls="cited_prior" />
        <DataClassBadge cls="hypothetical" />
        <DataClassBadge cls="derived" />
        <DataClassBadge cls="software_test" />
      </>,
    );
    expect(screen.getByTitle("Data class: cited regional prior").textContent).toBe("PRIOR (cited regional prior)");
    expect(screen.getByTitle("Data class: hypothetical layout").textContent).toBe("HYP (hypothetical layout)");
    expect(screen.getByTitle("Data class: derived").textContent).toBe("DER (derived)");
    expect(screen.getByTitle("Data class: software-test benchmark").textContent).toBe("TEST (software-test benchmark)");
  });

  it("marks values that are not field evidence in the warning tone", () => {
    render(
      <>
        <DataClassBadge cls="hypothetical" />
        <DataClassBadge cls="derived" />
      </>,
    );
    expect(screen.getByTitle("Data class: hypothetical layout").className).toContain("text-warning");
    expect(screen.getByTitle("Data class: derived").className).not.toContain("text-warning");
  });
});
