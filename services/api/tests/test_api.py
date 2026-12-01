"""API integration tests (VALIDATION §5). Run on SQLite by default; also on PostgreSQL when KUAN_TEST_DATABASE_URL is set."""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine, text

from kuan_api.main import create_app
from kuan_api.settings import Settings

P = "/api/v1"


def _urls(tmp_dir: str) -> list[str]:
    urls = [f"sqlite:///{tmp_dir}/kuan-test.sqlite3"]
    if os.environ.get("KUAN_TEST_DATABASE_URL"):
        urls.append(os.environ["KUAN_TEST_DATABASE_URL"])
    return urls


@pytest.fixture(scope="module", params=["sqlite", "postgresql"])
def client(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory) -> Iterator[TestClient]:
    tmp = tmp_path_factory.mktemp("db")
    if request.param == "sqlite":
        url = f"sqlite:///{tmp}/kuan-test.sqlite3"
    else:
        url = os.environ.get("KUAN_TEST_DATABASE_URL", "")
        if not url:
            pytest.skip("KUAN_TEST_DATABASE_URL not set; PostgreSQL integration skipped")
        settings = Settings(database_url=url)
        eng = create_engine(settings.resolved_database_url)
        with eng.begin() as conn:  # clean schema for a repeatable run
            conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
        eng.dispose()
    app = create_app(Settings(database_url=url, kuan_env="test", demo_run_rate_per_minute=1000))
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def runs(client: TestClient) -> dict[str, dict]:  # type: ignore[type-arg]
    assert client.post(f"{P}/clusters/demo").status_code in (200, 201)
    out = {}
    for f in ("det", "scn", "box", "fair"):
        r = client.post(f"{P}/optimization-runs", json={"planning_scenario_id": "psc_demo_week", "formulation": f})
        assert r.status_code == 201, r.text
        out[f] = r.json()
    return out


def test_health_and_version(client: TestClient) -> None:
    assert client.get(f"{P}/health/live").json() == {"status": "live"}
    ready = client.get(f"{P}/health/ready")
    assert ready.status_code == 200 and ready.json()["status"] == "ready"
    v = client.get(f"{P}/meta/version").json()
    assert v["engine_version"] == "0.1.0" and "HiGHS" in v["software"]["solver"]
    assert v["schema_revision"] == "0003_m2_cluster_frame"


def test_demo_seed_is_idempotent(client: TestClient) -> None:
    first = client.post(f"{P}/clusters/demo")
    second = client.post(f"{P}/clusters/demo")
    assert first.status_code in (200, 201) and second.status_code == 200
    body = second.json()
    assert body["is_synthetic"] is True and body["data_class"] == "synthetic"
    assert [w["capacity_m3_per_week"] for w in body["wells"]] == [490.0, 588.0, 392.0, 539.0, 441.0]
    ps = client.get(f"{P}/planning-scenarios/psc_demo_week").json()
    assert ps["status"] == "validated" and ps["validation"]["valid"] is True
    assert ps["validation"]["completeness_pct"] == 100.0


