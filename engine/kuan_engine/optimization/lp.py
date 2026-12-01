"""Explicit LP container with row metadata, solved with HiGHS through SciPy (ADR-011).

Every inequality row carries metadata (kind, receptor, well, scenario) so that binding rows can be explained and
infeasibility can be diagnosed (docs/MATHEMATICAL_OPTIMIZATION_MODEL.md §4.3, §8, §12).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Literal

import numpy as np
from scipy.optimize import linprog

from ..domain import FloatArray

SolverStatus = Literal["optimal", "feasible", "infeasible", "unbounded", "time_limit", "numerical_issue", "error"]

# scipy.optimize.linprog(method="highs") status codes → KUAN solver-status taxonomy (docs/API_SPECIFICATION.md)
_SCIPY_STATUS: dict[int, SolverStatus] = {
    0: "optimal",
    1: "time_limit",  # iteration or time limit reached
    2: "infeasible",
    3: "unbounded",
    4: "numerical_issue",
}

RECHECK_TOLERANCE = 1e-6


@dataclass(frozen=True)
class Row:
    kind: str  # demand | drawdown_limit | fairness_cap | budget_drawdown | budget_link | poly_dual | poly_drawdown
    receptor_id: str | None = None
    well_id: str | None = None
    scenario_id: str | None = None
    protected: bool = False


@dataclass
class LinearProgram:
    """minimise c·x subject to A_ub x ≤ b_ub and bounds."""

    var_names: list[str]
    c: FloatArray
    bounds: list[tuple[float, float | None]]
    a_rows: list[FloatArray] = field(default_factory=list)
    b: list[float] = field(default_factory=list)
    rows: list[Row] = field(default_factory=list)

    @property
    def n(self) -> int:
        return len(self.var_names)

    def add_row(self, coefficients: FloatArray, rhs: float, meta: Row) -> None:
        if coefficients.shape != (self.n,):
            raise ValueError("row length does not match the number of variables")
        self.a_rows.append(np.asarray(coefficients, dtype=float))
        self.b.append(float(rhs))
        self.rows.append(meta)

    def matrices(self) -> tuple[FloatArray, FloatArray]:
        if not self.a_rows:
            return np.zeros((0, self.n)), np.zeros(0)
        return np.vstack(self.a_rows), np.array(self.b, dtype=float)


@dataclass
class LPSolution:
    status: SolverStatus
    x: FloatArray | None
    objective: float | None
    row_marginals: FloatArray | None
    message: str
    solve_time_s: float
    recheck_violations: list[int] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.status == "optimal" and self.x is not None


def solve(lp: LinearProgram, time_limit_s: float = 10.0) -> LPSolution:
    a_ub, b_ub = lp.matrices()
    started = time.perf_counter()
    try:
        res = linprog(
            lp.c,
            A_ub=a_ub if a_ub.size else None,
            b_ub=b_ub if a_ub.size else None,
            bounds=lp.bounds,
            method="highs",
            options={"time_limit": float(time_limit_s), "presolve": True},
        )
    except (ValueError, np.linalg.LinAlgError) as exc:  # malformed problem or numerical failure
        return LPSolution("error", None, None, None, str(exc), time.perf_counter() - started)
    elapsed = time.perf_counter() - started
    status: SolverStatus = _SCIPY_STATUS.get(int(res.status), "error")
    if status != "optimal" or res.x is None:
        return LPSolution(status, None, None, None, str(res.message), elapsed)
    x = np.asarray(res.x, dtype=float)
    marginals = None
    if a_ub.size and getattr(res, "ineqlin", None) is not None:
        marginals = np.asarray(res.ineqlin.marginals, dtype=float)
    violations = recheck(lp, x)
    if violations:
        # An "optimal" answer that fails an independent re-check is never shown as a plan.
        return LPSolution(
            "numerical_issue",
            x,
            float(res.fun),
            marginals,
            f"independent re-check failed on {len(violations)} row(s)",
            elapsed,
            violations,
        )
    return LPSolution(status, x, float(res.fun), marginals, str(res.message), elapsed)


def recheck(lp: LinearProgram, x: FloatArray, tol: float = RECHECK_TOLERANCE) -> list[int]:
    """Independent feasibility re-check of every row and bound (FR-P1-032). Returns violated row indices (-1 = bound)."""
    bad: list[int] = []
    a_ub, b_ub = lp.matrices()
    if a_ub.size:
        activity = a_ub @ x
        scale = np.maximum(1.0, np.abs(b_ub))
        bad.extend(int(k) for k in np.nonzero(activity - b_ub > tol * scale)[0])
    for value, (lo, hi) in zip(x, lp.bounds, strict=True):
        if value < lo - tol or (hi is not None and value > hi + tol * max(1.0, abs(hi))):
            bad.append(-1)
            break
    return bad


def slacks(lp: LinearProgram, x: FloatArray) -> FloatArray:
    a_ub, b_ub = lp.matrices()
    if not a_ub.size:
        return np.zeros(0)
    return b_ub - a_ub @ x
