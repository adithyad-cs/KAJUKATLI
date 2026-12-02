"""Persistence (ADR-006, ADR-023): portable SQLAlchemy 2.x schema for PostgreSQL (deployed) and SQLite (local/test).

M1 stores artifacts (field bundles) in the database (``ARTIFACT_BACKEND=postgres``). Records that represent run
inputs and outputs are immutable once written (manifests, results, frozen planning bundles).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, LargeBinary, String, Text, create_engine, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

JSONType = JSON().with_variant(JSONB(), "postgresql")


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class Cluster(Base):
    __tablename__ = "cluster"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    crs: Mapped[str] = mapped_column(String(64))
    vertical_datum: Mapped[str | None] = mapped_column(String(32), nullable=True)
    is_software_test: Mapped[bool]  # CALC-01-style software-test benchmark (column is_synthetic before 0004)
    base_bundle: Mapped[dict[str, Any]] = mapped_column(JSONType)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PlanningScenario(Base):
    __tablename__ = "planning_scenario"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    cluster_id: Mapped[str] = mapped_column(ForeignKey("cluster.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20))  # draft | validated
    overrides: Mapped[dict[str, Any]] = mapped_column(JSONType)
    bundle: Mapped[dict[str, Any]] = mapped_column(JSONType)
    validation: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    input_snapshot_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class OptimizationRun(Base):
    __tablename__ = "optimization_run"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    cluster_id: Mapped[str] = mapped_column(ForeignKey("cluster.id"), index=True)
    planning_scenario_id: Mapped[str] = mapped_column(ForeignKey("planning_scenario.id"), index=True)
    formulation: Mapped[str] = mapped_column(String(10))
    solver_status: Mapped[str] = mapped_column(String(20))
    input_snapshot_hash: Mapped[str] = mapped_column(String(64), index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    request: Mapped[dict[str, Any]] = mapped_column(JSONType)
    result: Mapped[dict[str, Any]] = mapped_column(JSONType)
    manifest: Mapped[dict[str, Any]] = mapped_column(JSONType)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class FieldArtifact(Base):
    __tablename__ = "field_artifact"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    cluster_id: Mapped[str] = mapped_column(ForeignKey("cluster.id"), index=True)
    kind: Mapped[str] = mapped_column(String(40))
    cache_key: Mapped[str] = mapped_column(String(64), unique=True)
    manifest: Mapped[dict[str, Any]] = mapped_column(JSONType)
    data: Mapped[bytes] = mapped_column(LargeBinary)
    sha256: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Borehole(Base):
    """Phase 2: borehole collar (original coordinates + CRS, no reprojection; elevation with its vertical datum)."""

    __tablename__ = "borehole"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    cluster_id: Mapped[str] = mapped_column(ForeignKey("cluster.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    x: Mapped[float]
    y: Mapped[float]
    crs: Mapped[str] = mapped_column(String(64))
    ground_elevation_m: Mapped[float | None] = mapped_column(nullable=True)
    vertical_datum: Mapped[str | None] = mapped_column(String(32), nullable=True)
    total_depth_m: Mapped[float | None] = mapped_column(nullable=True)
    data_class: Mapped[str] = mapped_column(String(20))
    warnings: Mapped[list[dict[str, Any]]] = mapped_column(JSONType)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class BoreholeInterval(Base):
    """Phase 2: one logged depth interval (m below ground) with lithology, weathering, fractures and provenance."""

    __tablename__ = "borehole_interval"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    borehole_id: Mapped[str] = mapped_column(ForeignKey("borehole.id", ondelete="CASCADE"), index=True)
    seq: Mapped[int]
    from_depth_m: Mapped[float]
    to_depth_m: Mapped[float]
    lithology_code: Mapped[str] = mapped_column(String(16))
    weathering_class: Mapped[str | None] = mapped_column(String(4), nullable=True)
    fracture_observed: Mapped[bool | None] = mapped_column(nullable=True)
    water_strike_depth_m: Mapped[float | None] = mapped_column(nullable=True)
    source_type: Mapped[str] = mapped_column(String(16))
    confidence: Mapped[float]
    interpreter_id: Mapped[str | None] = mapped_column(String(64), nullable=True)


class AuditEvent(Base):
    __tablename__ = "audit_event"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    event_type: Mapped[str] = mapped_column(String(60), index=True)
    subject_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    detail: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Database:
    def __init__(self, url: str):
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        self.url = url
        self.engine: Engine = create_engine(url, connect_args=connect_args, pool_pre_ping=True)
        self._sessions = sessionmaker(bind=self.engine, expire_on_commit=False)

    @contextmanager
    def session(self) -> Iterator[Session]:
        s = self._sessions()
        try:
            yield s
            s.commit()
        except Exception:
            s.rollback()
            raise
        finally:
            s.close()

    def ping(self) -> bool:
        with self.engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
