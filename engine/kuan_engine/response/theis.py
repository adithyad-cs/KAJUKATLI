"""Tier T0 analytical response generator (docs/HYDRAULIC_RESPONSE_MODEL.md §5).

Theis step response to a unit rate (m³/day) at distance r (m) after t days:

    F(r, t) = W(u) / (4 π T),    u = r² S / (4 T t),    W(u) = E1(u)

Under the Phase 1 default pattern (equivalent continuous rate q/7 m³/day) and measure (end of day 7):

    α = F(r, 7 d) / 7    [m per (m³/week)]

Hard-rock caveat: Theis assumes a homogeneous, isotropic, confined, infinite aquifer. Weathered–fractured
crystalline aquifers violate all four assumptions, so T0 output is SYNTHETIC / screening only and can never be
labelled field-ready.
"""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import ArrayLike, NDArray

EULER_GAMMA = 0.5772156649015329
PERIOD_DAYS = 7.0
DEFAULT_WELL_RADIUS_M = 0.1  # evaluation radius used at the pumping well itself (field display only)


def e1(u: ArrayLike) -> NDArray[np.float64]:
    """Exponential integral E1(u) for u > 0 (the Theis well function W(u)).

    Series expansion for u < 1 and a continued fraction (modified Lentz) for u ≥ 1, vectorised with a fixed number of
    terms that converge to double precision on both branches. Checked against tabulated values (T-RESP-01).
    """
    x = np.asarray(u, dtype=float)
    if np.any(~np.isfinite(x)) or np.any(x <= 0):
        raise ValueError("E1 requires finite u > 0")
    out = np.empty_like(x)
    small = x < 1.0
    if np.any(small):
        xs = x[small]
        term = np.ones_like(xs)
        acc = np.zeros_like(xs)
        for k in range(1, 80):
            term = term * (-xs) / k
            acc = acc + term / k
        out[small] = -EULER_GAMMA - np.log(xs) - acc
    if np.any(~small):
        xl = x[~small]
        b = xl + 1.0
        c = np.full_like(xl, 1e300)
        d = 1.0 / b
        h = d.copy()
        for i in range(1, 120):
            a = -float(i * i)
            b = b + 2.0
            d = 1.0 / (a * d + b)
            c = b + a / c
            h = h * (c * d)
        out[~small] = h * np.exp(-xl)
    return out


def theis_alpha(
    r_m: ArrayLike,
    transmissivity_m2_per_day: float,
    storativity: float,
    period_days: float = PERIOD_DAYS,
) -> NDArray[np.float64]:
    """Weekly response coefficient α(r) in m per (m³/week) for the default pattern and measure."""
    if transmissivity_m2_per_day <= 0 or storativity <= 0:
        raise ValueError("transmissivity and storativity must be positive")
    r = np.asarray(r_m, dtype=float)
    u = r * r * storativity / (4.0 * transmissivity_m2_per_day * period_days)
    return e1(u) / (4.0 * math.pi * transmissivity_m2_per_day * period_days)


def distance_m(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.hypot(x2 - x1, y2 - y1)
