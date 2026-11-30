import { describe, expect, it } from "vitest";

import { CIVIDIS, DIVERGING, sample } from "./colors";

const luminance = ([r, g, b]: number[]) => 0.2126 * r! + 0.7152 * g! + 0.0722 * b!;

describe("scientific colour maps", () => {
  it("cividis is monotonic in luminance (sequential map for drawdown)", () => {
    const values = Array.from({ length: 21 }, (_, i) => luminance(sample(CIVIDIS, i / 20)));
    for (let i = 1; i < values.length; i++) expect(values[i]!).toBeGreaterThan(values[i - 1]!);
  });
  it("diverging map is neutral at its centre and clamps outside [0, 1]", () => {
    const mid = sample(DIVERGING, 0.5);
    expect(Math.abs(mid[0] - mid[1])).toBeLessThan(0.05);
    expect(sample(DIVERGING, -3)).toEqual(sample(DIVERGING, 0));
    expect(sample(DIVERGING, 9)).toEqual(sample(DIVERGING, 1));
  });
});
