"""Davanagere hybrid scenario cluster through the API, and migration 0004 from a legacy (0003) database.

Runs on SQLite, and on PostgreSQL when KUAN_TEST_DATABASE_URL is set (see conftest.py)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import MetaData, create_engine, inspect

from kuan_api.main import API_DIR, create_app
from kuan_api.settings import Settings
from kuan_engine.bundle import problem_to_bundle, sha256_hex
from kuan_engine.fields import DisplayFrame, synthetic_boreholes
from kuan_engine.synthetic.demo_cluster import demo_cluster
from kuan_engine.validation import validate_bundle

P = "/api/v1"
T0 = datetime(2026, 11, 30, tzinfo=UTC)
CID = "davanagere-hybrid-01"
PSID = "psc_davanagere_week"
BANNER = (
    "Regional hydrogeological priors cited from CGWB/NAQUIM Davanagere reports, applied to a hypothetical 500 m farm "
    "layout; not calibrated to any well."
)


def _no_legacy_label(obj: Any) -> None:
    assert "synthetic" not in json.dumps(obj).lower()


@pytest.fixture(scope="module")
def hybrid(client: TestClient) -> dict[str, Any]:
    first = client.post(f"{P}/clusters/davanagere-hybrid")
    assert first.status_code == 201, first.text
    runs = {}
    for f in ("det", "scn", "box", "poly"):
        r = client.post(f"{P}/optimization-runs", json={"planning_scenario_id": PSID, "formulation": f})
        assert r.status_code == 201, r.text
        runs[f] = r.json()
    return {"cluster": first.json(), "runs": runs}


def test_seed_is_idempotent_and_labelled(client: TestClient, hybrid: dict[str, Any]) -> None:
    again = client.post(f"{P}/clusters/davanagere-hybrid")
    assert again.status_code == 200 and again.json()["created"] is False
    c = client.get(f"{P}/clusters/{CID}").json()
    assert c["notice"] == BANNER
    assert (c["crs"], c["vertical_datum"], c["cluster_kind"]) == ("EPSG:32643", "MSL_SOI", "cited_prior_hybrid")
    assert c["is_software_test"] is False and c["data_class"] == "hypothetical"
    assert [x["label"] for x in c["provenance_labels"]] == [
        "Cited regional prior · CGWB/NAQUIM",
        "Hypothetical layout",
        "Derived",
    ]
    stage = next(p for p in c["regional_priors"] if p["key"] == "stage_of_extraction")
    assert "85.65" in stage["value"] and "91" in stage["value"]
    assert {w["data_class"] for w in c["wells"]} == {"hypothetical"}
    assert {r["data_class"] for r in c["receptors"]} == {"hypothetical"}
    assert c["layout"]["data_class"] == "hypothetical" and len(c["layout"]["wells"]) == 5
    listed = {x["cluster_id"]: x for x in client.get(f"{P}/clusters").json()["items"]}
    assert listed[CID]["cluster_kind"] == "cited_prior_hybrid"
    _no_legacy_label(c)


def test_planning_scenario_is_validated_with_the_cited_prior_notice(client: TestClient, hybrid: dict[str, Any]) -> None:
    ps = client.get(f"{P}/planning-scenarios/{PSID}").json()
    assert ps["status"] == "validated" and ps["validation"]["valid"] is True
    notes = [i["message"] for i in ps["validation"]["issues"] if i["rule_id"] == "V-RESP-02"]
    assert notes and all(m.startswith("Regional hydrogeological priors cited") for m in notes)
    sets = client.get(f"{P}/response-scenario-sets/rss_davanagere_priors").json()
    assert len(sets["scenarios"]) == 18
    assert {(s["data_class"], s["calibration_status"]) for s in sets["scenarios"]} == {("derived", "cited_prior")}


def test_live_runs(hybrid: dict[str, Any]) -> None:
    runs = hybrid["runs"]
    for f, r in runs.items():
        assert r["solver_status"] == "optimal", f
        assert r["is_software_test"] is False and r["data_class"] == "derived"
        ev = next(e for e in r["evaluations"] if e["role"] == "optimization")
        assert ev["n_scenarios"] == 18
        if f == "det":  # nominal-only: one of the 18 scenarios was enforced, so the evaluation overlaps the solve
            assert ev["evaluation_label"] == "overlap"
            assert ev["violations"] > 0  # the nominal-only plan exceeds a limit in some documented scenarios
        else:
            assert ev["evaluation_label"] == "in_sample" and ev["violations"] == 0
        _no_legacy_label(r)
    vc = runs["poly"]["polyhedral"]["vertex_check"]
    assert set(vc) == {"dvg_R1", "dvg_R2"}
    assert all(c["status"] == "verified" and c["exceeding_vertices"] == 0 for c in vc.values())


def test_voi_uses_the_documented_hybrid_candidate(client: TestClient, hybrid: dict[str, Any]) -> None:
    rid = hybrid["runs"]["scn"]["run_id"]
    r = client.post(f"{P}/optimization-runs/{rid}/voi", json={"n_noise": 50})
    assert r.status_code == 200, r.text
    v = r.json()
    assert v["status"] == "assessed" and v["data_class"] == "derived" and v["is_software_test"] is False
    assert v["review_status"] == "pending_hydrogeologist_review"
    assert "dvg_D1" in {a["action_id"] for a in v["actions"]}
    _no_legacy_label(v)


def test_scene_uses_the_cluster_frame(client: TestClient, hybrid: dict[str, Any]) -> None:
    rid = hybrid["runs"]["scn"]["run_id"]
    c = client.get(f"{P}/clusters/{CID}").json()
    scene = client.get(f"{P}/clusters/{CID}/scenes/{rid}").json()
    grid = DisplayFrame.from_dict(c["display_frame"]).grid()
    assert scene["grid"]["origin"] == [grid.origin_x_m, grid.origin_y_m]
    assert grid.node_index(598420.0, 1599110.0) is not None  # receptor R1 on a grid node of the projected frame
    assert scene["labels"][0] == "CITED PRIORS · HYPOTHETICAL LAYOUT"
    layers = {x["id"]: x for x in scene["layers"]}
    assert layers["terrain"]["data_class"] == "conceptual"
    assert layers["boreholes"]["data_class"] == "hypothetical" and len(layers["boreholes"]["features"]) == 5
    assert layers["drawdown-surface"]["data_class"] == "derived"
    assert all(v["float64"]["passed"] for v in scene["consistency"].values())
    _no_legacy_label(scene)


def test_hypothetical_logs_and_gate(client: TestClient, hybrid: dict[str, Any]) -> None:
    listed = client.get(f"{P}/clusters/{CID}/boreholes").json()
    assert len(listed["items"]) == 5
    for b in listed["items"]:
        assert b["data_class"] == "hypothetical" and b["crs"] == "EPSG:32643" and b["vertical_datum"] == "MSL_SOI"
        assert {iv["source_type"] for iv in b["intervals"]} == {"hypothetical"}
    gate = listed["interpolation_gate"]
    assert gate["status"] == "blocked" and gate["sample_source_types"] == ["hypothetical"]


def test_benchmark_still_reproduces_calc01_beside_the_hybrid(client: TestClient, hybrid: dict[str, Any]) -> None:
    assert client.post(f"{P}/clusters/demo").status_code in (200, 201)
    r = client.post(f"{P}/optimization-runs", json={"planning_scenario_id": "psc_demo_week", "formulation": "scn"})
    assert r.status_code == 201, r.text
    assert round(r.json()["metrics"]["fulfilment_pct"], 2) == 73.59


def test_legacy_synthetic_source_type_is_accepted_and_stored_as_software_test(
    client: TestClient, hybrid: dict[str, Any]
) -> None:
    client.post(f"{P}/clusters/demo")
    body = {
        "name": "Legacy-labelled log",
        "x": 333.0,
        "y": 111.0,
        "crs": "KUAN-LOCAL-SYNTH",
        "ground_elevation_m": 600.0,
        "vertical_datum": "LOCAL_SYNTH",
        "total_depth_m": 20.0,
        "intervals": [
            {
                "from_depth_m": 0.0,
                "to_depth_m": 20.0,
                "lithology_code": "SAP",
                "source_type": "synthetic",
                "confidence": 1.0,
            }
        ],
    }
    r = client.post(f"{P}/clusters/clu_calc01_benchmark/boreholes", json=body)
    assert r.status_code == 201, r.text
    assert r.json()["intervals"][0]["source_type"] == "software_test"
    assert r.json()["data_class"] == "software_test"


# ------------------------------------------------------------------------------------------------ migration 0004


@pytest.mark.parametrize("backend", ["sqlite", "postgresql"])
def test_migration_0004_moves_and_relabels_a_legacy_database(backend: str, tmp_path: Any, fresh_database: Any) -> None:
    url = fresh_database(backend, tmp_path)
    resolved = Settings(database_url=url).resolved_database_url
    cfg = Config(str(API_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_DIR / "kuan_api" / "migrations"))
    cfg.attributes["database_url"] = resolved
    command.upgrade(cfg, "0003_m2_cluster_frame")

    demo = demo_cluster()
    current = problem_to_bundle(demo.problem, [demo.optimization_set, demo.stress_set], demo.crs)
    current["boreholes"] = synthetic_boreholes(demo.problem)
    legacy = json.loads(json.dumps(current).replace('"software_test"', '"synthetic"'))
    eng = create_engine(resolved)
    md = MetaData()
    md.reflect(eng)
    with eng.begin() as conn:
        conn.execute(
            md.tables["cluster"].insert(),
            {
                "id": "clu_demo_synthetic",
                "name": "Synthetic five-well demonstration cluster",
                "crs": "KUAN-LOCAL-SYNTH",
                "vertical_datum": "LOCAL_SYNTH",
                "is_synthetic": True,
                "base_bundle": legacy,
                "created_at": T0,
            },
        )
        conn.execute(
            md.tables["planning_scenario"].insert(),
            {
                "id": "psc_demo_week",
                "cluster_id": "clu_demo_synthetic",
                "name": "Demo week (CALC-01 inputs)",
                "status": "validated",
                "overrides": {},
                "bundle": legacy,
                "validation": validate_bundle(legacy).as_dict(),
                "input_snapshot_hash": sha256_hex(legacy),
                "created_at": T0,
                "updated_at": T0,
            },
        )
        conn.execute(
            md.tables["borehole"].insert(),
            {
                "id": "bh_legacy",
                "cluster_id": "clu_demo_synthetic",
                "name": "W9 (synthetic log)",
                "x": 1.0,
                "y": 2.0,
                "crs": "KUAN-LOCAL-SYNTH",
                "ground_elevation_m": 600.0,
                "vertical_datum": "LOCAL_SYNTH",
                "total_depth_m": 10.0,
                "data_class": "synthetic",
                "warnings": [],
                "created_at": T0,
            },
        )
        conn.execute(
            md.tables["borehole_interval"].insert(),
            {
                "id": "bhi_legacy",
                "borehole_id": "bh_legacy",
                "seq": 0,
                "from_depth_m": 0.0,
                "to_depth_m": 10.0,
                "lithology_code": "SAP",
                "source_type": "synthetic",
                "confidence": 1.0,
            },
        )
    eng.dispose()

    app = create_app(Settings(database_url=url, kuan_env="test", demo_run_rate_per_minute=1000))  # upgrades to head
    with TestClient(app) as c:
        assert c.get(f"{P}/clusters/clu_demo_synthetic").status_code == 404
        cl = c.get(f"{P}/clusters/clu_calc01_benchmark").json()
        assert cl["is_software_test"] is True and cl["data_class"] == "software_test"
        assert cl["name"] == "CALC-01 software-test benchmark (five wells)"
        assert {w["data_class"] for w in cl["wells"]} == {"software_test"}  # legacy labels read in today's vocabulary
        _no_legacy_label(cl)  # including the free text written before 0004 (stored rows stay as written)
        assert c.post(f"{P}/clusters/demo").status_code == 200  # already present after the move
        ps = c.get(f"{P}/planning-scenarios/psc_demo_week").json()
        assert ps["cluster_id"] == "clu_calc01_benchmark" and ps["input_snapshot_hash"] == sha256_hex(legacy)
        _no_legacy_label(ps)
        bh = c.get(f"{P}/boreholes/bh_legacy").json()
        assert bh["data_class"] == "software_test" and bh["intervals"][0]["source_type"] == "software_test"
        _no_legacy_label(c.get(f"{P}/clusters/clu_calc01_benchmark/boreholes").json())
        r = c.post(f"{P}/optimization-runs", json={"planning_scenario_id": "psc_demo_week", "formulation": "scn"})
        assert r.status_code == 201, r.text
        run = r.json()
        assert round(run["metrics"]["fulfilment_pct"], 2) == 73.59 and run["is_software_test"] is True
        assert c.post(f"{P}/optimization-runs/{run['run_id']}/rerun").status_code in (200, 201)
    eng = create_engine(resolved)
    cols = {col["name"] for col in inspect(eng).get_columns("cluster")}
    width = next(col for col in inspect(eng).get_columns("borehole_interval") if col["name"] == "source_type")
    eng.dispose()
    assert "is_software_test" in cols and "is_synthetic" not in cols
    assert getattr(width["type"], "length", None) == 16
