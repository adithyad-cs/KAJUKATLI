"""Configuration from environment variables only (.env.example lists the names; no secrets in the repository)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_LOCAL_DB = Path(".kuan-local") / "kuan-dev.sqlite3"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    kuan_env: Literal["development", "test", "staging", "production"] = "development"
    log_level: str = "info"
    # Unset ⇒ a local SQLite file for zero-dependency development (ADR-023). Deployed environments use PostgreSQL.
    database_url: str | None = None
    cors_allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    # M1 implements only inline execution and Postgres artifact storage. The planned values ("postgres" queue + worker,
    # "s3" object storage) are rejected at startup until they exist, so a configuration never claims what is not running.
    job_executor: Literal["inline"] = "inline"
    artifact_backend: Literal["postgres"] = "postgres"
    demo_run_rate_per_minute: int = 120

    @property
    def resolved_database_url(self) -> str:
        if self.database_url:
            url = self.database_url
            # Render supplies postgresql://; SQLAlchemy needs the psycopg 3 driver name.
            if url.startswith("postgres://"):
                url = "postgresql://" + url[len("postgres://") :]
            if url.startswith("postgresql://"):
                url = "postgresql+psycopg://" + url[len("postgresql://") :]
            return url
        DEFAULT_LOCAL_DB.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{DEFAULT_LOCAL_DB}"

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip() and o.strip() != "*"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
