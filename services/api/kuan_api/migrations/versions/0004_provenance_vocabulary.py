"""Provenance vocabulary: "synthetic" becomes "software_test"; the CALC-01 benchmark cluster gets a descriptive id.

* ``cluster.is_synthetic`` → ``cluster.is_software_test``.
* ``borehole_interval.source_type`` widened to 16 characters (``software_test`` has 13); its CHECK constraint now
  allows observed, interpreted, hypothetical and software_test.
* The benchmark cluster ``clu_demo_synthetic`` moves to ``clu_calc01_benchmark`` (child rows follow) and its
  display name becomes the current benchmark name.
* Borehole rows are relabelled (``synthetic`` → ``software_test``). Run results, manifests and frozen planning
  bundles stay exactly as written (their hashes cover them); the API reads legacy labels in today's vocabulary.
* Cached field artifacts are deleted: they are regenerated on demand with the new labels and per-cluster frames.

Revision ID: 0004_provenance_vocabulary
Revises: 0003_m2_cluster_frame
Create Date: 2026-12-01
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004_provenance_vocabulary"
down_revision = "0003_m2_cluster_frame"
branch_labels = None
depends_on = None

OLD_ID = "clu_demo_synthetic"
NEW_ID = "clu_calc01_benchmark"
OLD_NAME = "Synthetic five-well demonstration cluster"
NEW_NAME = "CALC-01 software-test benchmark (five wells)"
CHILDREN = ("planning_scenario", "optimization_run", "borehole")
CK = "ck_interval_source_type"
NEW_TYPES = "source_type IN ('observed', 'interpreted', 'hypothetical', 'software_test')"
OLD_TYPES = "source_type IN ('observed', 'interpreted', 'synthetic')"


def _move_cluster(old: str, new: str, flag: str) -> None:
    bind = op.get_bind()
    if bind.execute(sa.text("SELECT 1 FROM cluster WHERE id = :o"), {"o": old}).first() is None:
        return
    if bind.execute(sa.text("SELECT 1 FROM cluster WHERE id = :n"), {"n": new}).first() is None:
        bind.execute(
            sa.text(
                f"INSERT INTO cluster (id, name, crs, vertical_datum, {flag}, base_bundle, created_at) "
                f"SELECT :n, name, crs, vertical_datum, {flag}, base_bundle, created_at FROM cluster WHERE id = :o"
            ),
            {"n": new, "o": old},
        )
    for table in CHILDREN:
        bind.execute(sa.text(f"UPDATE {table} SET cluster_id = :n WHERE cluster_id = :o"), {"n": new, "o": old})
    bind.execute(sa.text("DELETE FROM field_artifact WHERE cluster_id = :o"), {"o": old})
    bind.execute(sa.text("DELETE FROM cluster WHERE id = :o"), {"o": old})


def upgrade() -> None:
    with op.batch_alter_table("cluster") as batch:
        batch.alter_column("is_synthetic", new_column_name="is_software_test", existing_type=sa.Boolean())
    with op.batch_alter_table("borehole_interval") as batch:
        batch.drop_constraint(CK, type_="check")
        batch.alter_column("source_type", type_=sa.String(16), existing_type=sa.String(12))
    op.execute("UPDATE borehole_interval SET source_type = 'software_test' WHERE source_type = 'synthetic'")
    with op.batch_alter_table("borehole_interval") as batch:
        batch.create_check_constraint(CK, NEW_TYPES)
    op.execute("DELETE FROM field_artifact")  # derived cache; regenerated on demand
    _move_cluster(OLD_ID, NEW_ID, "is_software_test")
    op.get_bind().execute(
        sa.text("UPDATE cluster SET name = :n WHERE id = :i AND name = :o"), {"n": NEW_NAME, "i": NEW_ID, "o": OLD_NAME}
    )
    op.execute("UPDATE borehole SET data_class = 'software_test' WHERE data_class = 'synthetic'")


def downgrade() -> None:
    op.execute("UPDATE borehole SET data_class = 'synthetic' WHERE data_class = 'software_test'")
    with op.batch_alter_table("borehole_interval") as batch:
        batch.drop_constraint(CK, type_="check")
    op.execute("UPDATE borehole_interval SET source_type = 'synthetic' WHERE source_type = 'software_test'")
    op.execute("DELETE FROM borehole_interval WHERE source_type = 'hypothetical'")  # not representable before 0004
    with op.batch_alter_table("borehole_interval") as batch:
        batch.alter_column("source_type", type_=sa.String(12), existing_type=sa.String(16))
        batch.create_check_constraint(CK, OLD_TYPES)
    op.execute("DELETE FROM field_artifact")
    op.get_bind().execute(
        sa.text("UPDATE cluster SET name = :o WHERE id = :i AND name = :n"), {"n": NEW_NAME, "i": NEW_ID, "o": OLD_NAME}
    )
    _move_cluster(NEW_ID, OLD_ID, "is_software_test")
    with op.batch_alter_table("cluster") as batch:
        batch.alter_column("is_software_test", new_column_name="is_synthetic", existing_type=sa.Boolean())
