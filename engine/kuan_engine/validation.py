"""Data-quality validation of a planning bundle (docs/DATA_DICTIONARY_AND_PROVENANCE.md §7–§8).

Severities: ``blocker`` prevents runs; ``warning`` is shown but does not block; ``info`` is informational.
Missing-data policy: receptors without baseline, limit or threshold source are *unchecked* (never treated as
protected); wells without a defensible pump capacity are *excluded* from optimization (capacity 0) and reported.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Literal

from .domain import normalize_data_class
from .units import HOURS_PER_WEEK_MAX, UNIT_ALPHA, UnitError, to_m3_per_week

Severity = Literal["blocker", "warning", "info"]
KNOWN_CRS_PREFIXES = ("EPSG:", "KUAN-LOCAL-SYNTH")
DATA_CLASSES = {
    "measured",
    "interpreted",
    "modelled",
    "simulated",
    "conceptual",
    "cited_prior",
    "hypothetical",
    "derived",
    "software_test",
    "synthetic",  # legacy spelling of software_test, accepted on input
}
DISCHARGE_PLAUSIBLE_MAX_M3_PER_H = 200.0


@dataclass(frozen=True)
class Issue:
    rule_id: str
    severity: Severity
    entity: str
    entity_id: str | None
    field: str | None
    message: str
    fix: str

    def as_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


@dataclass
class ValidationReport:
    issues: list[Issue] = field(default_factory=list)
    completeness_pct: float = 0.0
    unchecked_receptor_ids: list[str] = field(default_factory=list)
    excluded_well_ids: list[str] = field(default_factory=list)

    @property
    def blockers(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "blocker"]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "warning"]

    @property
    def valid(self) -> bool:
        return not self.blockers

    def as_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "blocker_count": len(self.blockers),
            "warning_count": len(self.warnings),
            "completeness_pct": round(self.completeness_pct, 2),
            "unchecked_receptor_ids": self.unchecked_receptor_ids,
            "excluded_well_ids": self.excluded_well_ids,
            "issues": [i.as_dict() for i in self.issues],
        }


def _num(v: Any) -> float | None:
    if v is None or isinstance(v, bool):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def validate_bundle(bundle: dict[str, Any]) -> ValidationReport:
    rep = ValidationReport()
    add = rep.issues.append
    present = 0
    required = 0

    def need(value: Any) -> None:
        nonlocal present, required
        required += 1
        if value is not None and value != "":
            present += 1

    crs = bundle.get("crs")
    if not isinstance(crs, str) or not crs.startswith(KNOWN_CRS_PREFIXES):
        add(
            Issue(
                "V-CRS-01",
                "blocker",
                "cluster",
                None,
                "crs",
                f"CRS '{crs}' is missing or not recognised",
                "Declare an EPSG code (e.g. EPSG:32643) or KUAN-LOCAL-SYNTH for software-test benchmark data",
            )
        )

    wells = bundle.get("wells") or []
    well_ids = [w.get("well_id") for w in wells]
    for dup in sorted({w for w in well_ids if well_ids.count(w) > 1 and w is not None}):
        add(
            Issue(
                "V-DUP-01",
                "blocker",
                "well",
                dup,
                "well_id",
                f"Duplicate well ID {dup}",
                "Give every well a unique ID; keep the raw records for review",
            )
        )
    if not wells:
        add(
            Issue(
                "V-RANGE-04",
                "blocker",
                "cluster",
                None,
                "wells",
                "No wells in the planning scenario",
                "Add at least one participating well",
            )
        )

    for w in wells:
        wid = w.get("well_id")
        x, y = _num(w.get("x_m")), _num(w.get("y_m"))
        need(x)
        need(y)
        if x is None or y is None:
            add(
                Issue(
                    "V-CRS-01",
                    "blocker",
                    "well",
                    wid,
                    "x_m/y_m",
                    "Coordinates missing or not numeric",
                    "Enter coordinates in the declared CRS",
                )
            )
        if w.get("data_class") not in DATA_CLASSES:
            add(
                Issue(
                    "V-UNIT-01",
                    "blocker",
                    "well",
                    wid,
                    "data_class",
                    "Data class missing or unknown",
                    "Declare measured / interpreted / modelled / simulated / conceptual / cited_prior / hypothetical / derived / software_test",
                )
            )
        rate, hours = _num(w.get("pump_rate_m3_per_h")), _num(w.get("allowed_hours_per_week"))
        need(rate)
        need(hours)
        if rate is None or rate <= 0:
            rep.excluded_well_ids.append(str(wid))
            add(
                Issue(
                    "V-RANGE-02",
                    "warning",
                    "well",
                    wid,
                    "pump_rate_m3_per_h",
                    "No defensible pump capacity: the well is excluded from optimization (capacity 0)",
                    "Enter the pump discharge in m³/h from a test or the pump plate",
                )
            )
        elif rate > DISCHARGE_PLAUSIBLE_MAX_M3_PER_H:
            add(
                Issue(
                    "V-RANGE-02",
                    "warning",
                    "well",
                    wid,
                    "pump_rate_m3_per_h",
                    f"Pump discharge {rate:g} m³/h is above the plausibility range (≤ 200 m³/h)",
                    "Check whether the value was entered in L/h or m³/day",
                )
            )
        if hours is None or not 0 <= hours <= HOURS_PER_WEEK_MAX:
            add(
                Issue(
                    "V-RANGE-05",
                    "blocker",
                    "well",
                    wid,
                    "allowed_hours_per_week",
                    "Allowed pumping hours must be between 0 and 168 h/week",
                    "Enter the agreed or power-supply hours for the week (assumption A-O02)",
                )
            )

    demands = bundle.get("demands") or []
    demand_ids = [d.get("well_id") for d in demands]
    for wid in well_ids:
        if wid not in demand_ids:
            add(
                Issue(
                    "V-RANGE-04",
                    "blocker",
                    "demand",
                    wid,
                    "demand",
                    "No demand entry for this well",
                    "Enter the usable irrigation demand for the week (0 if none)",
                )
            )
    for d in demands:
        wid = d.get("well_id")
        value = _num(d.get("demand_value"))
        need(value)
        try:
            weekly = to_m3_per_week(value if value is not None else math.nan, d.get("demand_unit"))
            if not math.isfinite(weekly):
                raise UnitError("value missing")
        except UnitError as exc:
            add(
                Issue(
                    "V-UNIT-01",
                    "blocker",
                    "demand",
                    wid,
                    "demand_unit",
                    f"Demand unit problem: {exc}",
                    "Declare the unit (m3_per_week, m3_per_day, kl_per_week or l_per_week)",
                )
            )
            weekly = math.nan
        if math.isfinite(weekly) and weekly < 0:
            add(
                Issue(
                    "V-RANGE-04",
                    "blocker",
                    "demand",
                    wid,
                    "demand_value",
                    "Demand cannot be negative",
                    "Enter a non-negative usable demand",
                )
            )
        eta = _num(d.get("delivery_factor"))
        need(eta)
        if eta is None or not 0 < eta <= 1:
            add(
                Issue(
                    "V-RANGE-01",
                    "blocker",
                    "demand",
                    wid,
                    "delivery_factor",
                    "Delivery factor must be in (0, 1]",
                    "Enter the share of pumped water that reaches the crop",
                )
            )
        need(d.get("source"))

    receptors = bundle.get("receptors") or []
    rec_ids = [r.get("receptor_id") for r in receptors]
    for dup in sorted({r for r in rec_ids if rec_ids.count(r) > 1 and r is not None}):
        add(
            Issue(
                "V-DUP-01",
                "blocker",
                "receptor",
                dup,
                "receptor_id",
                f"Duplicate receptor ID {dup}",
                "Give every receptor a unique ID",
            )
        )
    for r in receptors:
        rid = r.get("receptor_id")
        s0, smax, src = _num(r.get("baseline_drawdown_m")), _num(r.get("protected_limit_m")), r.get("threshold_source")
        need(s0)
        need(smax)
        need(src)
        if s0 is None or smax is None or not src:
            rep.unchecked_receptor_ids.append(str(rid))
            add(
                Issue(
                    "V-REC-01",
                    "warning",
                    "receptor",
                    rid,
                    "baseline_drawdown_m/protected_limit_m/threshold_source",
                    f"{r.get('name', rid)} cannot be checked (missing baseline, limit or threshold source). "
                    "KUAN does not treat it as protected.",
                    "Add a measured baseline, a protected limit and its documented source",
                )
            )
            continue
        if smax <= 0 or s0 < 0:
            add(
                Issue(
                    "V-RANGE-06",
                    "blocker",
                    "receptor",
                    rid,
                    "protected_limit_m",
                    "Protected limit must be > 0 m and baseline ≥ 0 m",
                    "Check the receptor values",
                )
            )
        elif s0 >= smax:
            add(
                Issue(
                    "V-RANGE-06",
                    "warning",
                    "receptor",
                    rid,
                    "baseline_drawdown_m",
                    f"Baseline drawdown {s0:g} m already reaches the protected limit {smax:g} m: "
                    "every plan will be infeasible",
                    "Verify the baseline and the threshold source",
                )
            )

    sets = bundle.get("scenario_sets") or []
    if not sets:
        add(
            Issue(
                "V-RESP-01",
                "blocker",
                "response",
                None,
                "scenario_sets",
                "No response scenarios",
                "Generate or import a documented response-scenario set",
            )
        )
    for sset in sets:
        patterns = set()
        for s in sset.get("scenarios") or []:
            sid = s.get("scenario_id")
            patterns.add((s.get("pumping_pattern"), s.get("drawdown_measure")))
            if s.get("unit") != UNIT_ALPHA:
                add(
                    Issue(
                        "V-RESP-01",
                        "blocker",
                        "response",
                        sid,
                        "unit",
                        f"Coefficient unit '{s.get('unit')}' is not {UNIT_ALPHA}",
                        "Coefficients must be m drawdown per m³/week for the declared pattern and measure",
                    )
                )
            horizon = s.get("planning_horizon") or {}
            if horizon.get("period_days") != 7:
                add(
                    Issue(
                        "V-RESP-01",
                        "blocker",
                        "response",
                        sid,
                        "planning_horizon",
                        "Planning horizon not declared as a 7-day period",
                        "Declare {period_days: 7, periods: 1}",
                    )
                )
            alpha = s.get("alpha_m_per_m3_per_week")
            ok_shape = (
                isinstance(alpha, list)
                and len(alpha) == len(s.get("receptor_ids") or [])
                and all(isinstance(row, list) and len(row) == len(s.get("well_ids") or []) for row in alpha)
            )
            if not ok_shape:
                add(
                    Issue(
                        "V-RESP-01",
                        "blocker",
                        "response",
                        sid,
                        "alpha_m_per_m3_per_week",
                        "Coefficient matrix shape does not match receptors × wells",
                        "Rebuild the scenario",
                    )
                )
                continue
            values = [_num(v) for row in alpha for v in row]
            if any(v is None or v < 0 for v in values):
                add(
                    Issue(
                        "V-RESP-01",
                        "blocker",
                        "response",
                        sid,
                        "alpha_m_per_m3_per_week",
                        "Coefficients must be finite and non-negative",
                        "Rebuild or review the scenario",
                    )
                )
            missing_w = set(well_ids) - set(s.get("well_ids") or [])
            missing_r = set(rec_ids) - set(s.get("receptor_ids") or [])
            if missing_w or missing_r:
                add(
                    Issue(
                        "V-RESP-01",
                        "blocker",
                        "response",
                        sid,
                        "coverage",
                        "Scenario lacks coefficients for some wells or receptors",
                        "Regenerate the scenario set",
                    )
                )
        if len(patterns) > 1:
            add(
                Issue(
                    "V-RESP-01",
                    "blocker",
                    "response",
                    sset.get("set_id"),
                    "pumping_pattern",
                    "Scenarios mix pumping patterns or drawdown measures; they are not interchangeable",
                    "Use one pattern and measure per set",
                )
            )
        if sset.get("role") == "optimization" and not sset.get("nominal_scenario_id"):
            add(
                Issue(
                    "V-RESP-01",
                    "warning",
                    "response",
                    sset.get("set_id"),
                    "nominal_scenario_id",
                    "No nominal scenario: the deterministic and budgeted plans cannot be computed",
                    "Declare the nominal scenario",
                )
            )
        classes = {
            normalize_data_class(s.get(k))
            for s in sset.get("scenarios") or []
            for k in ("data_class", "calibration_status")
        }
        if "software_test" in classes:
            add(
                Issue(
                    "V-RESP-02",
                    "info",
                    "response",
                    sset.get("set_id"),
                    "data_class",
                    "Software-test benchmark response scenarios: results are a software demonstration, never field-ready",
                    "Replace with calibrated scenarios after pumping tests and expert review",
                )
            )
        elif "cited_prior" in classes:
            add(
                Issue(
                    "V-RESP-02",
                    "info",
                    "response",
                    sset.get("set_id"),
                    "data_class",
                    "Regional hydrogeological priors cited from CGWB/NAQUIM Davanagere reports, applied to a "
                    "hypothetical 500 m farm layout; not calibrated to any well",
                    "Calibrate per-well responses with controlled pumping tests and expert review before field use",
                )
            )

    rep.completeness_pct = 100.0 * present / required if required else 0.0
    return rep
