"""Stage 31 Web Asset Intelligence tables

Revision ID: p400_22
Revises: p400_21
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "p400_22"
down_revision: Union[str, Sequence[str], None] = "p400_21"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = set(inspector.get_table_names())
    if "asset_sessions" not in existing:
        op.create_table(
            "asset_sessions",
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=512), nullable=False),
            sa.Column("profile", sa.String(length=64), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default='completed'),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.PrimaryKeyConstraint('session_id'),
        )
        op.create_index("ix_asset_sessions_target", "asset_sessions", ['target'], unique=False)
        op.create_index("ix_asset_sessions_created_at", "asset_sessions", ['created_at'], unique=False)
    if "asset_observations" not in existing:
        op.create_table(
            "asset_observations",
            sa.Column("observation_id", sa.String(length=64), nullable=False),
            sa.Column("asset_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("url", sa.Text(), nullable=False),
            sa.Column("source_page", sa.Text(), nullable=True),
            sa.Column("tag_name", sa.String(length=32), nullable=True),
            sa.Column("attribute_name", sa.String(length=32), nullable=True),
            sa.Column("status_code", sa.Integer(), nullable=True),
            sa.Column("content_type", sa.String(length=128), nullable=True),
            sa.Column("content_length", sa.Integer(), nullable=True),
            sa.Column("hash_sha256", sa.String(length=64), nullable=True),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("provenance", sa.String(length=64), nullable=False),
            sa.PrimaryKeyConstraint('observation_id'),
        )
        op.create_index("ix_asset_obs_asset_id", "asset_observations", ['asset_id'], unique=False)
        op.create_index("ix_asset_obs_session_id", "asset_observations", ['session_id'], unique=False)
    if "asset_libraries" not in existing:
        op.create_table(
            "asset_libraries",
            sa.Column("identification_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("asset_id", sa.String(length=64), nullable=False),
            sa.Column("name", sa.String(length=128), nullable=False),
            sa.Column("version", sa.String(length=64), nullable=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default='0.8'),
            sa.Column("detection_method", sa.String(length=64), nullable=False, server_default='signature'),
            sa.Column("evidence_json", sa.Text(), nullable=True),
            sa.PrimaryKeyConstraint('identification_id'),
        )
        op.create_index("ix_asset_lib_session", "asset_libraries", ['session_id'], unique=False)
        op.create_index("ix_asset_lib_name", "asset_libraries", ['name'], unique=False)
    if "asset_dependencies" not in existing:
        op.create_table(
            "asset_dependencies",
            sa.Column("dependency_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("source_url", sa.Text(), nullable=False),
            sa.Column("target_url", sa.Text(), nullable=False),
            sa.Column("relationship_type", sa.String(length=64), nullable=False),
            sa.Column("context", sa.String(length=128), nullable=True),
            sa.Column("is_dynamic", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("confidence", sa.Float(), nullable=False, server_default='1.0'),
            sa.Column("provenance", sa.String(length=64), nullable=False),
            sa.PrimaryKeyConstraint('dependency_id'),
        )
        op.create_index("ix_asset_dep_session", "asset_dependencies", ['session_id'], unique=False)
        op.create_index("ix_asset_dep_rel", "asset_dependencies", ['relationship_type'], unique=False)
    if "asset_changes" not in existing:
        op.create_table(
            "asset_changes",
            sa.Column("change_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("asset_url", sa.Text(), nullable=False),
            sa.Column("change_type", sa.String(length=64), nullable=False),
            sa.Column("previous_value", sa.Text(), nullable=True),
            sa.Column("current_value", sa.Text(), nullable=True),
            sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("details_json", sa.Text(), nullable=True),
            sa.PrimaryKeyConstraint('change_id'),
        )
        op.create_index("ix_asset_changes_session", "asset_changes", ['session_id'], unique=False)
        op.create_index("ix_asset_changes_type", "asset_changes", ['change_type'], unique=False)

def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())
    if "asset_changes" in existing:
        op.drop_table("asset_changes")
    if "asset_dependencies" in existing:
        op.drop_table("asset_dependencies")
    if "asset_libraries" in existing:
        op.drop_table("asset_libraries")
    if "asset_observations" in existing:
        op.drop_table("asset_observations")
    if "asset_sessions" in existing:
        op.drop_table("asset_sessions")
