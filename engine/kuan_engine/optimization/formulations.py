"""Formulations: P-DET, P-SCN, P-BOX, P-BUD, P-POLY, P-FAIR (F2 + F3), the F4 frontier, sensitivity and P-ELASTIC.

Variables: x = [q (m³/week) ; u (m³/week) ; extras]. Objective: minimise Σ w_i u_i + λ Σ c_i q_i (m³-equivalent). The
pumping-cost term is an optional tie-breaker (λ = 0 by default, which reproduces M1 and CALC-01 exactly).
Constraints (MATH §4.2): η q + u ≥ d;  0 ≤ q ≤ Q̄ = min(Q^max, d/η);  u ≥ 0;  drawdown rows per formulation.
Protected drawdown rows are hard constraints. An infeasible problem is reported as infeasible; the elastic LP is a
separate, clearly labelled diagnostic and never becomes a plan (MATH §8).
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from itertools import combinations
from typing import Any, Literal

import numpy as np

from ..domain import FloatArray, PlanningProblem, ScenarioSet
from .lp import LinearProgram, LPSolution, Row, SolverStatus, slacks, solve
from .polyhedral import (
    PolyhedralSetError,
    PolyhedralUncertainty,
    PolyReport,
    aligned,
    ensemble_uncertainty,
    gate,
    validate_uncertainty,
    worst_case,
)

Formulation = Literal["det", "scn", "box", "bud", "poly", "fair"]
FORMULATIONS: tuple[Formulation, ...] = ("det", "scn", "box", "bud", "poly", "fair")
FORMULATION_LABELS: dict[str, str] = {
    "det": "Deterministic (nominal response)",
    "scn": "Scenario-robust (documented ensemble)",
    "box": "Box-robust (coefficient-wise worst case)",
    "bud": "Budgeted-robust (Bertsimas–Sim Γ)",
    "poly": "Polyhedral-robust (LP duality)",
    "fair": "Fair scenario-robust (min–max shortage, then lexicographic)",
}
BINDING_TOL = 1e-7
DRAWDOWN_ROW_KINDS = {"drawdown_limit", "budget_drawdown", "poly_drawdown"}
POLY_RECHECK_TOL = 1e-6


@dataclass(frozen=True)
class PlanOptions:
    gamma: float = 2.0  # P-BUD budget per receptor
    fairness_cap: float | None = None  # F4: u_i ≤ τ_cap d_i applied on top of the formulation
    fairness_epsilon: float = 1e-9  # F3 tolerance above τ*
    kappa: float = 1.0  # bound-width multiplier around the nominal scenario (sensitivity; 1 = as documented)
    limit_offsets_m: tuple[tuple[str, float], ...] = ()  # what-if changes to protected limits (receptor_id, Δ m)
    time_limit_s: float = 10.0
    # P-POLY: explicit polyhedra; None derives the ensemble box + pairwise caps from the optimization scenario set
    polyhedral: PolyhedralUncertainty | None = None
    # optional operating-cost tie-breaker λ Σ c_i q_i (λ dimensionless; c_i relative cost per m³, default 1 per well)
    pumping_cost_weight: float = 0.0
    pumping_cost: tuple[tuple[str, float], ...] = ()


@dataclass
class Diagnostic:
    """P-ELASTIC output. Labelled 'Diagnostic — not a recommendation'. Never exportable as a schedule."""

    label: str
    relaxations: list[dict[str, Any]]
    message: str


@dataclass
class PlanResult:
    formulation: Formulation
    solver_status: SolverStatus
    message: str
    q: FloatArray | None
    u: FloatArray | None
    objective_m3: float | None
    solve_time_s: float
    enforced_scenario_ids: list[str]
    rows: list[Row] = field(default_factory=list)
    row_slack: FloatArray | None = None
    row_marginals: FloatArray | None = None
    shadow_prices_m3_per_m: dict[str, float] = field(default_factory=dict)
    unchecked_receptor_ids: list[str] = field(default_factory=list)
    tau_star: float | None = None
    diagnostic: Diagnostic | None = None
    # documented scenarios used to build the enforced rows (box and budget sets are derived from the ensemble)
    source_scenario_ids: list[str] = field(default_factory=list)
    poly: PolyReport | None = None  # P-POLY: resolved sets, gate results and the primal worst case at the plan

    @property
    def has_plan(self) -> bool:
        return self.solver_status == "optimal" and self.q is not None

    def binding_rows(self) -> list[tuple[Row, float]]:
        if self.row_slack is None:
            return []
        out = []
        for row, s in zip(self.rows, self.row_slack, strict=True):
            if (row.kind in DRAWDOWN_ROW_KINDS or row.kind == "fairness_cap") and s <= BINDING_TOL:
                out.append((row, float(s)))
        return out


# ----------------------------------------------------------------------------------------------- helpers


def scaled_alpha_stack(
    scenario_set: ScenarioSet, problem: PlanningProblem, kappa: float
) -> list[tuple[str, FloatArray]]:
    """α^(ω)(κ) = ᾱ + κ(α^(ω) − ᾱ), clipped at 0 (bound-width sensitivity, MATH §9). κ = 1 returns the set as is."""
    items = [(s.scenario_id, problem.scenario_alpha(s)) for s in scenario_set.scenarios]
    if kappa == 1.0:
        return items
    nominal = problem.scenario_alpha(scenario_set.nominal)
    return [(sid, np.maximum(nominal + kappa * (a - nominal), 0.0)) for sid, a in items]


def _limits(problem: PlanningProblem, options: PlanOptions) -> FloatArray:
    smax = problem.limit().copy()
    for receptor_id, delta in options.limit_offsets_m:
        smax[problem.receptor_index(receptor_id)] += delta
    return smax


def pumping_cost_vector(problem: PlanningProblem, options: PlanOptions) -> FloatArray:
    """c_i per well (default 1); unknown wells or negative/non-finite costs are rejected."""
    cost = np.ones(len(problem.wells))
    for well_id, value in options.pumping_cost:
        if well_id not in problem.well_ids:
            raise ValueError(f"pumping cost given for unknown well {well_id}")
        if not np.isfinite(value) or value < 0:
            raise ValueError("pumping costs must be finite and non-negative")
        cost[problem.well_ids.index(well_id)] = float(value)
    if not np.isfinite(options.pumping_cost_weight) or options.pumping_cost_weight < 0:
        raise ValueError("the pumping-cost weight λ must be finite and non-negative")
    return cost


def _core_lp(problem: PlanningProblem, extra_vars: list[str], options: PlanOptions | None = None) -> LinearProgram:
    n = len(problem.wells)
    names = [f"q[{w}]" for w in problem.well_ids] + [f"u[{w}]" for w in problem.well_ids] + extra_vars
    c = np.zeros(len(names))
    c[n : 2 * n] = problem.weights
    if options is not None:
        cost = pumping_cost_vector(problem, options)  # validates λ and c_i even when the tie-breaker is off
        if options.pumping_cost_weight > 0:
            c[:n] = options.pumping_cost_weight * cost
    bounds: list[tuple[float, float | None]] = [(0.0, float(ub)) for ub in problem.upper_bound]
    bounds += [(0.0, None)] * n + [(0.0, None)] * len(extra_vars)
    lp = LinearProgram(names, c, bounds)
    d, eta = problem.demand, problem.eta
    for i, wid in enumerate(problem.well_ids):  # −η q − u ≤ −d
        row = np.zeros(len(names))
        row[i], row[n + i] = -eta[i], -1.0
        lp.add_row(row, -float(d[i]), Row("demand", well_id=wid))
    return lp


def _add_drawdown_rows(
    lp: LinearProgram, problem: PlanningProblem, alphas: list[tuple[str, FloatArray]], smax: FloatArray
) -> None:
    n = len(problem.wells)
    s0 = problem.baseline()
    for scenario_id, alpha in alphas:
        for j, rec in enumerate(problem.receptors):
            if not rec.checkable:
                continue
            row = np.zeros(lp.n)
            row[:n] = alpha[j]
            lp.add_row(
                row,
                float(smax[j] - s0[j]),
                Row("drawdown_limit", receptor_id=rec.receptor_id, scenario_id=scenario_id, protected=True),
            )


def _add_fairness_cap(lp: LinearProgram, problem: PlanningProblem, tau_cap: float) -> None:
    n = len(problem.wells)
    for i, wid in enumerate(problem.well_ids):  # u_i ≤ τ d_i
        row = np.zeros(lp.n)
        row[n + i] = 1.0
        lp.add_row(row, float(tau_cap * problem.demand[i]), Row("fairness_cap", well_id=wid))


def _shadow_prices(problem: PlanningProblem, lp: LinearProgram, sol: LPSolution) -> dict[str, float]:
    """Gain in usable supply (m³) per +1 m of protected limit, from the duals (sum over the receptor's rows)."""
    if sol.row_marginals is None:
        return {}
    out: dict[str, float] = {}
    for rec in problem.checkable_receptors:
        total = sum(
            float(m)
            for m, row in zip(sol.row_marginals, lp.rows, strict=True)
            if row.receptor_id == rec.receptor_id and row.kind in DRAWDOWN_ROW_KINDS
        )
        out[rec.receptor_id] = -total  # minimisation: marginal ≤ 0; relaxing the limit lowers unmet demand
    return out


def _result(
    formulation: Formulation, problem: PlanningProblem, lp: LinearProgram, sol: LPSolution, enforced: list[str]
) -> PlanResult:
    n = len(problem.wells)
    unchecked = [r.receptor_id for r in problem.unchecked_receptors]
    if not sol.ok or sol.x is None:
        return PlanResult(
            formulation,
            sol.status,
            sol.message,
            None,
            None,
            None,
            sol.solve_time_s,
            enforced,
            rows=lp.rows,
            unchecked_receptor_ids=unchecked,
        )
    x = sol.x.copy()
    x[np.abs(x) < 1e-10] = 0.0
    q = x[:n]
    u = np.maximum(problem.demand - problem.eta * q, 0.0)  # exact unmet for the returned pumping
    return PlanResult(
        formulation,
        "optimal",
        sol.message,
        q,
        u,
        float(np.dot(problem.weights, u)),
        sol.solve_time_s,
        enforced,
        rows=lp.rows,
        row_slack=slacks(lp, x),
        row_marginals=sol.row_marginals,
        shadow_prices_m3_per_m=_shadow_prices(problem, lp, sol),
        unchecked_receptor_ids=unchecked,
    )


# ----------------------------------------------------------------------------------------------- builders


def build_lp(
    problem: PlanningProblem, formulation: Formulation, scenario_set: ScenarioSet, options: PlanOptions
) -> tuple[LinearProgram, list[str]]:
    """Build the LP for det | scn | box | bud | poly (fair is two-stage, see :func:`solve_plan`).

    P-POLY raises :class:`PolyhedralSetError` when a polyhedron fails the pre-solve gate (empty, unbounded, malformed)."""
    smax = _limits(problem, options)
    alphas = scaled_alpha_stack(scenario_set, problem, options.kappa)
    nominal = problem.scenario_alpha(scenario_set.nominal) if scenario_set.nominal_scenario_id else None

    if formulation == "det":
        if nominal is None:
            raise ValueError("P-DET requires a nominal scenario")
        lp = _core_lp(problem, [], options)
        _add_drawdown_rows(lp, problem, [(scenario_set.nominal.scenario_id, nominal)], smax)
        enforced = [scenario_set.nominal.scenario_id]
    elif formulation in ("scn", "fair"):
        lp = _core_lp(problem, [], options)
        _add_drawdown_rows(lp, problem, alphas, smax)
        enforced = [sid for sid, _ in alphas]
    elif formulation == "box":
        upper = np.max(np.stack([a for _, a in alphas]), axis=0)
        lp = _core_lp(problem, [], options)
        _add_drawdown_rows(lp, problem, [("box_upper_bounds", upper)], smax)
        enforced = ["box_upper_bounds"]
    elif formulation == "bud":
        if nominal is None:
            raise ValueError("P-BUD requires a nominal scenario")
        lp, enforced = _budgeted_lp(problem, alphas, nominal, smax, options.gamma, options)
    elif formulation == "poly":
        uncertainty = options.polyhedral or ensemble_uncertainty(problem, scenario_set, pairs=True, kappa=options.kappa)
        lp, enforced = _polyhedral_lp(problem, uncertainty, smax, options)
    else:
        raise ValueError(f"unknown formulation {formulation}")
    if options.fairness_cap is not None:
        _add_fairness_cap(lp, problem, options.fairness_cap)
    return lp, enforced


def _budgeted_lp(
    problem: PlanningProblem,
    alphas: list[tuple[str, FloatArray]],
    nominal: FloatArray,
    smax: FloatArray,
    gamma: float,
    options: PlanOptions | None = None,
) -> tuple[LinearProgram, list[str]]:
    """Bertsimas–Sim robust counterpart with upward deviations α̂ = max_ω α^(ω) − ᾱ (MATH §5.4)."""
    n = len(problem.wells)
    if not 0 <= gamma <= n:
        raise ValueError("Γ must lie in [0, number of wells]")
    upper = np.max(np.stack([a for _, a in alphas]), axis=0)
    ahat = np.maximum(upper - nominal, 0.0)
    checkable = [(j, r) for j, r in enumerate(problem.receptors) if r.checkable]
    extras = []
    for _, r in checkable:
        extras.append(f"z[{r.receptor_id}]")
        extras += [f"p[{r.receptor_id},{w}]" for w in problem.well_ids]
    lp = _core_lp(problem, extras, options)
    s0 = problem.baseline()
    base = 2 * n
    for k, (j, rec) in enumerate(checkable):
        z = base + k * (n + 1)
        p0 = z + 1
        row = np.zeros(lp.n)
        row[:n] = nominal[j]
        row[z] = gamma
        row[p0 : p0 + n] = 1.0
        lp.add_row(
            row,
            float(smax[j] - s0[j]),
            Row("budget_drawdown", receptor_id=rec.receptor_id, scenario_id=f"budget_gamma_{gamma:g}", protected=True),
        )
        for i, wid in enumerate(problem.well_ids):  # α̂_ji q_i − z_j − p_ji ≤ 0
            link = np.zeros(lp.n)
            link[i] = ahat[j, i]
            link[z] = -1.0
            link[p0 + i] = -1.0
            lp.add_row(link, 0.0, Row("budget_link", receptor_id=rec.receptor_id, well_id=wid))
    return lp, [f"budget_gamma_{gamma:g}"]


def _polyhedral_lp(
    problem: PlanningProblem, uncertainty: PolyhedralUncertainty, smax: FloatArray, options: PlanOptions
) -> tuple[LinearProgram, list[str]]:
    """P-POLY robust counterpart (see polyhedral.py): for each checkable receptor j, dual variables π_j ≥ 0 with
    D_jᵀ π_j ≥ q (rows ``poly_dual``) and s0_j + g_j·π_j ≤ s_max_j (protected row ``poly_drawdown``)."""
    issues = validate_uncertainty(problem, uncertainty)  # mandatory pre-solve gate: non-empty, bounded, well-formed
    if issues:
        raise PolyhedralSetError(issues)
    n = len(problem.wells)
    blocks: list[tuple[int, str, FloatArray, FloatArray, int]] = []
    extras: list[str] = []
    for j, rec in enumerate(problem.receptors):
        if not rec.checkable:
            continue
        pset = uncertainty.for_receptor(rec.receptor_id)
        assert pset is not None  # guaranteed by the gate
        d, g = aligned(pset, problem.well_ids)
        blocks.append((j, rec.receptor_id, d, g, len(extras)))
        extras += [f"pi[{rec.receptor_id},{k}]" for k in range(d.shape[0])]
    lp = _core_lp(problem, extras, options)
    s0 = problem.baseline()
    for j, rid, d, g, offset in blocks:
        p0, m = 2 * n + offset, d.shape[0]
        for i, wid in enumerate(problem.well_ids):  # q_i − Σ_k D_ki π_k ≤ 0   (D_jᵀ π_j ≥ q)
            row = np.zeros(lp.n)
            row[i] = 1.0
            row[p0 : p0 + m] = -d[:, i]
            lp.add_row(row, 0.0, Row("poly_dual", receptor_id=rid, well_id=wid))
        row = np.zeros(lp.n)  # g_j·π_j ≤ s_max_j − s0_j
        row[p0 : p0 + m] = g
        lp.add_row(
            row,
            float(smax[j] - s0[j]),
            Row("poly_drawdown", receptor_id=rid, scenario_id=uncertainty.name, protected=True),
        )
    return lp, [uncertainty.name]


# ----------------------------------------------------------------------------------------------- solving


def solve_plan(
    problem: PlanningProblem, formulation: Formulation, scenario_set: ScenarioSet, options: PlanOptions | None = None
) -> PlanResult:
    options = options or PlanOptions()
    if formulation == "fair":
        return _solve_fair(problem, scenario_set, options)
    if formulation == "poly" and options.polyhedral is None:  # resolve the default set once, so it is recorded
        options = replace(
            options, polyhedral=ensemble_uncertainty(problem, scenario_set, pairs=True, kappa=options.kappa)
        )
    lp, enforced = build_lp(problem, formulation, scenario_set, options)
    sol = solve(lp, options.time_limit_s)
    result = _result(formulation, problem, lp, sol, enforced)
    result.source_scenario_ids = (
        [scenario_set.nominal.scenario_id] if formulation == "det" else list(scenario_set.scenario_ids)
    )
    if formulation == "poly" and options.polyhedral is not None:
        _finish_poly(problem, options.polyhedral, result, _limits(problem, options))
    if result.solver_status == "infeasible":
        result.diagnostic = elastic_diagnostic(problem, lp)
    return result


def _finish_poly(
    problem: PlanningProblem, uncertainty: PolyhedralUncertainty, result: PlanResult, smax: FloatArray
) -> None:
    """Record the resolved sets and re-check the duality reformulation from the primal side at the returned plan,
    against the same effective limits the LP enforced (``smax`` includes any limit offsets)."""
    result.source_scenario_ids = list(uncertainty.source_scenario_ids)
    report = PolyReport(uncertainty=uncertainty)
    for pset in uncertainty.sets:
        report.max_sum_alpha[pset.receptor_id] = gate(pset, problem.well_ids)[1] or 0.0
    if result.has_plan and result.q is not None:
        s0 = problem.baseline()
        for rec in problem.checkable_receptors:
            rec_set = uncertainty.for_receptor(rec.receptor_id)
            assert rec_set is not None
            j = problem.receptor_index(rec.receptor_id)
            wc, _ = worst_case(problem, rec_set, result.q)
            report.worst_case_drawdown_m[rec.receptor_id] = float(s0[j] + wc)
            if s0[j] + wc > smax[j] + POLY_RECHECK_TOL * max(1.0, abs(float(smax[j]))):
                result.solver_status = "numerical_issue"
                result.message = f"primal worst-case re-check failed at {rec.receptor_id}; the plan is not shown"
    result.poly = report


def min_max_shortage(
    problem: PlanningProblem, scenario_set: ScenarioSet, options: PlanOptions
) -> tuple[SolverStatus, float | None, LinearProgram]:
    """F2: minimise τ subject to u_i ≤ τ d_i and the scenario-robust rows."""
    lp, _ = build_lp(
        problem, "scn", scenario_set, PlanOptions(kappa=options.kappa, limit_offsets_m=options.limit_offsets_m)
    )
    n = len(problem.wells)
    lp.var_names.append("tau")
    lp.c = np.zeros(lp.n)
    lp.c[-1] = 1.0
    lp.bounds.append((0.0, 1.0))
    lp.a_rows = [np.append(r, 0.0) for r in lp.a_rows]
    for i, wid in enumerate(problem.well_ids):
        row = np.zeros(lp.n)
        row[n + i] = 1.0
        row[-1] = -float(problem.demand[i])
        lp.add_row(row, 0.0, Row("fairness_minmax", well_id=wid))
    sol = solve(lp, options.time_limit_s)
    if not sol.ok or sol.x is None:
        return sol.status, None, lp
    return "optimal", float(sol.x[-1]), lp


def _solve_fair(problem: PlanningProblem, scenario_set: ScenarioSet, options: PlanOptions) -> PlanResult:
    status, tau, stage1 = min_max_shortage(problem, scenario_set, options)
    if status != "optimal" or tau is None:
        res = PlanResult(
            "fair",
            status,
            "F2 (min–max normalized shortage) has no optimal solution",
            None,
            None,
            None,
            0.0,
            list(scenario_set.scenario_ids),
            rows=stage1.rows,
            unchecked_receptor_ids=[r.receptor_id for r in problem.unchecked_receptors],
        )
        if status == "infeasible":
            res.diagnostic = elastic_diagnostic(problem, stage1)
        return res
    cap = min(1.0, tau + options.fairness_epsilon)
    lp, enforced = build_lp(
        problem,
        "scn",
        scenario_set,
        PlanOptions(
            fairness_cap=cap,
            kappa=options.kappa,
            limit_offsets_m=options.limit_offsets_m,
            pumping_cost_weight=options.pumping_cost_weight,
            pumping_cost=options.pumping_cost,
        ),
    )
    sol = solve(lp, options.time_limit_s)
    result = _result("fair", problem, lp, sol, enforced)
    result.tau_star = tau
    result.source_scenario_ids = list(scenario_set.scenario_ids)
    return result


def bisection_tau(problem: PlanningProblem, scenario_set: ScenarioSet, iterations: int = 60) -> float:
    """Independent F2 check (MATH §6): with α ≥ 0, τ is feasible iff q = (1−τ) d/η satisfies every row."""
    alphas = np.stack([problem.scenario_alpha(s) for s in scenario_set.scenarios])
    s0, smax = problem.baseline(), problem.limit()
    mask = np.array([r.checkable for r in problem.receptors])
    lo, hi = 0.0, 1.0
    for _ in range(iterations):
        mid = 0.5 * (lo + hi)
        q = np.maximum(0.0, (1 - mid) * problem.demand / problem.eta)
        ok = bool(np.all(q <= problem.upper_bound + 1e-9))
        dd = s0[None, :] + np.einsum("mji,i->mj", alphas, q)
        ok = ok and bool(np.all(dd[:, mask] <= smax[mask] + 1e-9))
        hi, lo = (mid, lo) if ok else (hi, mid)
    return hi


def fairness_frontier(
    problem: PlanningProblem, scenario_set: ScenarioSet, caps: list[float], options: PlanOptions | None = None
) -> list[PlanResult]:
    """F4 ε-constraint frontier: scenario-robust plans with u_i ≤ τ_cap d_i for each cap."""
    options = options or PlanOptions()
    out = []
    for cap in caps:
        opts = PlanOptions(fairness_cap=cap, kappa=options.kappa, limit_offsets_m=options.limit_offsets_m)
        out.append(solve_plan(problem, "scn", scenario_set, opts))
    return out


def usable_supply(problem: PlanningProblem, q: FloatArray) -> float:
    return float(np.minimum(problem.eta * q, problem.demand).sum())


def limiting_factors(problem: PlanningProblem, result: PlanResult) -> list[str]:
    """Per well, what limits its pumping in a plan: curtailed, fairness_cap, capacity, full_demand or drawdown_limit."""
    if result.q is None:
        return []
    q, ub, cap, d, eta = result.q, problem.upper_bound, problem.capacity, problem.demand, problem.eta
    binding_fair = {r.well_id for r, _ in result.binding_rows() if r.kind == "fairness_cap"}
    out: list[str] = []
    for i, w in enumerate(problem.wells):
        if q[i] <= 1e-6 and d[i] > 0:
            out.append("curtailed")
        elif w.well_id in binding_fair:
            out.append("fairness_cap")
        elif q[i] >= ub[i] - 1e-6 * max(1.0, ub[i]):
            out.append("capacity" if cap[i] < d[i] / eta[i] - 1e-9 else "full_demand")
        else:
            out.append("drawdown_limit")
    return out


def finite_difference_shadow_price(
    problem: PlanningProblem,
    formulation: Formulation,
    scenario_set: ScenarioSet,
    receptor_id: str,
    delta_m: float = 0.01,
    options: PlanOptions | None = None,
) -> float | None:
    """Gain in usable supply per metre of extra protected limit by re-solving with s_max + Δ (MATH §9).

    ``options`` are the run's own options (Γ, polyhedra, costs …); only the limit offset changes."""
    options = options or PlanOptions()
    base = solve_plan(problem, formulation, scenario_set, options)
    bumped = solve_plan(problem, formulation, scenario_set, replace(options, limit_offsets_m=((receptor_id, delta_m),)))
    if not (base.has_plan and bumped.has_plan) or base.q is None or bumped.q is None:
        return None
    return (usable_supply(problem, bumped.q) - usable_supply(problem, base.q)) / delta_m


def kappa_sweep(
    problem: PlanningProblem, formulation: Formulation, scenario_set: ScenarioSet, kappas: list[float]
) -> list[PlanResult]:
    return [solve_plan(problem, formulation, scenario_set, PlanOptions(kappa=k)) for k in kappas]


def budget_subset_rows(problem: PlanningProblem, scenario_set: ScenarioSet, gamma: int) -> PlanResult:
    """Equivalent enumeration of P-BUD for integer Γ (nominal row + every Γ-subset of deviations); used in tests."""
    nominal = problem.scenario_alpha(scenario_set.nominal)
    upper = np.max(np.stack([problem.scenario_alpha(s) for s in scenario_set.scenarios]), axis=0)
    ahat = np.maximum(upper - nominal, 0.0)
    rows = []
    n = len(problem.wells)
    for j in range(len(problem.receptors)):
        for subset in combinations(range(n), gamma):
            row = nominal.copy()
            row[j, list(subset)] += ahat[j, list(subset)]
            rows.append((f"subset_{j}_{subset}", row))
    lp = _core_lp(problem, [])
    _add_drawdown_rows(lp, problem, rows, problem.limit())
    return _result("bud", problem, lp, solve(lp), [r[0] for r in rows])


def elastic_diagnostic(problem: PlanningProblem, lp: LinearProgram) -> Diagnostic:
    """P-ELASTIC: add σ_r ≥ 0 to candidate rows and minimise Σ κ_r σ_r (protected rows weighted 1000)."""
    candidates = [
        k
        for k, r in enumerate(lp.rows)
        if r.kind in DRAWDOWN_ROW_KINDS or r.kind in {"fairness_cap", "fairness_minmax"}
    ]
    n0 = lp.n
    names = lp.var_names + [f"sigma[{k}]" for k in candidates]
    c = np.zeros(len(names))
    n_wells = len(problem.wells)
    c[n_wells : 2 * n_wells] = 1e-6  # keep the remaining plan determined without changing the diagnostic ranking
    bounds = list(lp.bounds) + [(0.0, None)] * len(candidates)
    elastic = LinearProgram(names, c, bounds)
    col = {k: n0 + idx for idx, k in enumerate(candidates)}
    for k, (row, rhs, meta) in enumerate(zip(lp.a_rows, lp.b, lp.rows, strict=True)):
        full = np.zeros(len(names))
        full[:n0] = row
        if k in col:
            full[col[k]] = -1.0
            elastic.c[col[k]] = 1000.0 if meta.protected else 1.0
        elastic.add_row(full, rhs, meta)
    sol = solve(elastic)
    if not sol.ok or sol.x is None:
        return Diagnostic(
            "Diagnostic — not a recommendation",
            [],
            f"elastic diagnostic could not be solved ({sol.status}); review the inputs",
        )
    relax: list[dict[str, Any]] = []
    for k in candidates:
        sigma = float(sol.x[col[k]])
        if sigma > 1e-9:
            meta = lp.rows[k]
            relax.append(
                {
                    "row_kind": meta.kind,
                    "receptor_id": meta.receptor_id,
                    "well_id": meta.well_id,
                    "scenario_id": meta.scenario_id,
                    "protected": meta.protected,
                    "relaxation": sigma,
                    "relaxation_unit": "m" if meta.kind in DRAWDOWN_ROW_KINDS else "m3_per_week",
                }
            )
    relax.sort(key=lambda r: -float(r["relaxation"]))
    return Diagnostic(
        "Diagnostic — not a recommendation",
        relax,
        "Smallest changes to the listed constraints that would make the problem feasible. "
        "KUAN does not relax protected limits to produce a plan; review the baseline, the threshold source or the "
        "fairness rule with the responsible people.",
    )
