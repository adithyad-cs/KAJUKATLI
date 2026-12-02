"""Model-driven fields for the 3D workspace, encoded as KFB/1 bundles (docs/3D_SIMULATION_SPECIFICATION.md §5–§6).

Phase 1 drawdown fields are evaluated with the *same* response operator the optimizer uses (tier T0 Theis), on a
regular grid aligned so that every receptor lies exactly on a grid node. The consistency test (T-RESP-04) requires
the field at each receptor to equal s0 + Σ α q within 1e-6 m (docs/HYDRAULIC_RESPONSE_MODEL.md §9).

Field components (all stored, so nothing is hidden):
* ``plan_drawdown_m``: Σ_i q_i · α(r_i; T, S) — homogeneous Theis superposition (depth-averaged, analytical);
* ``connection_adjustment_m``: tier-X expert-assumed connection effect. Exact at its receptor; elsewhere a schematic
  Gaussian footprint (labelled as schematic);
* ``baseline_m``: receptor baselines interpolated by inverse-distance weighting (exact at receptors only);
* ``drawdown_m``: the sum, shown in the viewer.

Terrain, conceptual layers and benchmark boreholes are CONCEPTUAL orientation data (software-test values for CALC-01;
a hypothetical layout elsewhere). They are not interpreted from field data and are not used by the Phase 1 response
model. A :class:`DisplayFrame` places the same conceptual surfaces around a cluster given in projected metres.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from . import ENGINE_VERSION, MODEL_VERSION
from .domain import FloatArray, PlanningProblem, ResponseScenario, ScenarioSet
from .response.theis import DEFAULT_WELL_RADIUS_M, theis_alpha

CONSISTENCY_TOLERANCE_M = 1e-6
KFB_VERSION = "1.0"


@dataclass(frozen=True)
class GridSpec:
    origin_x_m: float = -290.0
    origin_y_m: float = -500.0
    spacing_m: float = 10.0
    nx: int = 128
    ny: int = 128

    def axes(self) -> tuple[FloatArray, FloatArray]:
        xs = self.origin_x_m + self.spacing_m * np.arange(self.nx)
        ys = self.origin_y_m + self.spacing_m * np.arange(self.ny)
        return np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)

    def mesh(self) -> tuple[FloatArray, FloatArray]:
        xs, ys = self.axes()
        gx, gy = np.meshgrid(xs, ys)  # shape (ny, nx); flatten → x fastest (vtkImageData order)
        return np.asarray(gx, dtype=float), np.asarray(gy, dtype=float)

    def node_index(self, x: float, y: float) -> tuple[int, int] | None:
        fx = (x - self.origin_x_m) / self.spacing_m
        fy = (y - self.origin_y_m) / self.spacing_m
        ix, iy = round(fx), round(fy)
        if abs(fx - ix) > 1e-9 or abs(fy - iy) > 1e-9 or not (0 <= ix < self.nx and 0 <= iy < self.ny):
            return None
        return ix, iy

    def geometry(self, z_m: float, crs: str) -> dict[str, Any]:
        return {
            "type": "image",
            "dimensions": [self.nx, self.ny, 1],
            "origin": [self.origin_x_m, self.origin_y_m, z_m],
            "spacing": [self.spacing_m, self.spacing_m, 1.0],
            "direction": [1, 0, 0, 0, 1, 0, 0, 0, 1],
            "crs": crs,
        }


DEFAULT_GRID = GridSpec()


@dataclass(frozen=True)
class DisplayFrame:
    """Placement of the conceptual terrain/layers for a cluster: local origin (x0, y0) in the cluster CRS, a vertical
    shift and a gentle east-west tilt (m per m). Conceptual orientation only; the response model does not use it."""

    x0_m: float = 0.0
    y0_m: float = 0.0
    dz_m: float = 0.0
    slope_x: float = 0.0

    def grid(self) -> GridSpec:
        return GridSpec(origin_x_m=self.x0_m + DEFAULT_GRID.origin_x_m, origin_y_m=self.y0_m + DEFAULT_GRID.origin_y_m)

    def as_dict(self) -> dict[str, float]:
        return {"x0_m": self.x0_m, "y0_m": self.y0_m, "dz_m": self.dz_m, "slope_x": self.slope_x}

    @staticmethod
    def from_dict(d: dict[str, Any] | None) -> DisplayFrame:
        if not d:
            return DEFAULT_FRAME
        return DisplayFrame(float(d["x0_m"]), float(d["y0_m"]), float(d.get("dz_m", 0.0)), float(d.get("slope_x", 0.0)))


DEFAULT_FRAME = DisplayFrame()


@dataclass
class FieldBundle:
    manifest: dict[str, Any]
    arrays: dict[str, np.ndarray]

    def binary(self) -> bytes:
        return b"".join(
            np.ascontiguousarray(self.arrays[a["name"]], dtype="<f4").tobytes() for a in self.manifest["arrays"]
        )


def _array_meta(
    arrays: dict[str, FloatArray], units: dict[str, str]
) -> tuple[list[dict[str, Any]], dict[str, np.ndarray]]:
    metas, out, offset = [], {}, 0
    for name, values in arrays.items():
        f32 = np.ascontiguousarray(values.reshape(-1), dtype="<f4")
        raw = f32.tobytes()
        metas.append(
            {
                "name": name,
                "dtype": "float32",
                "components": 1,
                "units": units[name],
                "byte_offset": offset,
                "byte_length": len(raw),
                "range": [float(f32.min()), float(f32.max())],
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
        )
        out[name] = f32
        offset += len(raw)
    return metas, out


def _field_id(*parts: str) -> str:
    return "fld_" + hashlib.sha256("|".join(parts).encode()).hexdigest()[:24]


def _theis_params(scenario: ResponseScenario) -> tuple[float, float]:
    if scenario.response_method != "theis_t0":
        raise ValueError(f"field generation for response method {scenario.response_method} is not implemented in M1")
    p = scenario.parameters
    return float(p["transmissivity_m2_per_day"]), float(p["storativity"])


def _operator_at(
    problem: PlanningProblem, scenario: ResponseScenario, q: FloatArray, x: FloatArray, y: FloatArray
) -> tuple[FloatArray, FloatArray]:
    """Plan drawdown and connection adjustment at points (x, y) for pumping q, using the T0 operator."""
    t, s = _theis_params(scenario)
    plan = np.zeros_like(x, dtype=float)
    conn = np.zeros_like(x, dtype=float)
    hyp = scenario.parameters.get("connection_hypothesis") or {}
    for i, w in enumerate(problem.wells):
        if q[i] == 0:
            continue
        r = np.maximum(np.hypot(x - w.x_m, y - w.y_m), DEFAULT_WELL_RADIUS_M)
        plan += q[i] * theis_alpha(r, t, s)
        if hyp.get("status") == "expert_assumed" and hyp.get("pumping_well_id") == w.well_id:
            rec = next(rr for rr in problem.receptors if rr.receptor_id == hyp["receptor_id"])
            r_rec = max(math.hypot(rec.x_m - w.x_m, rec.y_m - w.y_m), DEFAULT_WELL_RADIUS_M)
            extra_at_receptor = (float(hyp["multiplier"]) - 1.0) * float(theis_alpha(r_rec, t, s)) * q[i]
            sigma = float(hyp.get("footprint_radius_m", 60.0))
            d2 = (x - rec.x_m) ** 2 + (y - rec.y_m) ** 2
            conn += extra_at_receptor * np.exp(-d2 / (2.0 * sigma * sigma))
    return plan, conn


def _baseline_at(problem: PlanningProblem, x: FloatArray, y: FloatArray) -> FloatArray:
    recs = [r for r in problem.receptors if r.baseline_drawdown_m is not None]
    if not recs:
        return np.zeros_like(x, dtype=float)
    num = np.zeros_like(x, dtype=float)
    den = np.zeros_like(x, dtype=float)
    exact = np.full(x.shape, np.nan)
    for r in recs:
        d2 = (x - r.x_m) ** 2 + (y - r.y_m) ** 2
        on = d2 < 1e-12
        exact[on] = float(r.baseline_drawdown_m)  # type: ignore[arg-type]
        w = 1.0 / np.where(on, 1.0, d2)
        num += w * float(r.baseline_drawdown_m)  # type: ignore[arg-type]
        den += w
    out = num / den
    return np.where(np.isnan(exact), out, exact)


def receptor_drawdown_from_coefficients(
    problem: PlanningProblem, scenario: ResponseScenario, q: FloatArray
) -> FloatArray:
    return problem.baseline() + problem.scenario_alpha(scenario) @ q


def drawdown_components(
    problem: PlanningProblem, scenario: ResponseScenario, q: FloatArray, grid: GridSpec = DEFAULT_GRID
) -> dict[str, FloatArray]:
    gx, gy = grid.mesh()
    plan, conn = _operator_at(problem, scenario, q, gx, gy)
    base = _baseline_at(problem, gx, gy)
    return {
        "drawdown_m": base + plan + conn,
        "plan_drawdown_m": plan,
        "connection_adjustment_m": conn,
        "baseline_m": base,
    }


def consistency_check(
    problem: PlanningProblem,
    scenario: ResponseScenario,
    q: FloatArray,
    field_values: FloatArray,
    grid: GridSpec = DEFAULT_GRID,
) -> dict[str, Any]:
    """T-RESP-04: field at each checkable receptor node vs s0 + α q (optimizer coefficients)."""
    expected = receptor_drawdown_from_coefficients(problem, scenario, q)
    rows: list[dict[str, Any]] = []
    worst = 0.0
    for j, rec in enumerate(problem.receptors):
        if rec.baseline_drawdown_m is None:
            rows.append({"receptor_id": rec.receptor_id, "status": "unchecked"})
            continue
        node = grid.node_index(rec.x_m, rec.y_m)
        if node is None:
            rows.append({"receptor_id": rec.receptor_id, "status": "not_on_grid"})
            worst = math.inf
            continue
        ix, iy = node
        got = float(field_values.reshape(grid.ny, grid.nx)[iy, ix])
        err = abs(got - float(expected[j]))
        worst = max(worst, err)
        rows.append(
            {
                "receptor_id": rec.receptor_id,
                "field_m": got,
                "coefficient_m": float(expected[j]),
                "abs_error_m": err,
                "status": "pass" if err <= CONSISTENCY_TOLERANCE_M else "fail",
            }
        )
    return {
        "test": "T-RESP-04",
        "tolerance_m": CONSISTENCY_TOLERANCE_M,
        "max_abs_error_m": worst,
        "passed": worst <= CONSISTENCY_TOLERANCE_M,
        "receptors": rows,
    }


def _provenance(
    plan_id: str,
    scenario: ResponseScenario | None,
    scenario_set: ScenarioSet | None,
    labels: list[str],
    limitations: list[str],
    method: str,
) -> dict[str, Any]:
    return {
        "run_id": plan_id,
        "plan_id": plan_id,
        "scenario_id": scenario.scenario_id if scenario else None,
        "scenario_set_id": scenario_set.set_id if scenario_set else None,
        "response_method": method,
        "model_version": MODEL_VERSION,
        "engine_version": ENGINE_VERSION,
        "random_seed": scenario.random_seed if scenario else None,
        "labels": labels,
        "limitations": limitations,
    }


DRAWDOWN_LIMITATIONS = [
    "depth-averaged analytical (Theis T0) surface; no layering, fractures or boundaries",
    "weekly end-of-period drawdown; no carry-over between weeks",
    "baseline interpolated between receptors (inverse-distance); exact only at receptors",
    "expert-assumed connection effect is exact at its receptor and schematic elsewhere",
    "values near pumping wells are evaluated at a 0.1 m well radius",
]


def _field_class(scenarios: Any) -> str:
    """Field data class: software_test when every input scenario is a benchmark value; derived otherwise."""
    classes = {sc.data_class for sc in scenarios}
    return "software_test" if classes == {"software_test"} else "derived"


def drawdown_surface(
    problem: PlanningProblem,
    scenario: ResponseScenario,
    scenario_set: ScenarioSet,
    q: FloatArray,
    plan_id: str,
    water_table_masl: float,
    crs: str,
    grid: GridSpec = DEFAULT_GRID,
) -> FieldBundle:
    comps = drawdown_components(problem, scenario, q, grid)
    check = consistency_check(problem, scenario, q, comps["drawdown_m"], grid)
    # Re-check on the float32 values actually transmitted to the browser.
    f32 = comps["drawdown_m"].astype("<f4").astype(float)
    check_f32 = consistency_check(problem, scenario, q, f32, grid)
    metas, arrays = _array_meta(comps, dict.fromkeys(comps, "m"))
    limits: list[dict[str, Any]] = [
        {"value": float(r.protected_limit_m), "label": f"{r.name} limit"}
        for r in problem.receptors
        if r.protected_limit_m is not None
    ]
    manifest = {
        "kfb_version": KFB_VERSION,
        "field_id": _field_id("drawdown", plan_id, scenario.scenario_id, str(grid)),
        "kind": "drawdown_surface",
        "data_class": _field_class([scenario]),
        "geometry": grid.geometry(water_table_masl, crs),
        "arrays": metas,
        "display_array": "drawdown_m",
        "provenance": _provenance(
            plan_id,
            scenario,
            scenario_set,
            ["depth-averaged", "analytical", scenario.data_class],
            DRAWDOWN_LIMITATIONS,
            scenario.response_method,
        ),
        "legend": {
            "colormap": "cividis",
            "units": "m",
            "title": "Modelled drawdown (depth-averaged)",
            "display_range": [0.0, max(limits, key=lambda x: x["value"])["value"] * 2.5 if limits else 1.0],
            "reference_lines": limits,
        },
        "receptor_probes": check["receptors"],
        "consistency": {
            "float64": {k: v for k, v in check.items() if k != "receptors"},
            "float32": {k: v for k, v in check_f32.items() if k != "receptors"},
        },
    }
    return FieldBundle(manifest, arrays)


def drawdown_envelope(
    problem: PlanningProblem,
    scenario_set: ScenarioSet,
    q: FloatArray,
    plan_id: str,
    water_table_masl: float,
    crs: str,
    grid: GridSpec = DEFAULT_GRID,
) -> FieldBundle:
    stack = []
    checks = []
    for sc in scenario_set.scenarios:
        total = drawdown_components(problem, sc, q, grid)["drawdown_m"]
        checks.append(consistency_check(problem, sc, q, total, grid))
        stack.append(total)
    arr = np.stack(stack)
    comps = {"drawdown_max_m": arr.max(axis=0), "drawdown_min_m": arr.min(axis=0)}
    metas, arrays = _array_meta(comps, dict.fromkeys(comps, "m"))
    worst = max(c["max_abs_error_m"] for c in checks)
    limits: list[dict[str, Any]] = [
        {"value": float(r.protected_limit_m), "label": f"{r.name} limit"}
        for r in problem.receptors
        if r.protected_limit_m is not None
    ]
    manifest = {
        "kfb_version": KFB_VERSION,
        "field_id": _field_id("envelope", plan_id, scenario_set.set_id, str(grid)),
        "kind": "drawdown_envelope",
        "data_class": _field_class(scenario_set.scenarios),
        "geometry": grid.geometry(water_table_masl, crs),
        "arrays": metas,
        "display_array": "drawdown_max_m",
        "provenance": _provenance(
            plan_id,
            None,
            scenario_set,
            ["depth-averaged", "analytical", f"max/min over {len(stack)} scenarios"],
            DRAWDOWN_LIMITATIONS,
            "theis_t0",
        ),
        "legend": {
            "colormap": "cividis",
            "units": "m",
            "title": f"Worst modelled drawdown over {len(stack)} scenarios",
            "display_range": [0.0, max(limits, key=lambda x: x["value"])["value"] * 2.5 if limits else 1.0],
            "reference_lines": limits,
        },
        "consistency": {
            "float64": {
                "test": "T-RESP-04",
                "tolerance_m": CONSISTENCY_TOLERANCE_M,
                "max_abs_error_m": worst,
                "passed": worst <= CONSISTENCY_TOLERANCE_M,
                "scenarios_checked": len(checks),
            }
        },
    }
    return FieldBundle(manifest, arrays)


def difference_surface(
    problem: PlanningProblem,
    scenario: ResponseScenario,
    scenario_set: ScenarioSet,
    q_a: FloatArray,
    q_b: FloatArray,
    plan_a: str,
    plan_b: str,
    water_table_masl: float,
    crs: str,
    grid: GridSpec = DEFAULT_GRID,
) -> FieldBundle:
    a = drawdown_components(problem, scenario, q_a, grid)["drawdown_m"]
    b = drawdown_components(problem, scenario, q_b, grid)["drawdown_m"]
    diff = a - b
    expected = problem.scenario_alpha(scenario) @ (np.asarray(q_a) - np.asarray(q_b))
    worst = 0.0
    for j, rec in enumerate(problem.receptors):
        node = grid.node_index(rec.x_m, rec.y_m)
        if node is not None and rec.baseline_drawdown_m is not None:
            worst = max(worst, abs(float(diff.reshape(grid.ny, grid.nx)[node[1], node[0]]) - float(expected[j])))
    metas, arrays = _array_meta({"difference_m": diff}, {"difference_m": "m"})
    span = float(np.max(np.abs(diff))) if diff.size else 1.0
    manifest = {
        "kfb_version": KFB_VERSION,
        "field_id": _field_id("difference", plan_a, plan_b, scenario.scenario_id, str(grid)),
        "kind": "difference_surface",
        "data_class": _field_class([scenario]),
        "geometry": grid.geometry(water_table_masl, crs),
        "arrays": metas,
        "display_array": "difference_m",
        "provenance": {
            **_provenance(
                plan_a,
                scenario,
                scenario_set,
                ["depth-averaged", "analytical", "A − B"],
                DRAWDOWN_LIMITATIONS,
                scenario.response_method,
            ),
            "plan_b_id": plan_b,
        },
        "legend": {
            "colormap": "kuan-diverging",
            "units": "m",
            "title": "Drawdown difference A − B",
            "display_range": [-span, span],
            "reference_lines": [],
        },
        "consistency": {
            "float64": {
                "test": "T-RESP-04 (difference)",
                "tolerance_m": CONSISTENCY_TOLERANCE_M,
                "max_abs_error_m": worst,
                "passed": worst <= CONSISTENCY_TOLERANCE_M,
            }
        },
    }
    return FieldBundle(manifest, arrays)


# --------------------------------------------------------------------------- conceptual terrain and geology

CONCEPTUAL_LABEL = (
    "Conceptual layering for orientation only: not interpreted from boreholes and not used by "
    "the Phase 1 response model"
)


def _ground(x: FloatArray, y: FloatArray) -> FloatArray:
    return 603.0 + 3.5 * np.sin(x / 260.0) + 2.5 * np.cos(y / 210.0) + 0.004 * (x - 300.0) + 0.003 * (y - 100.0)


def _layers(x: FloatArray, y: FloatArray, frame: DisplayFrame = DEFAULT_FRAME) -> dict[str, FloatArray]:
    x = x - frame.x0_m
    y = y - frame.y0_m
    ground = _ground(x, y) + frame.dz_m + frame.slope_x * (x - 260.0)
    base_sap = ground - (14.0 + 4.0 * np.sin((x + y) / 340.0) + 2.0 * np.cos(x / 150.0))
    base_fis = base_sap - (24.0 + 6.0 * np.cos((x - y) / 400.0) + 3.0 * np.sin(y / 180.0))
    water_table = ground - (9.0 + 1.5 * np.sin(x / 300.0) + 1.0 * np.cos(y / 260.0))
    return {
        "ground_masl": ground,
        "base_saprolite_masl": base_sap,
        "base_fissured_masl": base_fis,
        "water_table_masl": water_table,
    }


def terrain_and_layers(crs: str, grid: GridSpec = DEFAULT_GRID, frame: DisplayFrame = DEFAULT_FRAME) -> FieldBundle:
    gx, gy = grid.mesh()
    comps = _layers(gx, gy, frame)
    metas, arrays = _array_meta(comps, dict.fromkeys(comps, "m_asl"))
    manifest = {
        "kfb_version": KFB_VERSION,
        "field_id": _field_id("layers", str(grid)),
        "kind": "conceptual_layers",
        "data_class": "conceptual",
        "geometry": grid.geometry(0.0, crs),
        "arrays": metas,
        "display_array": "ground_masl",
        "provenance": {
            "run_id": None,
            "response_method": None,
            "model_version": MODEL_VERSION,
            "engine_version": ENGINE_VERSION,
            "random_seed": None,
            "labels": ["conceptual"],
            "limitations": [CONCEPTUAL_LABEL],
        },
        "legend": {
            "colormap": "geology",
            "units": "m_asl",
            "title": "Conceptual layers (orientation only)",
            "units_list": [
                {"code": "SAP", "name": "Weathered zone / saprolite"},
                {"code": "FIS", "name": "Fissured (fractured) layer"},
                {"code": "BAS", "name": "Less-weathered basement"},
            ],
        },
    }
    return FieldBundle(manifest, arrays)


def water_table_at(x: float, y: float, frame: DisplayFrame = DEFAULT_FRAME) -> float:
    return float(_layers(np.array([x]), np.array([y]), frame)["water_table_masl"][0])


def ground_at(x: float, y: float, frame: DisplayFrame = DEFAULT_FRAME) -> float:
    return float(_layers(np.array([x]), np.array([y]), frame)["ground_masl"][0])


def mean_water_table(grid: GridSpec = DEFAULT_GRID, frame: DisplayFrame = DEFAULT_FRAME) -> float:
    gx, gy = grid.mesh()
    return float(_layers(gx, gy, frame)["water_table_masl"].mean())


def synthetic_boreholes(problem: PlanningProblem) -> dict[str, Any]:
    """CALC-01 benchmark borehole logs at each well, sampled from the conceptual layers (consistent by construction)."""
    holes = []
    for k, w in enumerate(problem.wells):
        lay = {key: float(v[0]) for key, v in _layers(np.array([w.x_m]), np.array([w.y_m])).items()}
        ground = lay["ground_masl"]
        depth = float(w.total_depth_m or 90.0)
        sap = ground - lay["base_saprolite_masl"]
        fis = ground - lay["base_fissured_masl"]
        intervals: list[dict[str, Any]] = [
            {"from_mbgl": 0.0, "to_mbgl": 1.5, "unit_code": "SOI", "unit_name": "Soil / colluvium"},
            {"from_mbgl": 1.5, "to_mbgl": round(sap, 2), "unit_code": "SAP", "unit_name": "Weathered zone / saprolite"},
            {
                "from_mbgl": round(sap, 2),
                "to_mbgl": round(min(fis, depth), 2),
                "unit_code": "FIS",
                "unit_name": "Fissured (fractured) layer",
            },
        ]
        if depth > fis:
            intervals.append(
                {
                    "from_mbgl": round(fis, 2),
                    "to_mbgl": round(depth, 2),
                    "unit_code": "BAS",
                    "unit_name": "Less-weathered basement",
                }
            )
        rng = np.random.default_rng(1000 + k)  # deterministic benchmark markers
        strikes = sorted(float(round(v, 1)) for v in rng.uniform(sap + 2.0, min(fis, depth) - 1.0, size=2))
        holes.append(
            {
                "borehole_id": f"bh_{w.name}",
                "well_id": w.well_id,
                "name": w.name,
                "x_m": w.x_m,
                "y_m": w.y_m,
                "collar_masl": round(ground, 2),
                "total_depth_m": depth,
                "casing_depth_m": w.casing_depth_m,
                "pump_depth_m": w.pump_depth_m,
                "open_interval_mbgl": [w.casing_depth_m, depth],
                "static_water_level_mbgl": round(ground - lay["water_table_masl"], 2),
                "intervals": intervals,
                "water_strikes": [{"depth_mbgl": s, "note": "software-test water strike marker"} for s in strikes],
                "data_class": "software_test",
            }
        )
    return {
        "kind": "boreholes",
        "data_class": "software_test",
        "boreholes": holes,
        "limitations": [
            "software-test logs sampled from the conceptual layering; not field records",
            "water strikes are test markers, not observed inflows",
        ],
    }
