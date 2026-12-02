// Design-system components (docs/DESIGN_SYSTEM.md §6). Tokens only; colour is never the sole carrier of meaning.
import type { ButtonHTMLAttributes, ReactNode } from "react";

import { ApiError, SnapshotReadOnlyError } from "../lib/api";
import type { DataClass, SolverStatus } from "../lib/types";

type Variant = "primary" | "secondary" | "ghost" | "danger";

export function Button({
  variant = "secondary",
  size = "md",
  loading = false,
  className = "",
  children,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; size?: "sm" | "md" | "lg"; loading?: boolean }) {
  const base =
    "inline-flex items-center justify-center gap-2 rounded-sm font-medium transition-colors duration-[80ms] disabled:cursor-not-allowed disabled:opacity-50";
  const sizes = { sm: "h-8 px-3 text-sm", md: "h-10 px-4 text-sm", lg: "h-12 px-6 text-base" }[size];
  const variants = {
    primary: "bg-accent hover:brightness-110",
    secondary: "border border-hair text-main hover:bg-surface-2",
    ghost: "text-muted hover:text-main hover:bg-surface-2",
    danger: "border border-danger text-danger hover:bg-surface-2",
  }[variant];
  return (
    <button className={`${base} ${sizes} ${variants} ${className}`} aria-busy={loading || undefined} {...rest}>
      {loading ? <span aria-hidden className="inline-block size-3 animate-spin rounded-full border-2 border-current border-t-transparent" /> : null}
      {children}
    </button>
  );
}

const CLASS_CODES: Record<DataClass, string> = {
  measured: "M",
  interpreted: "I",
  modelled: "MOD",
  simulated: "SIM",
  conceptual: "C",
  cited_prior: "PRIOR",
  hypothetical: "HYP",
  derived: "DER",
  software_test: "TEST",
};

/** Plain-language names of the data classes (shown in titles, screen-reader text and legends). */
export const CLASS_NAMES: Record<DataClass, string> = {
  measured: "measured",
  interpreted: "interpreted",
  modelled: "modelled",
  simulated: "simulated",
  conceptual: "conceptual",
  cited_prior: "cited regional prior",
  hypothetical: "hypothetical layout",
  derived: "derived",
  software_test: "software-test benchmark",
};

/** Classes that are not field evidence and are marked in the warning tone. */
const NOT_FIELD: DataClass[] = ["software_test", "hypothetical"];

export function DataClassBadge({ cls }: { cls: DataClass }) {
  return (
    <span
      className={`label-mono inline-flex items-center gap-1 rounded-xs border px-1.5 py-0.5 ${NOT_FIELD.includes(cls) ? "border-warning text-warning" : "border-hair text-muted"}`}
      title={`Data class: ${CLASS_NAMES[cls] ?? cls}`}
    >
      {CLASS_CODES[cls] ?? cls}
      <span className="sr-only"> ({CLASS_NAMES[cls] ?? cls})</span>
    </span>
  );
}

const STATUS_TONE: Partial<Record<SolverStatus | "binding" | "within" | "violated" | "unchecked", string>> = {
  optimal: "border-accent text-accent",
  feasible: "border-accent text-accent",
  within: "border-accent text-accent",
  binding: "border-warning text-warning",
  infeasible: "border-danger text-danger",
  violated: "border-danger text-danger",
  unbounded: "border-danger text-danger",
  error: "border-danger text-danger",
  numerical_issue: "border-danger text-danger",
  time_limit: "border-warning text-warning",
  not_assessable: "border-warning text-warning",
  unchecked: "border-warning text-warning",
};
const STATUS_ICON: Record<string, string> = { optimal: "✓", within: "✓", feasible: "✓", binding: "◐", violated: "✕", infeasible: "✕", unchecked: "?" };

export function StatusChip({ status, label }: { status: string; label?: string }) {
  return (
    <span className={`label-mono inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 ${STATUS_TONE[status as SolverStatus] ?? "border-hair text-muted"}`}>
      <span aria-hidden>{STATUS_ICON[status] ?? "•"}</span>
      {label ?? status.replace(/_/g, " ")}
    </span>
  );
}

export function Callout({ tone = "info", title, children }: { tone?: "info" | "warning" | "danger" | "provenance"; title?: string; children: ReactNode }) {
  const border = { info: "border-accent", warning: "border-warning", danger: "border-danger", provenance: "border-warning" }[tone];
  return (
    <div role={tone === "danger" ? "alert" : "note"} className={`border-l-2 ${border} ${tone === "provenance" ? "hatched" : ""} bg-surface-1 px-4 py-3 text-sm`}>
      {title ? <p className="mb-1 font-semibold text-main">{title}</p> : null}
      <div className="text-muted">{children}</div>
    </div>
  );
}

export function Panel({ title, figure, actions, children, className = "" }: { title?: string; figure?: string; actions?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-md border border-hair bg-surface-1 ${className}`} aria-label={title}>
      {title ? (
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-hair px-5 py-3">
          <div className="flex items-baseline gap-3">
            {figure ? <span className="label-mono text-muted">{figure}</span> : null}
            <h2 className="text-base font-semibold">{title}</h2>
          </div>
          {actions}
        </header>
      ) : null}
      <div className="p-5">{children}</div>
    </section>
  );
}

export function Metric({ label, value, hint, tone }: { label: string; value: string; hint?: string; tone?: "warning" | "danger" | "accent" }) {
  const color = tone === "danger" ? "text-danger" : tone === "warning" ? "text-warning" : tone === "accent" ? "text-accent" : "text-main";
  return (
    <div className="min-w-0">
      <p className="label-mono text-muted">{label}</p>
      <p className={`num mt-1 break-words text-xl leading-tight ${color}`}>{value}</p>
      {hint ? <p className="mt-1 text-xs text-muted">{hint}</p> : null}
    </div>
  );
}

export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const isSnapshot = error instanceof SnapshotReadOnlyError;
  const problem = error instanceof ApiError ? error.problem : null;
  return (
    <Callout tone={isSnapshot ? "warning" : "danger"} title={isSnapshot ? "Not available offline" : "Something went wrong"}>
      <p>{error instanceof Error ? error.message : String(error)}</p>
      {problem ? <p className="label-mono mt-1">{problem.type}</p> : null}
      {problem?.errors?.length ? (
        <ul className="mt-1 list-disc pl-5">
          {problem.errors.map((e) => (
            <li key={`${e.field}-${e.message}`}>
              {e.field}: {e.message}
            </li>
          ))}
        </ul>
      ) : null}
      {onRetry ? (
        <Button size="sm" className="mt-2" onClick={onRetry}>
          Retry
        </Button>
      ) : null}
    </Callout>
  );
}

export function Skeleton({ className = "h-24" }: { className?: string }) {
  return <div aria-hidden className={`animate-pulse rounded-md bg-surface-2 ${className}`} />;
}

export function Th({ children, right = false }: { children: ReactNode; right?: boolean }) {
  return <th className={`border-b border-hair px-3 py-2 text-xs font-medium text-muted ${right ? "text-right" : "text-left"}`}>{children}</th>;
}

export function Td({ children, right = false, mono = false }: { children: ReactNode; right?: boolean; mono?: boolean }) {
  return <td className={`border-b border-hair px-3 py-2 ${right ? "text-right" : ""} ${mono || right ? "num" : ""}`}>{children}</td>;
}
