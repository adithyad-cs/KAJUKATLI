// Number formatting per DESIGN_SYSTEM §3: thin no-break space before units, SI grouping, per-field precision.
const NNBSP = " ";

export function fmt(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "–";
  // a value that rounds to zero is shown as 0, never "-0.0" (for example an LP dual of -1e-12)
  const v = Math.abs(value) < 0.5 * 10 ** -digits ? 0 : value;
  return v.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

export function withUnit(value: number | null | undefined, unit: string, digits = 1): string {
  const v = fmt(value, digits);
  return v === "–" ? v : `${v}${NNBSP}${unit}`;
}

export const m3w = (v: number | null | undefined, digits = 1) => withUnit(v, "m³/week", digits);
export const metres = (v: number | null | undefined, digits = 2) => withUnit(v, "m", digits);
export const pct = (v: number | null | undefined, digits = 2) => withUnit(v, "%", digits);

export function shortId(id: string | null | undefined): string {
  if (!id) return "–";
  const [prefix, rest] = id.split("_", 2);
  return rest && rest.length > 10 ? `${prefix}_…${rest.slice(-6)}` : id;
}

export function scientific(value: number, digits = 2): string {
  if (value === 0) return "0";
  return value.toExponential(digits).replace("e", "×10^");
}

export const EVAL_LABEL: Record<string, string> = {
  in_sample: "in-sample",
  hold_out: "hold-out",
  overlap: "partly in-sample",
  stress: "out-of-set stress",
};

export const LIMITED_BY: Record<string, string> = {
  curtailed: "Fully curtailed",
  fairness_cap: "Fairness rule",
  capacity: "Pump capacity",
  full_demand: "Full demand met",
  drawdown_limit: "Protected limit",
};
