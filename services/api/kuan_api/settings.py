"""Configuration from environment variables only (.env.example lists the names; no secrets in the repository)."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_LOCAL_DB = Path(".kuan-local") / "kuan-dev.sqlite3"
# Accepted names for the CORS allow-list, first match wins. CORS_ALLOWED_ORIGINS is the documented one.
CORS_ENV_NAMES = ("CORS_ALLOWED_ORIGINS", "KUAN_CORS_ORIGINS", "CORS_ORIGINS")


def parse_origins(raw: str | None) -> tuple[list[str], list[str]]:
    """Browser origins from a comma/space-separated list or a JSON array, e.g.
    ``https://a.example,https://b.example`` or ``["https://a.example", "https://b.example/"]``.

    Each entry is reduced to ``scheme://host[:port]`` in lower case (a trailing slash or path is dropped, because the
    browser's Origin header never carries one). ``*`` and entries that are not http(s) URLs are ignored, never fatal.
    Returns (origins, ignored entries)."""
    text = (raw or "").strip()
    if not text:
        return [], []
    items: list[str]
    if text.startswith("["):
        try:
            data = json.loads(text)
            items = [str(x) for x in data] if isinstance(data, list) else [text]
        except json.JSONDecodeError:
            items = re.split(r"[,\s]+", text.strip("[]"))
    else:
        items = re.split(r"[,\s]+", text)
    origins: list[str] = []
    ignored: list[str] = []
    for item in items:
        entry = item.strip().strip("'\"").strip()
        if not entry:
            continue
        parts = urlsplit(entry)
        if entry == "*" or parts.scheme not in ("http", "https") or not parts.netloc:
            ignored.append(entry)
            continue
        origin = f"{parts.scheme}://{parts.netloc}".lower()
        if origin not in origins:
            origins.append(origin)
    return origins, ignored


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    kuan_env: Literal["development", "test", "staging", "production"] = "development"
    log_level: str = "info"
    # Unset ⇒ a local SQLite file for zero-dependency development (ADR-023). Deployed environments use PostgreSQL.
    database_url: str | None = None
    # Browser origins allowed to call the API cross-origin. Read from CORS_ALLOWED_ORIGINS (or the aliases
    # KUAN_CORS_ORIGINS, CORS_ORIGINS); comma-separated or a JSON array. Kept as a plain string on purpose: a list-typed
    # field would make pydantic-settings JSON-decode the variable and fail at startup on a comma-separated value.
    cors_allowed_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        validation_alias=AliasChoices(*CORS_ENV_NAMES, "cors_allowed_origins"),
    )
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
        return parse_origins(self.cors_allowed_origins)[0]

    @property
    def cors_ignored_entries(self) -> list[str]:
        return parse_origins(self.cors_allowed_origins)[1]


@lru_cache
def get_settings() -> Settings:
    return Settings()
