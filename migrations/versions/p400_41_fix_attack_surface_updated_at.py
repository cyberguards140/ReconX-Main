"""Fix schema drift: add missing NOT NULL updated_at to attack_surface_snapshots
and attack_surface_evidence_links (ORM BaseModel defines it; Phase 75 omitted it).

Additive and idempotent; existing rows are backfilled from created_at.
Revises: p400_40
Revision ID: p400_41
"""

from alembic import op
import sqlalchemy as sa

revision = "p400_41"
down_revision = "p400_40"
branch_labels = None
depends_on = None

_TABLES = ("attack_surface_snapshots", "attack_surface_evidence_links")


def _columns(table: str) -> dict[str, dict]:
    insp = sa.inspect(op.get_bind())
    if not insp.has_table(table):
        return {}
    return {c["name"]: c for c in insp.get_columns(table)}


def upgrade() -> None:
    for table in _TABLES:
        cols = _columns(table)
        if not cols:
            continue
        if "updated_at" not in cols:
            op.add_column(table, sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True))
        op.execute(
            sa.text(
                f"UPDATE {table} SET updated_at = COALESCE(created_at, CURRENT_TIMESTAMP) "
                "WHERE updated_at IS NULL"
            )
        )
        col_info = _columns(table).get("updated_at")
        if col_info is None or col_info.get("nullable", True):
            with op.batch_alter_table(table) as batch:
                batch.alter_column(
                    "updated_at",
                    existing_type=sa.DateTime(timezone=True),
                    nullable=False,
                )


def downgrade() -> None:
    for table in _TABLES:
        if "updated_at" in _columns(table):
            with op.batch_alter_table(table) as batch:
                batch.drop_column("updated_at")
