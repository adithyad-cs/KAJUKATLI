"""M2: cluster vertical datum (explicit EPSG clusters; heights are never converted silently).

Revision ID: 0003_m2_cluster_frame
Revises: 0002_m2_borehole_geology
Create Date: 2026-12-01
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0003_m2_cluster_frame"
down_revision = "0002_m2_borehole_geology"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("cluster", sa.Column("vertical_datum", sa.String(32), nullable=True))
    # the synthetic demo cluster uses the local synthetic datum (KUAN-LOCAL-SYNTH frame)
    op.execute("UPDATE cluster SET vertical_datum = 'LOCAL_SYNTH' WHERE id = 'clu_demo_synthetic'")


def downgrade() -> None:
    with op.batch_alter_table("cluster") as batch:
        batch.drop_column("vertical_datum")
