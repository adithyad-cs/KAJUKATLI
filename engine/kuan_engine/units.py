"""Canonical units (ADR-018) and the few conversions the engine accepts.

Internal canonical units:
* volumes per planning period: m³/week;
* pump rates: m³/h; allowed operating time: h/week;
* drawdown, baseline and protected limit: m;
* response coefficients: m per (m³/week)  (field unit ``m_per_m3_per_week``);
* transmissivity: m²/day; storativity: dimensionless.

Conversions happen only at the boundary (import or API) and are explicit. Coefficient units are never converted:
coefficients defined for another pumping pattern or measure are not interchangeable
(docs/HYDRAULIC_RESPONSE_MODEL.md §3), so anything other than the canonical unit is rejected (V-RESP-01).
"""

from __future__ import annotations

UNIT_ALPHA = "m_per_m3_per_week"
UNIT_VOLUME = "m3_per_week"
UNIT_DRAWDOWN = "m"
HOURS_PER_WEEK_MAX = 168.0
DAYS_PER_WEEK = 7.0

# Accepted declarations for period volumes and their factor to m³/week.
VOLUME_UNIT_FACTORS: dict[str, float] = {
    "m3_per_week": 1.0,
    "m3_per_day": DAYS_PER_WEEK,  # constant daily volume over the 7-day period
    "kl_per_week": 1.0,  # 1 kL = 1 m³
    "l_per_week": 1e-3,
}


class UnitError(ValueError):
    """Raised when a unit is missing or cannot be converted (V-UNIT-01)."""


def to_m3_per_week(value: float, unit: str | None) -> float:
    """Convert a declared period volume to m³/week. Missing or unknown units raise :class:`UnitError`."""
    if unit is None or unit == "":
        raise UnitError("unit missing")
    factor = VOLUME_UNIT_FACTORS.get(unit)
    if factor is None:
        raise UnitError(f"unit '{unit}' is not a convertible volume-per-period unit")
    return float(value) * factor


def capacity_m3_per_week(pump_rate_m3_per_h: float, allowed_hours_per_week: float) -> float:
    """Q^max = pump rate (m³/h) × allowed hours (h/week). Derived, never typed (decision R4)."""
    return float(pump_rate_m3_per_h) * float(allowed_hours_per_week)
