"""Phase 2 foundation: borehole interval rules, strict CRS / vertical-datum rules and the sample-density gate.

All coordinates below are arbitrary test values, not real borehole or farm locations.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from kuan_engine.geology import (
    MIN_SAMPLES,
    SYNTHETIC_FRAME,
    Borehole,
    BoreholeInterval,
    InterpolationBlocked,
    interpolation_gate,
    parse_crs,
    require_interpolation,
    validate_borehole,
    validate_cluster_boreholes,
)

UTM = "EPSG:32643"


def _iv(f: float, t: float, code: str = "SAP", src: str = "observed", **kw: object) -> BoreholeInterval:
    return BoreholeInterval(f, t, code, src, kw.pop("confidence", 0.8), **kw)  # type: ignore[arg-type]


def _bh(**kw: object) -> Borehole:
    base = Borehole(
        borehole_id="bh_1",
        name="Test borehole",
        x=500_000.0,
        y=1_600_000.0,
        crs=UTM,
        ground_elevation_m=600.0,
        vertical_datum="EGM2008",
        total_depth_m=60.0,
        intervals=(
            _iv(0.0, 2.0, "SOIL", weathering_class="W6"),
            _iv(2.0, 18.0, "SAP", weathering_class="W5"),
            _iv(18.0, 35.0, "FIS", weathering_class="W3", fracture_observed=True, water_strike_depth_m=27.5),
            _iv(35.0, 60.0, "BAS", weathering_class="W1", fracture_observed=False),
        ),
    )
    return replace(base, **kw)  # type: ignore[arg-type]


def _rules(issues: list) -> set[str]:  # type: ignore[type-arg]
    return {i.rule_id for i in issues}


def _synthetic_bh(**kw: object) -> Borehole:
    ivs = (
        _iv(0.0, 10.0, "SAP", "software_test", confidence=1.0),
        _iv(10.0, 40.0, "BAS", "software_test", confidence=1.0),
    )
    return _bh(crs=SYNTHETIC_FRAME, x=120.0, y=80.0, vertical_datum="LOCAL_SYNTH", intervals=ivs, **kw)


# ------------------------------------------------------------------------------------------------ intervals


def test_valid_observed_log_has_no_issues() -> None:
    assert validate_borehole(_bh(), UTM) == []


def test_valid_synthetic_log_in_the_synthetic_frame() -> None:
    bh = _synthetic_bh()
    assert bh.is_software_test
    assert validate_borehole(bh, SYNTHETIC_FRAME) == []


@pytest.mark.parametrize(
    ("intervals", "rule", "field"),
    [
        ((), "V-BH-01", "intervals"),
        ((_iv(5.0, 5.0),), "V-BH-01", "intervals[0]"),  # from == to
        ((_iv(-1.0, 5.0),), "V-BH-01", "intervals[0]"),  # above ground
        ((_iv(0.0, 70.0),), "V-BH-01", "intervals[0]"),  # below total depth (60 m)
        ((_iv(0.0, 10.0), _iv(8.0, 20.0)), "V-BH-01", "intervals[1]"),  # overlap
        ((_iv(10.0, 20.0), _iv(0.0, 10.0)), "V-BH-01", "intervals[1]"),  # not sorted
        ((_iv(0.0, 10.0, "GRANITE"),), "V-BH-02", "intervals[0].lithology_code"),
        ((_iv(0.0, 10.0, weathering_class="W7"),), "V-BH-02", "intervals[0].weathering_class"),
        ((_iv(0.0, 10.0, water_strike_depth_m=12.0),), "V-BH-03", "intervals[0].water_strike_depth_m"),
        ((_iv(0.0, 10.0, src="guess"),), "V-BH-04", "intervals[0].source_type"),
        ((_iv(0.0, 10.0, confidence=1.5),), "V-BH-04", "intervals[0].confidence"),
        ((_iv(0.0, 10.0, confidence=float("nan")),), "V-BH-04", "intervals[0].confidence"),
        ((_iv(0.0, 10.0, src="interpreted"),), "V-BH-04", "intervals[0].interpreter_id"),
    ],
)
def test_interval_rules(intervals: tuple[BoreholeInterval, ...], rule: str, field: str) -> None:
    issues = validate_borehole(_bh(intervals=intervals), UTM)
    hit = [i for i in issues if i.rule_id == rule and i.field == field]
    assert hit and all(i.severity == "blocker" for i in hit), issues


def test_interpreted_interval_with_interpreter_is_accepted() -> None:
    ivs = (_iv(0.0, 10.0, src="interpreted", interpreter_id="int-07", confidence=0.6),)
    assert validate_borehole(_bh(intervals=ivs), UTM) == []


def test_gap_is_a_warning_not_a_blocker() -> None:
    issues = validate_borehole(_bh(intervals=(_iv(0.0, 10.0), _iv(12.0, 20.0))), UTM)
    assert [(i.rule_id, i.severity) for i in issues] == [("V-BH-05", "warning")]


def test_total_depth_must_be_positive() -> None:
    assert "V-BH-01" in _rules(validate_borehole(_bh(total_depth_m=0.0), UTM))


# ------------------------------------------------------------------------------------------------ CRS


def test_parse_crs() -> None:
    assert parse_crs("EPSG:32643") == 32643
    assert parse_crs(SYNTHETIC_FRAME) is None
    for bad in ("WGS84", "epsg:4326", "EPSG:", "", None):
        with pytest.raises(ValueError):
            parse_crs(bad)


@pytest.mark.parametrize(
    ("kw", "rule"),
    [
        ({"crs": ""}, "V-CRS-01"),  # missing
        ({"crs": "WGS84"}, "V-CRS-01"),  # not EPSG:<code>
        ({"crs": SYNTHETIC_FRAME, "vertical_datum": "EGM2008"}, "V-CRS-01"),  # synthetic frame, observed data
        ({"crs": "EPSG:32644"}, "V-CRS-02"),  # differs from the cluster CRS: no silent reprojection
        ({"crs": "EPSG:3857"}, "V-CRS-03"),  # unsupported
        ({"x": 50_000.0}, "V-CRS-03"),  # UTM easting out of range
        ({"x": float("inf")}, "V-CRS-03"),
    ],
)
def test_crs_rules(kw: dict[str, object], rule: str) -> None:
    assert rule in _rules(validate_borehole(_bh(**kw), UTM))


def test_crs_mismatch_is_never_reprojected() -> None:
    issues = validate_borehole(_bh(crs="EPSG:4326", x=75.9, y=14.5), UTM)
    mismatch = [i for i in issues if i.rule_id == "V-CRS-02"]
    assert len(mismatch) == 1 and "does not reproject" in mismatch[0].message


def test_geographic_axis_order_is_checked() -> None:
    assert validate_borehole(_bh(crs="EPSG:4326", x=75.9, y=14.5), "EPSG:4326") == []
    assert "V-CRS-03" in _rules(validate_borehole(_bh(crs="EPSG:4326", x=14.5, y=175.9), "EPSG:4326"))


# ------------------------------------------------------------------------------------------------ vertical datum


@pytest.mark.parametrize(
    "kw",
    [
        {"vertical_datum": None},  # elevation without datum
        {"vertical_datum": "NAVD88"},  # not in the controlled list
        {"vertical_datum": "LOCAL_SYNTH"},  # synthetic datum for observed data
        {"ground_elevation_m": float("nan")},
    ],
)
def test_vertical_datum_rules(kw: dict[str, object]) -> None:
    assert "V-VD-01" in _rules(validate_borehole(_bh(**kw), UTM))


def test_elevation_unknown_needs_no_datum() -> None:
    assert validate_borehole(_bh(ground_elevation_m=None, vertical_datum=None), UTM) == []


def test_cluster_rules_mixed_datums_and_duplicate_ids() -> None:
    a, b = _bh(borehole_id="bh_a"), _bh(borehole_id="bh_b", vertical_datum="MSL_SOI")
    assert "V-VD-02" in _rules(validate_cluster_boreholes([a, b], UTM))
    assert validate_cluster_boreholes([a, _bh(borehole_id="bh_c")], UTM) == []
    assert "V-BH-01" in _rules(validate_cluster_boreholes([a, _bh(borehole_id="bh_a")], UTM))


# ------------------------------------------------------------------------------------------------ density gate


def _grid(nx: int, ny: int, step: float = 100.0) -> np.ndarray:
    xs, ys = np.meshgrid(np.arange(nx) * step, np.arange(ny) * step)
    return np.column_stack([xs.ravel(), ys.ravel()])


def test_gate_blocks_below_thirty_samples() -> None:
    pts = _grid(6, 5)[:29]
    g = interpolation_gate(pts)
    assert not g.allowed and g.n_distinct == 29
    assert _rules(g.issues) == {"V-SD-01"}
    assert g.recommendation is not None and "discrete structural scenarios" in g.recommendation
    assert g.as_dict()["diagnostic_label"].startswith("Diagnostic")
    with pytest.raises(InterpolationBlocked):
        require_interpolation(pts)


def test_gate_allows_thirty_well_spread_samples() -> None:
    pts = _grid(6, 5)
    g = require_interpolation(pts, domain_xy=pts)
    assert g.allowed and g.n_distinct == MIN_SAMPLES == 30
    assert g.issues == [] and g.recommendation is None
    assert g.coverage_fraction == pytest.approx(1.0)


def test_duplicates_count_once() -> None:
    pts = np.vstack([_grid(6, 5)[:28], _grid(6, 5)[:2] + 1e-4])  # 30 rows, 28 distinct locations
    g = interpolation_gate(pts)
    assert g.n_samples == 30 and g.n_distinct == 28 and not g.allowed


def test_gate_blocks_collinear_samples() -> None:
    rng = np.random.default_rng(7)
    t = np.linspace(0.0, 3000.0, 40)
    pts = np.column_stack([t, 0.5 * t + rng.normal(0.0, 1.0, t.size)])  # along one road
    g = interpolation_gate(pts)
    assert not g.allowed and _rules(g.issues) == {"V-SD-02"}
    assert g.collinearity_ratio is not None and g.collinearity_ratio < 0.10


def test_gate_blocks_poor_coverage() -> None:
    pts = _grid(6, 5, step=10.0)  # 50 m × 40 m patch
    domain = np.array([[0.0, 0.0], [1000.0, 0.0], [1000.0, 1000.0], [0.0, 1000.0]])
    g = interpolation_gate(pts, domain)
    assert not g.allowed and _rules(g.issues) == {"V-SD-03"}
    assert g.coverage_fraction is not None and g.coverage_fraction < 0.01


def test_gate_handles_empty_and_non_finite_input() -> None:
    g = interpolation_gate(np.empty((0, 2)))
    assert not g.allowed and g.n_samples == 0
    pts = np.vstack([_grid(6, 5), [[np.nan, 1.0]]])
    assert interpolation_gate(pts).n_samples == 30


# ------------------------------------------------------------------------------------------------ cluster frame


@pytest.mark.parametrize(
    ("crs", "datum", "rule"),
    [
        (None, "EGM2008", "V-CRS-01"),
        ("KUAN-LOCAL-SYNTH", "EGM2008", "V-CRS-01"),  # reserved for the synthetic demo
        ("UTM43N", "EGM2008", "V-CRS-01"),
        ("EPSG:3857", "EGM2008", "V-CRS-03"),
        ("EPSG:32643", None, "V-VD-01"),
        ("EPSG:32643", "NAVD88", "V-VD-01"),
        ("EPSG:32643", "LOCAL_SYNTH", "V-VD-01"),
    ],
)
def test_cluster_frame_rules(crs: str | None, datum: str | None, rule: str) -> None:
    from kuan_engine.geology import validate_cluster_frame

    assert rule in _rules(validate_cluster_frame(crs, datum))


def test_cluster_frame_accepts_supported_epsg_and_datum() -> None:
    from kuan_engine.geology import validate_cluster_frame

    for crs in ("EPSG:4326", "EPSG:32643", "EPSG:32644"):
        assert validate_cluster_frame(crs, "EGM2008") == []


def test_borehole_datum_must_match_the_cluster_datum() -> None:
    issues = validate_cluster_boreholes([_bh(vertical_datum="MSL_SOI")], UTM, cluster_vertical_datum="EGM2008")
    assert [(i.rule_id, i.entity_id) for i in issues] == [("V-VD-02", "bh_1")]
    assert validate_cluster_boreholes([_bh()], UTM, cluster_vertical_datum="EGM2008") == []
    assert validate_cluster_boreholes([_bh(ground_elevation_m=None, vertical_datum=None)], UTM, "EGM2008") == []


def test_gate_status_field() -> None:
    assert interpolation_gate(_grid(6, 5)).as_dict()["status"] == "allowed"
    assert interpolation_gate(_grid(6, 5)[:29]).as_dict()["status"] == "blocked"


def test_legacy_synthetic_source_type_is_read_as_software_test() -> None:
    """Rows stored before the vocabulary change carry source_type 'synthetic'; they still validate (never emitted)."""
    ivs = (_iv(0.0, 10.0, "SAP", "synthetic", confidence=1.0), _iv(10.0, 40.0, "BAS", "synthetic", confidence=1.0))
    bh = _bh(crs=SYNTHETIC_FRAME, x=120.0, y=80.0, vertical_datum="LOCAL_SYNTH", intervals=ivs)
    assert bh.is_software_test
    assert validate_borehole(bh, SYNTHETIC_FRAME) == []
