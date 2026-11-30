"""Alembic environment: uses the application's database URL resolution (DATABASE_URL or the local SQLite file)."""

from __future__ import annotations

from alembic import context
from sqlalchemy import create_engine

from kuan_api.db import Base
from kuan_api.settings import get_settings

config = context.config
url = config.attributes.get("database_url") or get_settings().resolved_database_url


def run_migrations() -> None:
    connectable = config.attributes.get("connection")
    if connectable is not None:
        context.configure(connection=connectable, target_metadata=Base.metadata, render_as_batch=True)
        with context.begin_transaction():
            context.run_migrations()
        return
    engine = create_engine(url)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True)
        with context.begin_transaction():
            context.run_migrations()


run_migrations()
