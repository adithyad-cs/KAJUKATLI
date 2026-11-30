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
