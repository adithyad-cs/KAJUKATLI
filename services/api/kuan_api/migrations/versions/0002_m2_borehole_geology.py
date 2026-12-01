"""M2 Phase 2 foundation: boreholes and logged intervals (lithology, weathering, fractures, water strikes, provenance).

Revision ID: 0002_m2_borehole_geology
Revises: 0001_m1_initial
Create Date: 2026-12-01
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0002_m2_borehole_geology"
down_revision = "0001_m1_initial"
branch_labels = None
depends_on = None

JSONType = sa.JSON().with_variant(JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "borehole",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("cluster_id", sa.String(40), sa.ForeignKey("cluster.id"), nullable=False, index=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("x", sa.Float(), nullable=False),
        sa.Column("y", sa.Float(), nullable=False),
        sa.Column("crs", sa.String(64), nullable=False),
        sa.Column("ground_elevation_m", sa.Float(), nullable=True),
        sa.Column("vertical_datum", sa.String(32), nullable=True),
        sa.Column("total_depth_m", sa.Float(), nullable=True),
        sa.Column("data_class", sa.String(20), nullable=False),
        sa.Column("warnings", JSONType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "borehole_interval",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column(
            "borehole_id", sa.String(40), sa.ForeignKey("borehole.id", ondelete="CASCADE"), nullable=False, index=True
        ),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("from_depth_m", sa.Float(), nullable=False),
        sa.Column("to_depth_m", sa.Float(), nullable=False),
        sa.Column("lithology_code", sa.String(16), nullable=False),
        sa.Column("weathering_class", sa.String(4), nullable=True),
        sa.Column("fracture_observed", sa.Boolean(), nullable=True),
        sa.Column("water_strike_depth_m", sa.Float(), nullable=True),
        sa.Column("source_type", sa.String(12), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("interpreter_id", sa.String(64), nullable=True),
        sa.CheckConstraint("from_depth_m >= 0 AND to_depth_m > from_depth_m", name="ck_interval_depths"),
        sa.CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_interval_confidence"),
        sa.CheckConstraint("source_type IN ('observed', 'interpreted', 'synthetic')", name="ck_interval_source_type"),
        sa.UniqueConstraint("borehole_id", "seq", name="uq_interval_seq"),
    )


def downgrade() -> None:
    op.drop_table("borehole_interval")
    op.drop_table("borehole")
