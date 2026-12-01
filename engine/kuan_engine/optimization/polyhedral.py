"""P-POLY: general polyhedral uncertainty sets, robust counterpart by LP strong duality.

For every checkable receptor j the response coefficients are only known to lie in a polyhedron

    U_j = { α_j ∈ R^n_+ : D_j α_j ≤ g_j }          (α in m per (m³/week); D_j dimensionless, g_j in α units)

and the plan must keep the protected drawdown limit for every α_j in U_j:

    s0_j + max_{α ∈ U_j} α·q ≤ s_max_j.

The inner maximisation is an LP. If U_j is non-empty and bounded, strong duality gives
max {q·α : D_j α ≤ g_j, α ≥ 0} = min {g_j·π : D_jᵀ π ≥ q, π ≥ 0}, so the robust row is exactly representable by
dual variables π_j ≥ 0 with

    D_jᵀ π_j ≥ q          (dual feasibility, one row per well)
    s0_j + g_j·π_j ≤ s_max_j   (worst-case drawdown)

Phase 1 plans one weekly period (|T| = 1); with several periods each period gets its own independent dual block.

The duality step is only valid when U_j is non-empty and bounded. An empty U_j would make the robust row vacuous and an
unbounded U_j makes it unsatisfiable for any q with positive pumping, so both are rejected *before* the master LP is
built, with structured validation issues (V-POLY-01 … V-POLY-04), instead of silently producing an infeasible or
meaningless dual. After solving, the worst case of each U_j at the returned plan is recomputed from the primal side as an
independent check.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from itertools import combinations
from typing import Any

import numpy as np
from scipy.optimize import linprog

from ..domain import FloatArray, PlanningProblem, ScenarioSet
from ..units import UNIT_ALPHA
from ..validation import Issue

GATE_TOL = 1e-9


@dataclass(frozen=True, eq=False)
class PolyhedralSet:
    """U_j = {α ≥ 0 : D α ≤ g} for one receptor; columns of D follow ``well_ids``."""

    receptor_id: str
    well_ids: tuple[str, ...]
    d: FloatArray  # (m, n), dimensionless
    g: FloatArray  # (m,), m per (m³/week)
    unit: str = UNIT_ALPHA
    label: str = ""
    row_labels: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {
            "receptor_id": self.receptor_id,
            "well_ids": list(self.well_ids),
            "d": np.asarray(self.d, dtype=float).tolist(),
            "g": np.asarray(self.g, dtype=float).tolist(),
            "unit": self.unit,
            "label": self.label,
            "row_labels": list(self.row_labels),
        }

    @staticmethod
    def from_dict(v: dict[str, Any]) -> PolyhedralSet:
        return PolyhedralSet(
            receptor_id=str(v["receptor_id"]),
            well_ids=tuple(str(w) for w in v["well_ids"]),
            d=np.asarray(v["d"], dtype=float),
            g=np.asarray(v["g"], dtype=float),
            unit=str(v.get("unit", UNIT_ALPHA)),
            label=str(v.get("label", "")),
            row_labels=tuple(str(x) for x in v.get("row_labels") or ()),
        )


@dataclass(frozen=True, eq=False)
class PolyhedralUncertainty:
    """One polyhedron per checkable receptor."""

    name: str
    sets: tuple[PolyhedralSet, ...]
    source: str = "explicit"  # explicit | ensemble_box | ensemble_box_pairs
    source_scenario_ids: tuple[str, ...] = ()  # documented scenarios the sets were derived from (if any)

    def for_receptor(self, receptor_id: str) -> PolyhedralSet | None:
        return next((s for s in self.sets if s.receptor_id == receptor_id), None)

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "source": self.source,
            "source_scenario_ids": list(self.source_scenario_ids),
            "sets": [s.as_dict() for s in self.sets],
        }

    @staticmethod
    def from_dict(v: dict[str, Any]) -> PolyhedralUncertainty:
        return PolyhedralUncertainty(
            name=str(v.get("name", "polyhedral uncertainty")),
            sets=tuple(PolyhedralSet.from_dict(s) for s in v["sets"]),
            source=str(v.get("source", "explicit")),
            source_scenario_ids=tuple(str(x) for x in v.get("source_scenario_ids") or ()),
        )


class PolyhedralSetError(ValueError):
    """Raised by the pre-solve gate; ``issues`` are structured validation issues (blockers)."""

    def __init__(self, issues: list[Issue]):
        self.issues = issues
        super().__init__("; ".join(f"{i.rule_id} {i.entity_id}: {i.message}" for i in issues))


def _issue(rule: str, receptor_id: str | None, fld: str | None, message: str, fix: str) -> Issue:
    return Issue(rule, "blocker", "polyhedral_set", receptor_id, fld, message, fix)


def aligned(pset: PolyhedralSet, well_ids: tuple[str, ...]) -> tuple[FloatArray, FloatArray]:
    """(D, g) with D's columns reordered to ``well_ids`` (the problem's well order)."""
    cols = [pset.well_ids.index(w) for w in well_ids]
    return np.asarray(pset.d, dtype=float)[:, cols], np.asarray(pset.g, dtype=float)


def structural_issues(pset: PolyhedralSet, well_ids: tuple[str, ...]) -> list[Issue]:
    rid = pset.receptor_id
    out: list[Issue] = []
    if pset.unit != UNIT_ALPHA:
        out.append(
            _issue(
                "V-POLY-01",
                rid,
                "unit",
                f"g is declared in '{pset.unit}', not {UNIT_ALPHA}",
                f"Express the right-hand side g in {UNIT_ALPHA} for the weekly pattern and measure",
            )
        )
    d, g = np.asarray(pset.d, dtype=float), np.asarray(pset.g, dtype=float)
    if d.ndim != 2 or g.ndim != 1 or d.shape[0] != g.shape[0] or d.shape[0] == 0:
        out.append(
            _issue("V-POLY-01", rid, "d", "D must be an m × n matrix and g a length-m vector (m ≥ 1)", "Fix the shapes")
        )
        return out
    if d.shape[1] != len(pset.well_ids) or len(set(pset.well_ids)) != len(pset.well_ids):
        out.append(
            _issue("V-POLY-01", rid, "well_ids", "D must have one column per distinct well id", "Fix well_ids or D")
        )
        return out
    if set(pset.well_ids) != set(well_ids):
        missing = sorted(set(well_ids) - set(pset.well_ids))
        extra = sorted(set(pset.well_ids) - set(well_ids))
        out.append(
            _issue(
                "V-POLY-01",
                rid,
                "well_ids",
                f"Polyhedron wells do not match the planning problem (missing {missing}, unknown {extra})",
                "Give one column for every well of the planning scenario",
            )
        )
    if not (np.all(np.isfinite(d)) and np.all(np.isfinite(g))):
        out.append(_issue("V-POLY-01", rid, "d", "D and g must be finite numbers", "Remove NaN or infinite entries"))
    return out


def gate(
    pset: PolyhedralSet, well_ids: tuple[str, ...], time_limit_s: float = 10.0
) -> tuple[list[Issue], float | None]:
    """Pre-solve gate for one polyhedron: structure, non-emptiness and boundedness.

    Non-emptiness: phase-one LP  min 0  s.t. D α ≤ g, α ≥ 0.
    Boundedness:  max 1ᵀα s.t. the same; since α ≥ 0, U is bounded iff this maximum is finite.
    Returns (issues, max 1ᵀα) — the maximum is None when the polyhedron is rejected.
    """
    issues = structural_issues(pset, well_ids)
    if issues:
        return issues, None
    d, g = aligned(pset, well_ids)
    n = d.shape[1]
    bounds = [(0.0, None)] * n
    opts = {"time_limit": float(time_limit_s), "presolve": True}
    feas = linprog(np.zeros(n), A_ub=d, b_ub=g, bounds=bounds, method="highs", options=opts)
    if feas.status == 2:
        return [
            _issue(
                "V-POLY-02",
                pset.receptor_id,
                "g",
                "The uncertainty set is empty: no non-negative coefficients satisfy D α ≤ g",
                "Check the signs and values of g; an empty set would make the robust constraint meaningless",
            )
        ], None
    if feas.status != 0:
        return [
            _issue(
                "V-POLY-04", pset.receptor_id, None, f"Non-emptiness check failed ({feas.message})", "Review D and g"
            )
        ], None
    bnd = linprog(-np.ones(n), A_ub=d, b_ub=g, bounds=bounds, method="highs", options=opts)
    if bnd.status == 3:
        free = [w for w, col in zip(well_ids, d.T, strict=True) if not np.any(col > GATE_TOL)]
        return [
            _issue(
                "V-POLY-03",
                pset.receptor_id,
                "d",
                "The uncertainty set is unbounded: max 1ᵀα over U is infinite"
                + (f" (no row bounds the coefficients of {free})" if free else ""),
                "Add an upper bound for every coefficient (for example a box row α_i ≤ ᾱ_i)",
            )
        ], None
    if bnd.status != 0:
        return [
            _issue("V-POLY-04", pset.receptor_id, None, f"Boundedness check failed ({bnd.message})", "Review D and g")
        ], None
    return [], float(-bnd.fun)


def validate_uncertainty(problem: PlanningProblem, uncertainty: PolyhedralUncertainty) -> list[Issue]:
    """Gate every polyhedron and check there is exactly one per checkable receptor."""
    issues: list[Issue] = []
    known = set(problem.receptor_ids)
    seen: set[str] = set()
    for pset in uncertainty.sets:
        if pset.receptor_id not in known:
            issues.append(
                _issue(
                    "V-POLY-01",
                    pset.receptor_id,
                    "receptor_id",
                    "Unknown receptor",
                    "Use a receptor of the planning scenario",
                )
            )
            continue
        if pset.receptor_id in seen:
            issues.append(
                _issue(
                    "V-POLY-01",
                    pset.receptor_id,
                    "receptor_id",
                    "More than one polyhedron for this receptor",
                    "Merge the rows into one set",
                )
            )
            continue
        seen.add(pset.receptor_id)
        issues.extend(gate(pset, problem.well_ids)[0])
    for rec in problem.checkable_receptors:
        if rec.receptor_id not in seen:
            issues.append(
                _issue(
                    "V-POLY-01",
                    rec.receptor_id,
                    None,
                    "No uncertainty set for a checkable receptor",
                    "Provide D and g for every protected receptor",
                )
            )
    return issues


def worst_case(problem: PlanningProblem, pset: PolyhedralSet, q: FloatArray) -> tuple[float, FloatArray]:
    """Primal worst case max {α·q : α ∈ U_j} and its maximiser (independent check of the dual reformulation)."""
    d, g = aligned(pset, problem.well_ids)
    res = linprog(-np.asarray(q, dtype=float), A_ub=d, b_ub=g, bounds=[(0.0, None)] * d.shape[1], method="highs")
    if res.status != 0 or res.x is None:
        raise PolyhedralSetError(
            [_issue("V-POLY-04", pset.receptor_id, None, f"Worst-case check failed ({res.message})", "Review D and g")]
        )
    return float(-res.fun), np.asarray(res.x, dtype=float)


MAX_VERTEX_COMBINATIONS = 500_000


def vertex_combinations(pset: PolyhedralSet) -> int:
    """Number of candidate active sets C(m + n, n) that :func:`vertices` would examine."""
    m, n = np.asarray(pset.d).shape
    return math.comb(m + n, n)


def vertices(problem: PlanningProblem, pset: PolyhedralSet, tol: float = 1e-9) -> FloatArray:
    """All vertices of U_j by enumerating every set of n active constraints (small n only; tests, audits and the run
    record's vertex check). Vectorised in batches; raises ValueError above MAX_VERTEX_COMBINATIONS candidate sets."""
    d, g = aligned(pset, problem.well_ids)
    n = d.shape[1]
    if vertex_combinations(pset) > MAX_VERTEX_COMBINATIONS:
        raise ValueError("too many constraint combinations for vertex enumeration")
    a = np.vstack([d, -np.eye(n)])
    b = np.concatenate([g, np.zeros(n)])
    combos = np.array(list(combinations(range(a.shape[0]), n)), dtype=int)
    found: list[FloatArray] = []
    for k in range(0, len(combos), 50_000):
        cb = combos[k : k + 50_000]
        mats, rhs = a[cb], b[cb]
        ok = np.abs(np.linalg.det(mats)) > 1e-12
        if not ok.any():
            continue
        x = np.linalg.solve(mats[ok], rhs[ok][..., None])[..., 0]
        feas = np.all(x @ a.T <= b + tol * np.maximum(1.0, np.abs(b)), axis=1)
        found.append(x[feas])
    if not found or not sum(len(f) for f in found):
        return np.zeros((0, n))
    pts = np.concatenate(found)
    _, first = np.unique(np.round(pts, 14), axis=0, return_index=True)
    return pts[np.sort(first)]


def vertex_check(problem: PlanningProblem, uncertainty: PolyhedralUncertainty, q: FloatArray) -> dict[str, Any]:
    """Drawdown s0 + α·q at every vertex of each U_j (independent of the dual): counts of vertices above the limit."""
    s0, smax = problem.baseline(), problem.limit()
    out: dict[str, Any] = {}
    for pset in uncertainty.sets:
        j = problem.receptor_index(pset.receptor_id)
        if vertex_combinations(pset) > MAX_VERTEX_COMBINATIONS:
            out[pset.receptor_id] = {"status": "not_enumerated", "reason": "set too large for vertex enumeration"}
            continue
        verts = vertices(problem, pset)
        dd = s0[j] + verts @ np.asarray(q, dtype=float)
        tol = 1e-6 * max(1.0, abs(float(smax[j])))
        out[pset.receptor_id] = {
            "status": "verified" if not np.any(dd > smax[j] + tol) else "violated",
            "n_vertices": len(verts),
            "max_drawdown_m": float(dd.max()) if len(dd) else None,
            "limit_m": float(smax[j]),
            "exceeding_vertices": int(np.sum(dd > smax[j] + tol)),
        }
    return out


# ------------------------------------------------------------------------------------------------ set builders


def box_uncertainty(
    problem: PlanningProblem, upper: FloatArray, name: str = "box", source: str = "explicit"
) -> PolyhedralUncertainty:
    """Box polyhedra I α_j ≤ ᾱ_j from an upper-bound matrix (n_receptors × n_wells)."""
    n = len(problem.wells)
    sets = tuple(
        PolyhedralSet(
            rec.receptor_id,
            problem.well_ids,
            np.eye(n),
            np.asarray(upper[j], dtype=float),
            label="box upper bounds",
            row_labels=tuple(f"alpha[{w}] <= upper" for w in problem.well_ids),
        )
        for j, rec in enumerate(problem.receptors)
        if rec.checkable
    )
    return PolyhedralUncertainty(name, sets, source)


def ensemble_uncertainty(
    problem: PlanningProblem, scenario_set: ScenarioSet, pairs: bool = True, kappa: float = 1.0
) -> PolyhedralUncertainty:
    """Polyhedra derived from a documented ensemble: the coefficient-wise box over the scenarios, plus (``pairs``) a cap
    on every pair of wells, α_a + α_b ≤ max_ω (α_a^ω + α_b^ω).

    Every documented scenario lies inside the set, and the set is no larger than the box, so the plan is never more
    conservative than P-BOX and still protects every scenario of the ensemble.
    """
    from .formulations import scaled_alpha_stack  # local import: formulations imports this module

    stack = np.stack([a for _, a in scaled_alpha_stack(scenario_set, problem, kappa)])  # (ω, j, i)
    upper = stack.max(axis=0)
    n = len(problem.wells)
    sets = []
    for j, rec in enumerate(problem.receptors):
        if not rec.checkable:
            continue
        rows = [np.eye(n)[i] for i in range(n)]
        rhs = [float(upper[j, i]) for i in range(n)]
        labels = [f"alpha[{w}] <= max over ensemble" for w in problem.well_ids]
        if pairs:
            for a_, b_ in combinations(range(n), 2):
                row = np.zeros(n)
                row[[a_, b_]] = 1.0
                rows.append(row)
                rhs.append(float(np.max(stack[:, j, a_] + stack[:, j, b_])))
                labels.append(f"alpha[{problem.well_ids[a_]}] + alpha[{problem.well_ids[b_]}] <= max over ensemble")
        sets.append(
            PolyhedralSet(
                rec.receptor_id,
                problem.well_ids,
                np.array(rows),
                np.array(rhs),
                label="ensemble box" + (" + pairwise caps" if pairs else ""),
                row_labels=tuple(labels),
            )
        )
    return PolyhedralUncertainty(
        f"{scenario_set.set_id}: ensemble {'box + pairwise caps' if pairs else 'box'}",
        tuple(sets),
        "ensemble_box_pairs" if pairs else "ensemble_box",
        tuple(scenario_set.scenario_ids),
    )


@dataclass
class PolyReport:
    """Resolved sets, per-receptor gate results and the post-solve worst case (for the run record)."""

    uncertainty: PolyhedralUncertainty | None = None
    max_sum_alpha: dict[str, float] = field(default_factory=dict)
    worst_case_drawdown_m: dict[str, float] = field(default_factory=dict)
