"""Configuration parsing: the CORS allow-list must accept the common formats and names without startup errors."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from kuan_api.main import create_app
from kuan_api.settings import CORS_ENV_NAMES, Settings, parse_origins

VERCEL = "https://kajukatli-three.vercel.app"
LOCAL = "http://localhost:5173"


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in CORS_ENV_NAMES:
        monkeypatch.delenv(name, raising=False)


@pytest.mark.parametrize(
    "raw",
    [
        f'["{LOCAL}","{VERCEL}"]',  # JSON array
        f"{LOCAL},{VERCEL}",  # comma-separated
        f" {LOCAL} , {VERCEL}/ ",  # spaces and a trailing slash
        f"['{LOCAL}', '{VERCEL}']",  # Python-style quotes (not valid JSON)
        f"{LOCAL}\n{VERCEL}",  # one per line
    ],
)
def test_parse_origins_formats(raw: str) -> None:
    assert parse_origins(raw) == ([LOCAL, VERCEL], [])


def test_parse_origins_normalises_and_ignores_bad_entries() -> None:
    origins, ignored = parse_origins(
        f"HTTPS://KAJUKATLI-THREE.VERCEL.APP/app/overview,*,not-a-url,{VERCEL},ftp://x.example"
    )
    assert origins == [VERCEL]
    assert ignored == ["*", "not-a-url", "ftp://x.example"]
    assert parse_origins("") == ([], [])
    assert parse_origins(None) == ([], [])


@pytest.mark.parametrize("name", CORS_ENV_NAMES)
def test_every_accepted_variable_name(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    monkeypatch.setenv(name, f'["{LOCAL}","{VERCEL}"]')
    assert Settings().cors_origins == [LOCAL, VERCEL]


def test_documented_name_wins_and_default_applies(monkeypatch: pytest.MonkeyPatch) -> None:
    assert Settings().cors_origins == [LOCAL, "http://127.0.0.1:5173"]
    monkeypatch.setenv("CORS_ORIGINS", "https://other.example")
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", VERCEL)
    assert Settings().cors_origins == [VERCEL]
    assert Settings(cors_allowed_origins=LOCAL).cors_origins == [LOCAL]  # explicit keyword still works


def test_cors_headers_for_the_vercel_origin(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("KUAN_CORS_ORIGINS", f'["{LOCAL}","{VERCEL}"]')
    app = create_app(Settings(database_url=f"sqlite:///{tmp_path}/cors.sqlite3", kuan_env="test"))
    with TestClient(app) as c:
        pre = c.options(
            "/api/v1/optimization-runs",
            headers={
                "Origin": VERCEL,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        assert pre.status_code == 200 and pre.headers["access-control-allow-origin"] == VERCEL
        get = c.get("/api/v1/health/live", headers={"Origin": VERCEL})
        assert get.headers["access-control-allow-origin"] == VERCEL
        other = c.get("/api/v1/health/live", headers={"Origin": "https://evil.example"})
        assert "access-control-allow-origin" not in other.headers
