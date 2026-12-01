"""Sample-density gate for spatial interpolation (variogram / kriging).

A variogram estimated from a handful of boreholes is not defensible: it needs enough sample pairs at every lag, samples
that are not lined up along one road, and coverage of the area being mapped. Below these thresholds KUAN does not
interpolate; it recommends discrete structural scenarios instead (a few documented alternative geological structures,
each carried as its own response scenario), which is the Phase 2 default.

Checks, all of which must pass:
* N ≥ 30 distinct sample locations (duplicates within 1 mm count once);
* not (near-)collinear: ratio of the singular values of the centred coordinates σ₂/σ₁ ≥ 0.10;
* coverage: the samples' convex hull covers ≥ 50 % of the target domain (when a domain is given).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
from numpy.typing import ArrayLike
from scipy.spatial import ConvexHull, QhullError

from ..validation import Issue

MIN_SAMPLES = 30
MIN_COLLINEARITY_RATIO = 0.10
MIN_COVERAGE = 0.50
DUPLICATE_TOL_M = 1e-3
RECOMMENDATION = (
    "Do not interpolate. Use discrete structural scenarios: a small set of documented alternative structures (for "
    "example fracture-zone present / absent, deep / shallow weathering), each carried as a response scenario and "
    "evaluated robustly, until enough well-spread boreholes exist."
)


@dataclass
class InterpolationGate:
    allowed: bool
    n_samples: int
    n_distinct: int
    collinearity_ratio: float | None
    coverage_fraction: float | None
    issues: list[Issue] = field(default_factory=list)
    recommendation: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "status": "allowed" if self.allowed else "blocked",
            "n_samples": self.n_samples,
            "n_distinct": self.n_distinct,
            "min_samples": MIN_SAMPLES,
            "collinearity_ratio": self.collinearity_ratio,
            "min_collinearity_ratio": MIN_COLLINEARITY_RATIO,
            "coverage_fraction": self.coverage_fraction,
            "min_coverage": MIN_COVERAGE,
            "issues": [i.as_dict() for i in self.issues],
            "recommendation": self.recommendation,
            "diagnostic_label": None if self.allowed else "Diagnostic — interpolation blocked",
        }


class InterpolationBlocked(RuntimeError):
    def __init__(self, gate: InterpolationGate):
        self.gate = gate
        super().__init__("; ".join(i.message for i in gate.issues))


def _area(points: np.ndarray) -> float:
    try:
        return float(ConvexHull(points).volume)  # 2-D hull "volume" is its area
    except (QhullError, ValueError):
        return 0.0


def interpolation_gate(
    xy: ArrayLike,
    domain_xy: ArrayLike | None = None,
    min_samples: int = MIN_SAMPLES,
    min_collinearity_ratio: float = MIN_COLLINEARITY_RATIO,
    min_coverage: float = MIN_COVERAGE,
) -> InterpolationGate:
    """Decide whether variogram/kriging interpolation may be attempted for sample locations ``xy`` (N × 2, metres in
    one projected CRS). ``domain_xy`` is the polygon (or any point set) whose convex hull is the area to be mapped."""
    pts = np.asarray(xy, dtype=float).reshape(-1, 2)
    pts = pts[np.all(np.isfinite(pts), axis=1)]
    n = len(pts)
    distinct = np.unique(np.round(pts / DUPLICATE_TOL_M), axis=0) * DUPLICATE_TOL_M if n else pts
    nd = len(distinct)
    issues: list[Issue] = []

    def block(rule: str, message: str) -> None:
        issues.append(Issue(rule, "blocker", "interpolation", None, None, message, RECOMMENDATION))

    if nd < min_samples:
        block("V-SD-01", f"Only {nd} distinct sample locations; at least {min_samples} are required for a variogram")
    ratio: float | None = None
    if nd >= 2:
        sv = np.linalg.svd(distinct - distinct.mean(axis=0), compute_uv=False)
        ratio = float(sv[1] / sv[0]) if sv[0] > 0 else 0.0
        if ratio < min_collinearity_ratio:
            block(
                "V-SD-02",
                f"Samples are (nearly) collinear (σ₂/σ₁ = {ratio:.3f} < {min_collinearity_ratio}); spatial structure across the line is unknown",
            )
    coverage: float | None = None
    if domain_xy is not None:
        dom = np.asarray(domain_xy, dtype=float).reshape(-1, 2)
        dom_area = _area(dom)
        coverage = _area(distinct) / dom_area if dom_area > 0 else 0.0
        if coverage < min_coverage:
            block(
                "V-SD-03",
                f"Samples cover {coverage:.0%} of the mapped area (minimum {min_coverage:.0%}); the map would be extrapolation",
            )
    allowed = not issues
    return InterpolationGate(allowed, n, nd, ratio, coverage, issues, None if allowed else RECOMMENDATION)


def require_interpolation(xy: ArrayLike, domain_xy: ArrayLike | None = None, **kw: Any) -> InterpolationGate:
    """Guard for any interpolation entry point: raises :class:`InterpolationBlocked` when the gate fails."""
    g = interpolation_gate(xy, domain_xy, **kw)
    if not g.allowed:
        raise InterpolationBlocked(g)
    return g
