"""Davanagere hybrid scenario cluster ``davanagere-hybrid-01`` (Jagalur–Harapanahalli setting, EPSG:32643).

Provenance, stated on every record (see data/davanagere/PROVENANCE.md):

* ``cited_prior`` — regional hydrogeological figures for Davanagere district as supplied by the team from CGWB/NAQUIM
  publications (two-tier weathered/fractured gneiss aquifer, depth ranges, specific yields, a 171 m²/day exploratory
  well transmissivity, district water-level range, stage of extraction). They were NOT verified against the original
  reports from this repository (the publication portal was unreachable from the build environment), and they are
  regional figures: none of them describes any well in this layout.
* ``hypothetical`` — the 500 m × 500 m layout: five farm borewells W1–W5, two protected receptors R1–R2, their
  coordinates, depths, logs, pumps, operating hours, crops and weekly demands. Coordinates are illustrative placements
  in the Davanagere taluk setting; they do not mark any real well or farm. Nothing here is a field record.
* ``derived`` — response coefficients α computed FORWARD with the Theis T0 operator from the cited parameter ranges and
  exact Euclidean distances in EPSG:32643 (no curve fitting), and every solver / EVSI output.

The response model inherits all T0 limitations (homogeneous, isotropic, confined, infinite aquifer); hard-rock aquifers
violate them. Results are not calibrated to any well and are not field-ready.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .domain import Demand, PlanningProblem, Receptor, ScenarioSet, Well
from .fields import DisplayFrame, ground_at, water_table_at
from .geology import Borehole, BoreholeInterval
from .response.scenarios import ConnectionHypothesis, theis_t0_set
from .voi import Candidate

CLUSTER_ID = "davanagere-hybrid-01"
PLANNING_ID = "psc_davanagere_week"
NAME = "Davanagere hybrid scenario cluster (Jagalur–Harapanahalli setting)"
CRS = "EPSG:32643"
VERTICAL_DATUM = "MSL_SOI"  # reduced levels above mean sea level (Survey of India), the convention of CGWB RL_MSL
NOTICE = (
    "Regional hydrogeological priors cited from CGWB/NAQUIM Davanagere reports, applied to a hypothetical 500 m farm "
    "layout; not calibrated to any well."
)
PARAMETER_NOTE = (
    "cited regional priors (CGWB/NAQUIM Davanagere, as supplied; not independently verified) applied to a "
    "hypothetical layout; not calibrated to any well"
)
LAYOUT_SOURCE = "hypothetical layout (illustrative; not a field record)"

# ------------------------------------------------------------------ cited regional priors (shown with their notes)
SOURCE_NOTE = (
    "As supplied by the team from CGWB / NAQUIM Davanagere district publications; title, year and page to be confirmed "
    "against the original before external use. Not independently verified in this repository."
)
REGIONAL_PRIORS: tuple[dict[str, Any], ...] = (
    {
        "key": "aquifer_system",
        "label": "Aquifer system",
        "value": "Two-tier weathered and fractured Peninsular Gneiss / schist",
        "unit": None,
        "source": SOURCE_NOTE,
    },
    {
        "key": "aq1_weathered",
        "label": "Aq-I weathered zone (saprolite)",
        "value": "5.7–36.7 m bgl; specific yield ≈ 0.02",
        "unit": "m bgl; –",
        "source": SOURCE_NOTE,
    },
    {
        "key": "aq2_fractured",
        "label": "Aq-II fractured basement",
        "value": "22–200 m bgl (about 80 % of fractures at 50–200 m); specific yield ≈ 0.002",
        "unit": "m bgl; –",
        "source": SOURCE_NOTE,
    },
    {
        "key": "depth_to_water_premonsoon",
        "label": "District pre-monsoon depth to water",
        "value": "1.50–14.84 m bgl",
        "unit": "m bgl",
        "source": SOURCE_NOTE,
    },
    {
        "key": "stage_of_extraction",
        "label": "Stage of groundwater extraction (two assessments)",
        "value": "85.65 % (CGWB 2025 compilation, Davanagere assessment unit, Semi-Critical; project register S1, cited) "
        "and 91 % (2009 excerpt as supplied). Regional indicators, not well-level evidence.",
        "unit": "%",
        "source": "Project register S1 (CGWB 2025 assessment) and the team-supplied 2009 excerpt; not independently verified.",
    },
    {
        "key": "harapanahalli_borewells",
        "label": "Harapanahalli irrigation borewells",
        "value": "6,376",
        "unit": "count",
        "source": SOURCE_NOTE,
    },
    {
        "key": "nallur_transmissivity",
        "label": "Channagiri (Nallur) exploratory well transmissivity",
        "value": "171",
        "unit": "m²/day",
        "source": SOURCE_NOTE,
    },
    {
        "key": "jagalur_yield",
        "label": "Jagalur well yields",
        "value": "1–5 l/s (low-yield hard rock)",
        "unit": "l/s",
        "source": SOURCE_NOTE,
    },
)

# Ensemble grid: 171 m²/day is the cited exploratory-well value; 20 and 60 m²/day are grid points chosen by the team
# inside the cited range (low-yield Jagalur rock up to the Nallur well). S spans the cited Aq-II (0.002) to Aq-I (0.02)
# specific yields, used as effective storativity priors (an approximation for a weathered/fractured water-table aquifer).
OPTIMIZATION_T = (20.0, 60.0, 171.0)
OPTIMIZATION_S = (0.002, 0.005, 0.02)
STRESS_T = (10.0,)  # below the ensemble's lowest T: an out-of-set stress test, not a cited value
STRESS_S = (0.002, 0.005)
NOMINAL = (60.0, 0.005, "H1")
DELIVERY_FACTOR = 0.85
ALLOWED_HOURS_PER_WEEK = 49.0  # assumption: 7 h/day of three-phase farm power (hypothetical schedule)

H1 = ConnectionHypothesis("H1", "isotropic weathered/fractured matrix (no preferential path)")
H2 = ConnectionHypothesis(
    "H2",
    "expert-assumed NE–SW fracture coupling W2→R2 (coefficient ×1.8)",
    pumping_well_id="dvg_W2",
    receptor_id="dvg_R2",
    multiplier=1.8,
)

# ------------------------------------------------------------------ hypothetical layout
ACRE_M2 = 4046.8564224
# (id, name, x, y, crop, area ac, crop water use mm/day (assumption), pump HP, pump rate m³/h, total depth, casing,
#  pump depth, water strikes m bgl)
_WELLS: tuple[tuple[Any, ...], ...] = (
    ("dvg_W1", "W1", 598450.0, 1598930.0, "Maize", 2.0, 5.0, 5.0, 7.0, 120.0, 24.0, 90.0, (62.0, 88.0)),
    ("dvg_W2", "W2", 598700.0, 1599250.0, "Arecanut", 2.5, 4.5, 7.5, 10.0, 165.0, 28.0, 130.0, (71.0, 135.0)),
    ("dvg_W3", "W3", 598520.0, 1599380.0, "Paddy", 1.8, 8.0, 7.5, 10.0, 95.0, 22.0, 70.0, (58.0, 74.0)),
    ("dvg_W4", "W4", 598860.0, 1599020.0, "Sugarcane", 2.2, 7.0, 7.5, 10.0, 140.0, 26.0, 110.0, (66.0, 112.0)),
    (
        "dvg_W5",
        "W5",
        598780.0,
        1598950.0,
        "Horticulture / vegetables",
        1.5,
        5.0,
        5.0,
        6.5,
        110.0,
        25.0,
        85.0,
        (60.0, 81.0),
    ),
)
# (id, name, kind, x, y, RL_MSL of the ground, static depth to water m bgl, allowed extra drawdown m)
_RECEPTORS: tuple[tuple[Any, ...], ...] = (
    ("dvg_R1", "R1", "domestic_well", 598420.0, 1599110.0, 594.2, 12.40, 0.55),
    ("dvg_R2", "R2", "community_source", 598890.0, 1599340.0, 589.8, 14.20, 0.45),
)
WEATHERED_BASE_MBGL = 30.0  # Aq-I base in the hypothetical logs (inside the cited 5.7–36.7 m range)


def _frame() -> DisplayFrame:
    """Place the conceptual terrain so that its ground passes through the stated RL_MSL of R1 and R2."""
    (_, _, _, x1, y1, z1, _, _), (_, _, _, x2, y2, z2, _, _) = _RECEPTORS
    x0, y0 = x1 - 260.0, y1 - 260.0
    base = DisplayFrame(x0, y0)
    g1, g2 = ground_at(x1, y1, base), ground_at(x2, y2, base)
    slope = ((z2 - z1) - (g2 - g1)) / (x2 - x1)
    return DisplayFrame(x0, y0, z1 - g1, slope)


FRAME = _frame()


def crop_demand_m3_per_week(area_ac: float, water_use_mm_per_day: float) -> float:
    """Hypothetical weekly crop water demand: area × daily crop water use × 7 days (no rainfall credit)."""
    return round(area_ac * ACRE_M2 * water_use_mm_per_day / 1000.0 * 7.0, 1)


def wells() -> tuple[Well, ...]:
    return tuple(
        Well(
            well_id=wid,
            name=name,
            x_m=x,
            y_m=y,
            ground_elevation_masl=round(ground_at(x, y, FRAME), 2),
            total_depth_m=depth,
            casing_depth_m=casing,
            pump_depth_m=pump,
            pump_rate_m3_per_h=rate,
            allowed_hours_per_week=ALLOWED_HOURS_PER_WEEK,
            owner_alias=f"Participant {name[1:]}",
            data_class="hypothetical",
        )
        for wid, name, x, y, _crop, _ac, _mm, _hp, rate, depth, casing, pump, _ws in _WELLS
    )


def receptors() -> tuple[Receptor, ...]:
    return tuple(
        Receptor(
            receptor_id=rid,
            name=name,
            kind=kind,
            x_m=x,
            y_m=y,
            baseline_drawdown_m=0.0,
            protected_limit_m=limit,
            threshold_source=(
                f"hypothetical limit: {limit:.2f} m of pumping-induced drawdown below an assumed static level of "
                f"{depth:.2f} m bgl (i.e. {depth + limit:.2f} m bgl), set inside the cited district pre-monsoon range "
                "1.50–14.84 m bgl; not a regulatory or field-validated threshold"
            ),
            data_class="hypothetical",
        )
        for rid, name, kind, x, y, _rl, depth, limit in _RECEPTORS
    )


def demands() -> tuple[Demand, ...]:
    return tuple(
        Demand(
            well_id=wid,
            demand_m3_per_week=crop_demand_m3_per_week(ac, mm),
            delivery_factor=DELIVERY_FACTOR,
            source=f"hypothetical schedule: {crop}, {ac:g} ac at an assumed {mm:g} mm/day crop water use (not metered)",
            data_class="hypothetical",
        )
        for wid, _n, _x, _y, crop, ac, mm, *_rest in _WELLS
    )


@dataclass(frozen=True, eq=False)
class HybridCluster:
    cluster_id: str
    name: str
    crs: str
    vertical_datum: str
    problem: PlanningProblem
    optimization_set: ScenarioSet
    stress_set: ScenarioSet
    frame: DisplayFrame


def hybrid_cluster() -> HybridCluster:
    ws, rs = wells(), receptors()
    problem = PlanningProblem(wells=ws, demands=demands(), receptors=rs)
    common: dict[str, Any] = {
        "calibration_status": "cited_prior",
        "data_class": "derived",
        "parameter_note": PARAMETER_NOTE,
    }
    opt = theis_t0_set(
        "rss_davanagere_priors",
        "Davanagere prior ensemble: T {20, 60, 171} m²/day × S {0.002, 0.005, 0.02} × connection hypothesis (18)",
        "optimization",
        ws,
        rs,
        OPTIMIZATION_T,
        OPTIMIZATION_S,
        (H1, H2),
        nominal=NOMINAL,
        **common,
    )
    stress = theis_t0_set(
        "rss_davanagere_stress",
        "Out-of-set stress scenarios: T = 10 m²/day (below the ensemble's lowest T)",
        "stress",
        ws,
        rs,
        STRESS_T,
        STRESS_S,
        (H1, H2),
        **common,
    )
    return HybridCluster(CLUSTER_ID, NAME, CRS, VERTICAL_DATUM, problem, opt, stress, FRAME)


def layout_records() -> dict[str, Any]:
    """Crops, pump power and receptor static levels of the hypothetical layout (shown alongside the model inputs)."""
    return {
        "data_class": "hypothetical",
        "footprint_m": [500.0, 500.0],
        "wells": [
            {
                "well_id": wid,
                "name": name,
                "crop": crop,
                "area_ac": ac,
                "crop_water_use_mm_per_day": mm,
                "pump_hp": hp,
                "pump_rate_m3_per_h": rate,
            }
            for wid, name, _x, _y, crop, ac, mm, hp, rate, *_rest in _WELLS
        ],
        "receptors": [
            {
                "receptor_id": rid,
                "name": name,
                "ground_rl_msl_m": rl,
                "static_depth_mbgl": depth,
                "allowed_drawdown_m": lim,
            }
            for rid, name, _k, _x, _y, rl, depth, lim in _RECEPTORS
        ],
        "notes": [
            LAYOUT_SOURCE,
            "crop water use rates and operating hours are assumptions for a pre-monsoon week (no rainfall credit)",
            "pump rates assumed for 5–7.5 HP submersible pumps; not nameplate or metered values",
        ],
    }


def hypothetical_logs() -> list[Borehole]:
    """Hypothetical lithology logs at W1–W5 (Aq-I weathered gneiss to 30 m; fractured gneiss below with water
    strikes inside the cited 50–200 m fracture band). Source type ``hypothetical``: not field logs."""
    out = []
    for _wid, name, x, y, _crop, _ac, _mm, _hp, _rate, depth, _casing, _pump, strikes in _WELLS:
        base_fis = depth - 15.0
        mid = round((strikes[0] + strikes[1]) / 2.0, 1)
        ivs = (
            BoreholeInterval(0.0, 1.5, "SOIL", "hypothetical", 0.0, weathering_class="W6"),
            BoreholeInterval(1.5, WEATHERED_BASE_MBGL, "SAP", "hypothetical", 0.0, weathering_class="W5"),
            BoreholeInterval(
                WEATHERED_BASE_MBGL,
                mid,
                "FIS",
                "hypothetical",
                0.0,
                weathering_class="W3",
                fracture_observed=None,
                water_strike_depth_m=strikes[0],
            ),
            BoreholeInterval(
                mid,
                base_fis,
                "FIS",
                "hypothetical",
                0.0,
                weathering_class="W3",
                fracture_observed=None,
                water_strike_depth_m=strikes[1],
            ),
            BoreholeInterval(base_fis, depth, "BAS", "hypothetical", 0.0, weathering_class="W2"),
        )
        out.append(
            Borehole(
                borehole_id=f"bh_dvg_{name}",
                name=f"{name} (hypothetical log)",
                x=x,
                y=y,
                crs=CRS,
                ground_elevation_m=round(ground_at(x, y, FRAME), 2),
                vertical_datum=VERTICAL_DATUM,
                total_depth_m=depth,
                intervals=ivs,
            )
        )
    return out


def voi_candidates() -> list[Candidate]:
    """Documented investigation for the hypothetical layout; KUAN adds generated loggers and tests itself."""
    return [
        Candidate(
            action_id="dvg_D1",
            kind="pumping_test",
            label="D1: controlled pumping test at W2, observe R2 (24 h, 100 m³/day)",
            well_id="dvg_W2",
            receptor_id="dvg_R2",
            origin="documented",
            addresses="W2→R2 response and the expert-assumed NE–SW fracture coupling H2",
        ),
    ]


UNIT_NAMES = {
    "SOIL": ("SOI", "Soil / colluvium"),
    "SAP": ("SAP", "Weathered zone / saprolite (Aq-I)"),
    "FIS": ("FIS", "Fractured gneiss (Aq-II)"),
    "BAS": ("BAS", "Less-fractured gneiss"),
}


def borehole_features() -> dict[str, Any]:
    """The hypothetical logs in the 3D feature form used by the workspace scene (collars on the display terrain)."""
    by_name = {w[1]: w for w in _WELLS}
    holes = []
    for bh in hypothetical_logs():
        name = bh.name.split(" ")[0]
        w = by_name[name]
        merged: list[dict[str, Any]] = []
        for iv in bh.intervals:
            code, unit = UNIT_NAMES[iv.lithology_code]
            if merged and merged[-1]["unit_code"] == code:
                merged[-1]["to_mbgl"] = iv.to_depth_m
            else:
                merged.append(
                    {"from_mbgl": iv.from_depth_m, "to_mbgl": iv.to_depth_m, "unit_code": code, "unit_name": unit}
                )
        ground = float(bh.ground_elevation_m or 0.0)
        holes.append(
            {
                "borehole_id": bh.borehole_id,
                "well_id": w[0],
                "name": name,
                "x_m": bh.x,
                "y_m": bh.y,
                "collar_masl": ground,
                "total_depth_m": bh.total_depth_m,
                "casing_depth_m": w[10],
                "pump_depth_m": w[11],
                "open_interval_mbgl": [w[10], bh.total_depth_m],
                "static_water_level_mbgl": round(ground - water_table_at(bh.x, bh.y, FRAME), 2),
                "intervals": merged,
                "water_strikes": [
                    {"depth_mbgl": s, "note": "hypothetical water strike (illustrative; not an observed inflow)"}
                    for s in w[12]
                ],
                "data_class": "hypothetical",
            }
        )
    return {
        "kind": "boreholes",
        "data_class": "hypothetical",
        "boreholes": holes,
        "limitations": [
            "hypothetical logs placed in the cited two-tier weathered/fractured gneiss profile; not field records",
            "water strikes are illustrative depths inside the cited fracture band, not observed inflows",
        ],
    }
