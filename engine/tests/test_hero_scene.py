"""The landing hero shows only engine outputs for the CALC-01 software-test benchmark (docs/LANDING_PAGE_AND_MOTION_SPEC.md §1)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from kuan_engine.synthetic.hero_scene import HERO_FORMAT, HERO_GRID, hero_scene_data

ASSET = Path(__file__).resolve().parents[2] / "apps" / "web" / "src" / "features" / "landing" / "hero-scene.json"


def test_committed_asset_matches_the_engine() -> None:
    assert ASSET.exists(), "missing hero-scene.json: run scripts/export_hero_scene.py"
    committed = json.loads(ASSET.read_text())
    fresh = json.loads(json.dumps(hero_scene_data()))
    assert committed == fresh, "hero-scene.json is stale: run scripts/export_hero_scene.py"


def test_hero_values_are_the_demo_plans() -> None:
    d = hero_scene_data()
    assert d["format"] == HERO_FORMAT
    assert [w["name"] for w in d["wells"]] == ["W1", "W2", "W3", "W4", "W5"]
    assert {w["data_class"] for w in d["wells"]} == {"software_test"}
    assert d["layers"]["data_class"] == "conceptual"
    assert d["plan"]["drawdown_data_class"] == "modelled"
    # The trade-off the hero shows: the robust plan curtails W2, which the deterministic plan pumps.
    w2 = d["wells"][1]
    assert w2["robust_pumping_m3_per_week"] == 0.0
    assert w2["robust_limited_by"] == "curtailed"
    assert w2["deterministic_pumping_m3_per_week"] > 500.0
    # In-sample: every receptor's worst case over the documented ensemble meets its limit, and both bind.
    assert d["plan"]["evaluation_label"] == "in_sample"
    for r in d["receptors"]:
        assert r["robust_worst_drawdown_m"] <= r["protected_limit_m"] + 1e-6
        assert r["binding"] is True


def test_conceptual_layer_order_and_well_depths() -> None:
    d = hero_scene_data()
    lay = d["layers"]
    ground, wt, sap, fis = (
        np.array(lay[k]) for k in ("ground_masl", "water_table_masl", "base_saprolite_masl", "base_fissured_masl")
    )
    n = HERO_GRID.nx * HERO_GRID.ny
    assert ground.size == wt.size == sap.size == fis.size == len(d["plan"]["drawdown_m"]) == n
    assert np.all(ground - lay["soil_thickness_m"] > wt)  # water table below the soil
    assert np.all(wt > sap)  # within the weathered zone
    assert np.all(sap > fis)
    assert np.all(fis > lay["bottom_masl"])
    for w in d["wells"]:
        assert w["collar_masl"] - w["total_depth_m"] > lay["bottom_masl"]
        assert 0 < w["casing_depth_m"] < w["pump_depth_m"] < w["total_depth_m"]


def test_drawdown_grid_agrees_with_the_optimizer_at_receptors() -> None:
    """Bilinear interpolation of the 25 m hero grid matches the optimizer's nominal receptor drawdown within 2 mm."""
    d = hero_scene_data()
    g = HERO_GRID
    dd = np.array(d["plan"]["drawdown_m"]).reshape(g.ny, g.nx)
    for r in d["receptors"]:
        fx = (r["x_m"] - g.origin_x_m) / g.spacing_m
        fy = (r["y_m"] - g.origin_y_m) / g.spacing_m
        ix, iy = int(fx), int(fy)
        tx, ty = fx - ix, fy - iy
        v = (
            dd[iy, ix] * (1 - tx) * (1 - ty)
            + dd[iy, ix + 1] * tx * (1 - ty)
            + dd[iy + 1, ix] * (1 - tx) * ty
            + dd[iy + 1, ix + 1] * tx * ty
        )
        assert abs(v - r["robust_nominal_drawdown_m"]) < 0.002, r["name"]
