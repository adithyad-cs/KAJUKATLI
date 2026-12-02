"""Shared API test fixtures: every module runs on SQLite, and on PostgreSQL when KUAN_TEST_DATABASE_URL is set
(its ``public`` schema is dropped and recreated for a repeatable run)."""

from __future__ import annotations

import os
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from kuan_api.main import create_app
from kuan_api.settings import Settings


def database_url(param: str, tmp: object) -> str:
    """A fresh database for one test module: a new SQLite file, or the disposable PostgreSQL database reset."""
    if param == "sqlite":
        return f"sqlite:///{tmp}/kuan-test.sqlite3"
    url = os.environ.get("KUAN_TEST_DATABASE_URL", "")
    if not url:
        pytest.skip("KUAN_TEST_DATABASE_URL not set; PostgreSQL integration skipped")
    eng = create_engine(Settings(database_url=url).resolved_database_url)
    with eng.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    eng.dispose()
    return url


@pytest.fixture(scope="module", params=["sqlite", "postgresql"])
def client(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory) -> Iterator[TestClient]:
    url = database_url(request.param, tmp_path_factory.mktemp("db"))
    app = create_app(Settings(database_url=url, kuan_env="test", demo_run_rate_per_minute=1000))
    with TestClient(app) as c:
        yield c


@pytest.fixture
def fresh_database() -> Any:
    """Factory fixture: ``fresh_database(backend, tmp_path)`` returns a clean database URL (see database_url)."""
    return database_url
