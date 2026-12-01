import { describe, expect, it } from "vitest";

import { fmt, m3w, metres, pct, shortId, withUnit } from "./format";

describe("number formatting (DESIGN_SYSTEM §3)", () => {
  it("uses grouping, fixed precision and a thin no-break space before units", () => {
    expect(fmt(2270.588, 1)).toBe("2,270.6");
    expect(withUnit(0.45, "m", 2)).toBe("0.45 m");
    expect(m3w(541.2)).toBe("541.2 m³/week");
    expect(metres(0.5)).toBe("0.50 m");
    expect(pct(73.5882)).toBe("73.59 %");
  });
  it("never shows a negative zero", () => {
    expect(fmt(-1e-12, 1)).toBe("0.0");
    expect(fmt(-0.04, 1)).toBe("0.0");
    expect(fmt(-0.06, 1)).toBe("-0.1");
  });
  it("never invents a value for missing data", () => {
    expect(fmt(null)).toBe("–");
    expect(fmt(Number.NaN)).toBe("–");
    expect(withUnit(undefined, "m")).toBe("–");
  });
  it("shortens long IDs but keeps their type prefix", () => {
    expect(shortId("run_01M8N5WPJFEM7FC9H4AZH0ZAHW")).toBe("run_…H0ZAHW");
    expect(shortId("psc_demo_week")).toBe("psc_demo_week");
  });
});