def test_deterministic_versus_robust(runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    det, scn = runs["det"], runs["scn"]
    assert det["solver_status"] == scn["solver_status"] == "optimal"
    assert round(det["metrics"]["fulfilment_pct"], 2) == 100.0
    assert round(scn["metrics"]["fulfilment_pct"], 2) == 73.59
    assert round(scn["metrics"]["price_of_robustness_pct"], 2) == 26.41
    ev_det = next(e for e in det["evaluations"] if e["role"] == "optimization")
    ev_scn = next(e for e in scn["evaluations"] if e["role"] == "optimization")
    assert (ev_det["violations"], ev_scn["violations"]) == (9, 0)
    assert ev_scn["evaluation_label"] == "in_sample"
    stress = next(e for e in scn["evaluations"] if e["role"] == "stress")
    assert stress["evaluation_label"] == "stress" and stress["violations"] > 0
    assert scn["is_synthetic"] is True
    kinds = {e["kind"] for e in scn["explanations"]}
    assert {"boundary", "governance", "robustness"} <= kinds
    w2 = next(w for w in scn["schedule"] if w["name"] == "W2")
    assert w2["limited_by"] == "curtailed" and w2["normalized_shortage"] == pytest.approx(1.0)
    assert scn["shadow_prices"]["finite_difference_0_01m"]["rcp_R1"] == pytest.approx(1288.8, abs=0.5)


def test_manifest_and_rerun(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    rid = runs["scn"]["run_id"]
    m = client.get(f"{P}/optimization-runs/{rid}/manifest").json()
    assert m["input_snapshot_hash"] == runs["scn"]["input_snapshot_hash"] and len(m["output_hash"]) == 64
    assert m["software"]["kuan_engine"] == "0.1.0"
    rr = client.post(f"{P}/optimization-runs/{rid}/rerun").json()
    assert rr["reproduced"] is True and rr["original_output_hash"] == rr["rerun_output_hash"]


def test_comparison_and_mismatch(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    ids = f"{runs['det']['run_id']},{runs['scn']['run_id']}"
    cmp = client.get(f"{P}/comparisons", params={"run_ids": ids}).json()
    assert [next(e for e in r["evaluations"] if e["role"] == "optimization")["violations"] for r in cmp["runs"]] == [
        9,
        0,
    ]
    other = client.post(f"{P}/clusters/demo_synthetic/planning-scenarios", json={"name": "x"})
    assert other.status_code == 404
    ps = client.post(
        f"{P}/clusters/clu_demo_synthetic/planning-scenarios",
        json={"name": "Lower R2 limit", "overrides": {"protected_limit_m": {"rcp_R2": 0.40}}},
    ).json()
    client.post(f"{P}/planning-scenarios/{ps['planning_scenario_id']}/validate")
    r = client.post(
        f"{P}/optimization-runs", json={"planning_scenario_id": ps["planning_scenario_id"], "formulation": "scn"}
    )
    mismatch = client.get(f"{P}/comparisons", params={"run_ids": f"{runs['scn']['run_id']},{r.json()['run_id']}"})
    assert mismatch.status_code == 409
    assert mismatch.headers["content-type"].startswith("application/problem+json")
    assert mismatch.json()["type"] == "/api/v1/problems/comparison-input-mismatch"


def test_idempotency_key_replays(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    body = {"planning_scenario_id": "psc_demo_week", "formulation": "det"}
    a = client.post(f"{P}/optimization-runs", json=body, headers={"Idempotency-Key": "idem-test-1"})
    b = client.post(f"{P}/optimization-runs", json=body, headers={"Idempotency-Key": "idem-test-1"})
    assert a.status_code == 201 and b.status_code == 200 and a.json()["run_id"] == b.json()["run_id"]


def test_infeasible_run_is_reported_not_relaxed(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    ps = client.post(
        f"{P}/clusters/clu_demo_synthetic/planning-scenarios",
        json={"name": "Baseline above limit", "overrides": {"baseline_drawdown_m": {"rcp_R1": 0.60}}},
    ).json()
    v = client.post(f"{P}/planning-scenarios/{ps['planning_scenario_id']}/validate").json()
    assert v["status"] == "validated"
    assert any(i["rule_id"] == "V-RANGE-06" and i["severity"] == "warning" for i in v["validation"]["issues"])
    r = client.post(
        f"{P}/optimization-runs", json={"planning_scenario_id": ps["planning_scenario_id"], "formulation": "scn"}
    )
    assert r.status_code == 201
    body = r.json()
    assert body["solver_status"] == "infeasible" and body["schedule"] == []
    assert body["diagnostic"]["exportable"] is False and body["diagnostic"]["label"].startswith("Diagnostic")
    assert body["diagnostic"]["relaxations"][0]["receptor_id"] == "rcp_R1"
    field = client.post(f"{P}/fields", json={"kind": "drawdown_surface", "run_id": body["run_id"]})
    assert field.status_code == 409


def test_blocked_scenario_cannot_run(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    ps = client.post(
        f"{P}/clusters/clu_demo_synthetic/planning-scenarios",
        json={"name": "Bad delivery factor", "overrides": {"delivery_factor": {"wel_W1": 1.5}}},
    ).json()
    v = client.post(f"{P}/planning-scenarios/{ps['planning_scenario_id']}/validate").json()
    assert v["status"] == "draft" and v["validation"]["blocker_count"] >= 1
    r = client.post(
        f"{P}/optimization-runs", json={"planning_scenario_id": ps["planning_scenario_id"], "formulation": "scn"}
    )
    assert r.status_code == 422 and r.json()["type"] == "/api/v1/problems/not-assessable"
    bad = client.post(
        f"{P}/clusters/clu_demo_synthetic/planning-scenarios",
        json={"overrides": {"demand_m3_per_week": {"wel_NOPE": 1}}},
    )
    assert bad.status_code == 422 and bad.json()["errors"][0]["field"] == "demand_m3_per_week.wel_NOPE"
    assert (
        client.post(
            f"{P}/optimization-runs", json={"planning_scenario_id": "psc_demo_week", "formulation": "magic"}
        ).status_code
        == 422
    )


def test_scene_fields_consistency_and_exports(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    rid, cid = runs["scn"]["run_id"], runs["det"]["run_id"]
    scene = client.get(f"{P}/clusters/clu_demo_synthetic/scenes/{rid}", params={"compare_run_id": cid}).json()
    ids = {layer["id"] for layer in scene["layers"]}
    assert {
        "terrain",
        "conceptual-layers",
        "wells",
        "boreholes",
        "receptors",
        "drawdown-surface",
        "drawdown-envelope",
        "difference",
    } <= ids
    for layer in scene["layers"]:
        assert layer["data_class"] and layer["source_artifact"]  # registry rule (AT-3D-22)
        assert not layer.get("blocked")
    assert all(c["float64"]["passed"] for c in scene["consistency"].values())
    dd = next(layer for layer in scene["layers"] if layer["id"] == "drawdown-surface")
    man = client.get(f"{P}/fields/{dd['field_id']}")
    assert man.headers["content-type"].startswith("application/vnd.kuan.kfb+json")
    manifest = man.json()
    data = client.get(manifest["binary_url"])
    assert len(data.content) == sum(a["byte_length"] for a in manifest["arrays"])
    etag = data.headers["etag"]
    assert client.get(manifest["binary_url"], headers={"If-None-Match": etag}).status_code == 304
    vti = client.get(f"{P}/fields/{dd['field_id']}/export", params={"format": "vti"})
    assert vti.text.startswith("<?xml") and "ImageData" in vti.text


def test_sweeps(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    rid = runs["scn"]["run_id"]
    fr = client.post(
        f"{P}/optimization-runs/{rid}/sweeps",
        json={"kind": "fairness_frontier", "values": [1.0, 0.9, 0.8, 0.7, "tau_star"]},
    ).json()
    assert [round(x["fulfilment_pct"], 2) for x in fr["points"]] == [73.59, 68.11, 60.97, 50.65, 33.46]
    k = client.post(f"{P}/optimization-runs/{rid}/sweeps", json={"kind": "kappa", "values": [0.0, 0.5, 1.0]}).json()
    f = [x["fulfilment_pct"] for x in k["points"]]
    assert f[0] >= f[1] >= f[2]


def test_report_html(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    html = client.get(f"{P}/optimization-runs/{runs['scn']['run_id']}/report").text
    assert "SYNTHETIC" in html and "The software proposes; people decide." in html and "W2" in html


def test_rate_limit(tmp_path_factory: pytest.TempPathFactory) -> None:
    tmp = tmp_path_factory.mktemp("rl")
    app = create_app(Settings(database_url=f"sqlite:///{tmp}/rl.sqlite3", demo_run_rate_per_minute=2))
    with TestClient(app) as c:
        c.post(f"{P}/clusters/demo")
        body = {"planning_scenario_id": "psc_demo_week", "formulation": "det"}
        codes = [c.post(f"{P}/optimization-runs", json=body).status_code for _ in range(3)]
        assert codes == [201, 201, 429]


@pytest.mark.parametrize(("name", "value"), [("JOB_EXECUTOR", "postgres"), ("ARTIFACT_BACKEND", "s3")])
def test_unimplemented_backends_are_rejected(monkeypatch: pytest.MonkeyPatch, name: str, value: str) -> None:
    """Planned but unimplemented configurations fail at startup instead of being silently ignored."""
    monkeypatch.setenv(name, value)
    with pytest.raises(ValidationError):
        Settings()


# ------------------------------------------------------------------------------------------------ M2: P-POLY

WELLS = ["wel_W1", "wel_W2", "wel_W3", "wel_W4", "wel_W5"]


def _box_set(receptor_id: str, g: list[float]) -> dict:  # type: ignore[type-arg]
    eye = [[1.0 if i == k else 0.0 for i in range(5)] for k in range(5)]
    return {"receptor_id": receptor_id, "well_ids": WELLS, "d": eye, "g": g}


def _poly_run(client: TestClient, options: dict) -> object:  # type: ignore[type-arg]
    return client.post(
        f"{P}/optimization-runs",
        json={"planning_scenario_id": "psc_demo_week", "formulation": "poly", "options": options},
    )


def test_polyhedral_run_manifest_and_rerun(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    r = client.post(f"{P}/optimization-runs", json={"planning_scenario_id": "psc_demo_week", "formulation": "poly"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["solver_status"] == "optimal" and body["is_synthetic"] is True
    ev = next(e for e in body["evaluations"] if e["role"] == "optimization")
    assert ev["violations"] == 0 and ev["evaluation_label"] == "in_sample"
    # between P-SCN and P-BOX: never more optimistic than the documented scenarios, less conservative than the box
    fulfil = body["metrics"]["fulfilment_pct"]
    assert runs["box"]["metrics"]["fulfilment_pct"] < fulfil <= runs["scn"]["metrics"]["fulfilment_pct"] + 1e-9
    poly = body["polyhedral"]
    assert poly["source"] == "ensemble_box_pairs" and poly["n_rows"] == {"rcp_R1": 15, "rcp_R2": 15}
    limits = {rec["receptor_id"]: rec["protected_limit_m"] for rec in body["receptors"]}
    for rid, worst in poly["worst_case_drawdown_m"].items():
        assert worst <= limits[rid] + 1e-9
    assert all(v is not None for v in body["shadow_prices"]["finite_difference_0_01m"].values())
    m = client.get(f"{P}/optimization-runs/{body['run_id']}/manifest").json()
    assert m["uncertainty_set"]["type"] == "polyhedral"
    assert m["options"]["polyhedral"]["source"] == "ensemble_box_pairs"
    assert m["options"]["pumping_cost_weight"] == 0.0
    rr = client.post(f"{P}/optimization-runs/{body['run_id']}/rerun").json()
    assert rr["reproduced"] is True


def test_polyhedral_explicit_sets_and_gate(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    ok = _poly_run(client, {"polyhedral_sets": [_box_set("rcp_R1", [1e-4] * 5), _box_set("rcp_R2", [1e-4] * 5)]})
    assert ok.status_code == 201, ok.text  # type: ignore[attr-defined]
    assert ok.json()["polyhedral"]["source"] == "explicit"  # type: ignore[attr-defined]

    good_r2 = _box_set("rcp_R2", [1e-4] * 5)
    cases = [
        ([_box_set("rcp_R1", [-1e-4, 1e-4, 1e-4, 1e-4, 1e-4]), good_r2], "V-POLY-02"),  # empty
        ([{"receptor_id": "rcp_R1", "well_ids": WELLS, "d": [[1, 0, 0, 0, 0]], "g": [1e-4]}, good_r2], "V-POLY-03"),
        ([{**_box_set("rcp_R1", [1e-4] * 5), "unit": "m_per_m3_per_day"}, good_r2], "V-POLY-01"),
        ([good_r2], "V-POLY-01"),  # no set for rcp_R1
    ]
    for sets, rule in cases:
        r = _poly_run(client, {"polyhedral_sets": sets})
        assert r.status_code == 422, r.text  # type: ignore[attr-defined]
        assert r.headers["content-type"].startswith("application/problem+json")  # type: ignore[attr-defined]
        errs = r.json()["errors"]  # type: ignore[attr-defined]
        assert {e["rule_id"] for e in errs} == {rule} and all(e["entity_id"] == "rcp_R1" for e in errs)
    misuse = client.post(
        f"{P}/optimization-runs",
        json={
            "planning_scenario_id": "psc_demo_week",
            "formulation": "scn",
            "options": {"polyhedral_sets": [good_r2]},
        },
    )
    assert misuse.status_code == 422 and misuse.json()["errors"][0]["field"] == "options.polyhedral_sets"


def test_cost_tie_breaker_options(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    r = _poly_run(client, {"pumping_cost_weight": 1e-6, "pumping_cost": {"wel_W1": 2.0}})
    assert r.status_code == 201, r.text  # type: ignore[attr-defined]
    m = client.get(f"{P}/optimization-runs/{r.json()['run_id']}/manifest").json()  # type: ignore[attr-defined]
    assert m["options"]["pumping_cost_weight"] == 1e-6 and m["options"]["pumping_cost"] == [["wel_W1", 2.0]]
    bad = _poly_run(client, {"pumping_cost_weight": 0.1, "pumping_cost": {"wel_NOPE": 1.0}})
    assert bad.status_code == 422  # type: ignore[attr-defined]
    assert _poly_run(client, {"pumping_cost_weight": -1}).status_code == 422  # type: ignore[attr-defined]


# ------------------------------------------------------------------------------------------------ M2: boreholes

CLU = "clu_demo_synthetic"


def _syn_iv(f: float, t: float, code: str, **kw: object) -> dict:  # type: ignore[type-arg]
    return {
        "from_depth_m": f,
        "to_depth_m": t,
        "lithology_code": code,
        "source_type": "synthetic",
        "confidence": 1.0,
        **kw,
    }


def _syn_bh(name: str, x: float, y: float, **kw: object) -> dict:  # type: ignore[type-arg]
    return {
        "name": name,
        "x": x,
        "y": y,
        "crs": "KUAN-LOCAL-SYNTH",
        "ground_elevation_m": 600.0,
        "vertical_datum": "LOCAL_SYNTH",
        "total_depth_m": 40.0,
        "intervals": [
            _syn_iv(0.0, 10.0, "SAP", weathering_class="W5"),
            _syn_iv(12.0, 40.0, "BAS", weathering_class="W1", fracture_observed=False, water_strike_depth_m=25.0),
        ],
        **kw,
    }


def test_borehole_ingest_and_read_back(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    r = client.post(f"{P}/clusters/{CLU}/boreholes", json=_syn_bh("Synthetic log A", 120.0, 80.0))
    assert r.status_code == 201, r.text
    bh = r.json()
    assert bh["data_class"] == "synthetic" and bh["crs"] == "KUAN-LOCAL-SYNTH"
    assert [w["rule_id"] for w in bh["warnings"]] == ["V-BH-05"]  # 10–12 m unlogged gap is stored as a warning
    assert [iv["seq"] for iv in bh["intervals"]] == [0, 1]
    assert bh["intervals"][1]["water_strike_depth_m"] == 25.0 and bh["intervals"][1]["data_class"] == "synthetic"
    assert bh.pop("interpolation_gate")["status"] == "blocked"  # the POST response carries the gate after the record
    assert client.get(f"{P}/boreholes/{bh['borehole_id']}").json() == bh
    items = client.get(f"{P}/clusters/{CLU}/boreholes").json()["items"]
    assert bh["borehole_id"] in [b["borehole_id"] for b in items]
    assert client.get(f"{P}/boreholes/bh_nope").status_code == 404
    assert client.post(f"{P}/clusters/clu_nope/boreholes", json=_syn_bh("x", 0.0, 0.0)).status_code == 404


def test_borehole_crs_datum_and_interval_rules(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    before = len(client.get(f"{P}/clusters/{CLU}/boreholes").json()["items"])
    if before == 0:  # the datum check below needs one stored borehole
        client.post(f"{P}/clusters/{CLU}/boreholes", json=_syn_bh("Synthetic log A", 120.0, 80.0))
        before = 1
    observed = [{**_syn_iv(0.0, 10.0, "SAP"), "source_type": "observed", "confidence": 0.8}]
    cases = [
        (
            _syn_bh("UTM", 500_000.0, 1_600_000.0, crs="EPSG:32643"),
            "V-CRS-02",
        ),  # cluster frame differs: no reprojection
        (_syn_bh("No CRS", 1.0, 1.0, crs=None), "V-CRS-01"),
        (_syn_bh("Observed in synthetic frame", 1.0, 1.0, intervals=observed), "V-CRS-01"),
        (_syn_bh("Other datum", 1.0, 1.0, vertical_datum="EGM2008"), "V-VD-02"),  # mixed datums in one cluster
        (_syn_bh("No datum", 1.0, 1.0, vertical_datum=None), "V-VD-01"),
        (_syn_bh("Overlap", 1.0, 1.0, intervals=[_syn_iv(0, 10, "SAP"), _syn_iv(5, 20, "BAS")]), "V-BH-01"),
        (_syn_bh("Bad code", 1.0, 1.0, intervals=[_syn_iv(0, 10, "GRANITE")]), "V-BH-02"),
        (_syn_bh("Strike", 1.0, 1.0, intervals=[_syn_iv(0, 10, "SAP", water_strike_depth_m=30.0)]), "V-BH-03"),
    ]
    for payload, rule in cases:
        r = client.post(f"{P}/clusters/{CLU}/boreholes", json=payload)
        assert r.status_code == 422, (payload["name"], r.text)
        assert r.headers["content-type"].startswith("application/problem+json")
        assert rule in {e["rule_id"] for e in r.json()["errors"]}, (payload["name"], r.json())
    assert len(client.get(f"{P}/clusters/{CLU}/boreholes").json()["items"]) == before  # nothing stored


def test_interpolation_readiness_blocks_sparse_boreholes(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    client.post(f"{P}/clusters/{CLU}/boreholes", json=_syn_bh("Synthetic log B", 300.0, 260.0))
    r = client.get(f"{P}/clusters/{CLU}/interpolation-readiness")
    assert r.status_code == 200
    gate = r.json()
    n = len(client.get(f"{P}/clusters/{CLU}/boreholes").json()["items"])
    assert gate["allowed"] is False and gate["n_distinct"] == n < 30 and gate["min_samples"] == 30
    assert "V-SD-01" in {i["rule_id"] for i in gate["issues"]}
    assert "discrete structural scenarios" in gate["recommendation"]
    assert gate["diagnostic_label"].startswith("Diagnostic") and gate["crs"] == "KUAN-LOCAL-SYNTH"


def test_timestamps_carry_the_utc_offset(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    """ISO 8601 in UTC on every database backend (SQLite drops the offset on read; the API restores it)."""
    ps = client.get(f"{P}/planning-scenarios/psc_demo_week").json()
    assert ps["created_at"].endswith("+00:00") and ps["updated_at"].endswith("+00:00")
    items = client.get(f"{P}/clusters/{CLU}/optimization-runs").json()["items"]
    assert items and all(r["created_at"].endswith("+00:00") for r in items)
    for b in client.get(f"{P}/clusters/{CLU}/boreholes").json()["items"]:
        assert b["created_at"].endswith("+00:00")


# ------------------------------------------------------------------------------------------------ M2: cluster frame

UTM_BH = {
    "name": "Test log (observed)",
    "x": 500_000.0,
    "y": 1_600_000.0,
    "crs": "EPSG:32643",
    "ground_elevation_m": 600.0,
    "vertical_datum": "EGM2008",
    "total_depth_m": 60.0,
    "intervals": [
        {"from_depth_m": 0, "to_depth_m": 2, "lithology_code": "SOIL", "source_type": "observed", "confidence": 0.9},
        {
            "from_depth_m": 2,
            "to_depth_m": 20,
            "lithology_code": "SAP",
            "weathering_class": "W5",
            "source_type": "observed",
            "confidence": 0.8,
        },
        {
            "from_depth_m": 20,
            "to_depth_m": 38,
            "lithology_code": "FIS",
            "weathering_class": "W3",
            "fracture_observed": True,
            "water_strike_depth_m": 31.0,
            "source_type": "interpreted",
            "confidence": 0.6,
            "interpreter_id": "int-07",
        },
    ],
}


def test_create_epsg_cluster_and_log_boreholes(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    r = client.post(
        f"{P}/clusters", json={"name": "Test cluster (UTM 43N)", "crs": "EPSG:32643", "vertical_datum": "EGM2008"}
    )
    assert r.status_code == 201, r.text
    c = r.json()
    assert (c["crs"], c["vertical_datum"], c["is_synthetic"], c["data_class"]) == ("EPSG:32643", "EGM2008", False, None)
    assert c["wells"] == [] and c["notice"].startswith("No wells")
    cid = c["cluster_id"]
    assert cid in {x["cluster_id"] for x in client.get(f"{P}/clusters").json()["items"]}

    b = client.post(f"{P}/clusters/{cid}/boreholes", json=UTM_BH)
    assert b.status_code == 201, b.text
    bh = b.json()
    assert bh["data_class"] == "mixed" and bh["crs"] == "EPSG:32643" and bh["x"] == 500_000.0  # stored as given
    assert bh["provenance"] == {"source_types": {"observed": 2, "interpreted": 1, "synthetic": 0}, "reprojected": False}
    fis = bh["intervals"][2]
    assert (fis["lithology_name"], fis["weathering_name"], fis["data_class"]) == (
        "fissured / fractured weathered rock",
        "moderately weathered",
        "interpreted",
    )
    assert fis["fracture_observed"] is True and fis["interpreter_id"] == "int-07"
    assert fis["confidence_basis"].startswith("interpreter")
    gate = bh["interpolation_gate"]
    assert gate["status"] == "blocked" and {"V-SD-01", "V-SD-03"} <= {i["rule_id"] for i in gate["issues"]}
    listed = client.get(f"{P}/clusters/{cid}/boreholes").json()
    assert [x["borehole_id"] for x in listed["items"]] == [bh["borehole_id"]]
    assert listed["interpolation_gate"]["n_distinct"] == 1 and listed["interpolation_gate"]["sample_source_types"] == [
        "interpreted",
        "observed",
    ]

    for change, rule in (
        ({"crs": "EPSG:32644"}, "V-CRS-02"),  # another zone: no silent reprojection
        ({"vertical_datum": "MSL_SOI"}, "V-VD-02"),  # differs from the cluster datum: no silent conversion
        ({"crs": "KUAN-LOCAL-SYNTH", "x": 1.0, "y": 1.0}, "V-CRS-01"),  # synthetic frame with observed data
    ):
        bad = client.post(f"{P}/clusters/{cid}/boreholes", json={**UTM_BH, **change})
        assert bad.status_code == 422 and rule in {e["rule_id"] for e in bad.json()["errors"]}, (change, bad.text)
    assert len(client.get(f"{P}/clusters/{cid}/boreholes").json()["items"]) == 1


@pytest.mark.parametrize(
    ("body", "rule"),
    [
        ({"name": "x", "vertical_datum": "EGM2008"}, "V-CRS-01"),
        ({"name": "x", "crs": "KUAN-LOCAL-SYNTH", "vertical_datum": "EGM2008"}, "V-CRS-01"),
        ({"name": "x", "crs": "EPSG:3857", "vertical_datum": "EGM2008"}, "V-CRS-03"),
        ({"name": "x", "crs": "EPSG:32643"}, "V-VD-01"),
        ({"name": "x", "crs": "EPSG:32643", "vertical_datum": "LOCAL_SYNTH"}, "V-VD-01"),
    ],
)
def test_cluster_frame_is_validated(client: TestClient, body: dict[str, str], rule: str) -> None:
    before = len(client.get(f"{P}/clusters").json()["items"])
    r = client.post(f"{P}/clusters", json=body)
    assert r.status_code == 422 and r.json()["type"] == "/api/v1/problems/validation-error"
    assert rule in {e["rule_id"] for e in r.json()["errors"]}
    assert len(client.get(f"{P}/clusters").json()["items"]) == before


def test_demo_synthetic_logs_and_gate(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    client.post(f"{P}/clusters/demo")  # idempotent: logs are not duplicated
    listed = client.get(f"{P}/clusters/{CLU}/boreholes").json()
    demo_logs = [b for b in listed["items"] if b["borehole_id"].startswith("bh_demo_")]
    assert sorted(b["name"] for b in demo_logs) == [f"W{k} (synthetic log)" for k in range(1, 6)]
    for b in demo_logs:
        assert b["data_class"] == "synthetic" and b["vertical_datum"] == "LOCAL_SYNTH"
        assert [iv["lithology_code"] for iv in b["intervals"]][:3] == ["SOIL", "SAP", "FIS"]
        assert all(
            iv["source_type"] == "synthetic" and iv["confidence_basis"].startswith("not applicable")
            for iv in b["intervals"]
        )
        assert b["intervals"][2]["water_strike_depth_m"] is not None  # synthetic marker inside the fissured layer
    gate = listed["interpolation_gate"]
    assert (
        gate["status"] == "blocked" and gate["n_distinct"] < 30 and "V-SD-01" in {i["rule_id"] for i in gate["issues"]}
    )
    assert gate["sample_source_types"] == ["synthetic"]


def test_polyhedral_vertex_check_in_result(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    r = client.post(f"{P}/optimization-runs", json={"planning_scenario_id": "psc_demo_week", "formulation": "poly"})
    vc = r.json()["polyhedral"]["vertex_check"]
    assert set(vc) == {"rcp_R1", "rcp_R2"}
    for c in vc.values():
        assert c["status"] == "verified" and c["exceeding_vertices"] == 0 and c["n_vertices"] > 0
        assert c["max_drawdown_m"] <= c["limit_m"] + 1e-6


# ------------------------------------------------------------------------------------------------ Phase 3: VoI


def test_voi_default_reproduces_calc02(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    rid = runs["scn"]["run_id"]
    r = client.post(f"{P}/optimization-runs/{rid}/voi", json={})
    assert r.status_code == 200, r.text
    v = r.json()
    assert v["status"] == "assessed" and v["data_class"] == "synthetic" and v["provenance"] == "derived"
    assert v["review_status"] == "pending_hydrogeologist_review" and v["is_synthetic"] is True
    assert round(v["prior"]["expected_loss_m3eq_per_week"], 2) == 509.70 and round(v["evpi_m3eq_per_week"], 2) == 342.27
    acts = {a["action_id"]: a for a in v["actions"]}
    assert (
        round(acts["inv_A1"]["evsi_m3eq_per_week"], 2) == 74.25
        and round(acts["inv_A2"]["evsi_m3eq_per_week"], 2) == 0.0
    )
    assert {a["origin"] for a in v["actions"]} == {"documented", "generated"}
    ranks = [a["rank"] for a in v["actions"]]
    assert ranks == list(range(1, len(ranks) + 1))
    assert v["recommendation"]["action_id"] == v["actions"][0]["action_id"]
    assert v["method"]["seed"] == 20261129 and v["method"]["prior"] == "equal" and len(v["analysis_hash"]) == 64
    assert v["base_run_note"] is None
    again = client.post(f"{P}/optimization-runs/{rid}/voi").json()  # no body: same defaults, same numbers
    assert again["actions"] == v["actions"] and again["analysis_hash"] == v["analysis_hash"]


def test_voi_explicit_candidates_costs_and_notes(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    body = {
        "candidates": [
            {
                "action_id": "inv_A1",
                "kind": "pumping_test",
                "label": "Test W2 → R2",
                "well_id": "wel_W2",
                "receptor_id": "rcp_R2",
                "cost": 20,
                "cost_unit": "CU",
            }
        ],
        "decision_horizon_weeks": 4,
        "value_per_m3eq": 0.5,
        "value_unit": "CU",
    }
    v = client.post(f"{P}/optimization-runs/{runs['scn']['run_id']}/voi", json=body).json()
    assert [a["action_id"] for a in v["actions"]] == ["inv_A1"]  # no generated candidates unless asked
    a = v["actions"][0]
    assert round(a["evsi_m3eq_per_week"], 2) == 74.25
    assert a["net_value"] == pytest.approx(4 * a["evsi_m3eq_per_week"] * 0.5 - 20) and a["net_value_unit"] == "CU"
    det = client.post(
        f"{P}/optimization-runs/{runs['det']['run_id']}/voi", json={"candidates": body["candidates"]}
    ).json()
    assert det["base_run_formulation"] == "det" and "P-SCN" in det["base_run_note"]


def test_voi_validation_and_not_found(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    rid = runs["scn"]["run_id"]
    bad_well = {
        "candidates": [{"action_id": "x", "kind": "pumping_test", "well_id": "wel_NOPE", "receptor_id": "rcp_R1"}]
    }
    r = client.post(f"{P}/optimization-runs/{rid}/voi", json=bad_well)
    assert r.status_code == 422 and {e["rule_id"] for e in r.json()["errors"]} == {"V-VOI-03"}
    bad_kind = {"candidates": [{"action_id": "x", "kind": "packer_test", "receptor_id": "rcp_R1"}]}
    assert client.post(f"{P}/optimization-runs/{rid}/voi", json=bad_kind).json()["errors"][0]["field"] == "kind"
    weights = client.post(f"{P}/optimization-runs/{rid}/voi", json={"prior_weights": {"rsc_x": 1.0}})
    assert weights.status_code == 422 and "V-VOI-02" in {e["rule_id"] for e in weights.json()["errors"]}
    assert client.post(f"{P}/optimization-runs/run_nope/voi", json={}).status_code == 404
    assert client.post(f"{P}/optimization-runs/{rid}/voi", json={"n_noise": 5}).status_code == 422


def test_voi_not_assessable_when_no_plan_exists(client: TestClient, runs: dict[str, dict]) -> None:  # type: ignore[type-arg]
    ps = client.post(
        f"{P}/clusters/{CLU}/planning-scenarios",
        json={"name": "Baseline above limit (VoI)", "overrides": {"baseline_drawdown_m": {"rcp_R1": 0.60}}},
    ).json()
    client.post(f"{P}/planning-scenarios/{ps['planning_scenario_id']}/validate")
    run = client.post(
        f"{P}/optimization-runs", json={"planning_scenario_id": ps["planning_scenario_id"], "formulation": "scn"}
    ).json()
    v = client.post(f"{P}/optimization-runs/{run['run_id']}/voi", json={}).json()
    assert v["status"] == "not_assessable" and "protected limit" in v["reason"]
    assert v["recommendation"] is None and all(a["status"] == "not_assessable" for a in v["actions"])
