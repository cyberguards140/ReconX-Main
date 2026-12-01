"""Stage 32 JS Asset Intelligence tables

Revision ID: p400_23
Revises: p400_22
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "p400_23"
down_revision: Union[str, Sequence[str], None] = "p400_22"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = set(inspector.get_table_names())
    if "js_discovery_sessions" not in existing:
        op.create_table(
            "js_discovery_sessions",
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=512), nullable=False),
            sa.Column("profile", sa.String(length=64), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default='completed'),
            sa.Column("total_scripts", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("total_inline", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("total_chunks", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("cdn_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.PrimaryKeyConstraint('session_id'),
        )
        op.create_index("ix_js_sess_target", "js_discovery_sessions", ['target'], unique=False)
        op.create_index("ix_js_sess_created_at", "js_discovery_sessions", ['created_at'], unique=False)
    if "js_inventory_assets" not in existing:
        op.create_table(
            "js_inventory_assets",
            sa.Column("asset_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("url", sa.Text(), nullable=False),
            sa.Column("normalized_url", sa.Text(), nullable=False),
            sa.Column("origin", sa.String(length=256), nullable=False),
            sa.Column("hostname", sa.String(length=256), nullable=False),
            sa.Column("script_category", sa.String(length=64), nullable=False),
            sa.Column("lifecycle_status", sa.String(length=64), nullable=False),
            sa.Column("hosting_classification", sa.String(length=64), nullable=False),
            sa.Column("cdn_provider", sa.String(length=128), nullable=True),
            sa.Column("build_tool", sa.String(length=64), nullable=False, server_default='unknown'),
            sa.Column("content_length", sa.Integer(), nullable=True),
            sa.Column("hash_sha256", sa.String(length=64), nullable=True),
            sa.Column("has_source_map", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("source_map_url", sa.Text(), nullable=True),
            sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("is_historical", sa.Boolean(), nullable=False, server_default='0'),
            sa.PrimaryKeyConstraint('asset_id'),
        )
        op.create_index("ix_js_inv_session", "js_inventory_assets", ['session_id'], unique=False)
        op.create_index("ix_js_inv_hostname", "js_inventory_assets", ['hostname'], unique=False)
        op.create_index("ix_js_inv_category", "js_inventory_assets", ['script_category'], unique=False)
        op.create_index("ix_js_inv_hash", "js_inventory_assets", ['hash_sha256'], unique=False)
    if "js_inline_scripts" not in existing:
        op.create_table(
            "js_inline_scripts",
            sa.Column("inline_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("source_page_url", sa.Text(), nullable=False),
            sa.Column("position_index", sa.Integer(), nullable=False),
            sa.Column("script_type", sa.String(length=64), nullable=False),
            sa.Column("char_length", sa.Integer(), nullable=False),
            sa.Column("byte_length", sa.Integer(), nullable=False),
            sa.Column("hash_sha256", sa.String(length=64), nullable=False),
            sa.Column("has_module_syntax", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("has_source_map_url", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("source_map_url", sa.Text(), nullable=True),
            sa.Column("extracted_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('inline_id'),
        )
        op.create_index("ix_js_inl_session", "js_inline_scripts", ['session_id'], unique=False)
        op.create_index("ix_js_inl_hash", "js_inline_scripts", ['hash_sha256'], unique=False)
    if "js_dependencies" not in existing:
        op.create_table(
            "js_dependencies",
            sa.Column("edge_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("source_id", sa.Text(), nullable=False),
            sa.Column("target_id", sa.Text(), nullable=False),
            sa.Column("relationship_type", sa.String(length=64), nullable=False),
            sa.Column("context", sa.String(length=128), nullable=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default='1.0'),
            sa.Column("provenance", sa.String(length=64), nullable=False),
            sa.PrimaryKeyConstraint('edge_id'),
        )
        op.create_index("ix_js_dep_session", "js_dependencies", ['session_id'], unique=False)
        op.create_index("ix_js_dep_type", "js_dependencies", ['relationship_type'], unique=False)
    if "js_manifests" not in existing:
        op.create_table(
            "js_manifests",
            sa.Column("manifest_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("manifest_type", sa.String(length=64), nullable=False),
            sa.Column("manifest_url", sa.Text(), nullable=False),
            sa.Column("chunks_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("entry_points_json", sa.Text(), nullable=True),
            sa.Column("routes_map_json", sa.Text(), nullable=True),
            sa.PrimaryKeyConstraint('manifest_id'),
        )
        op.create_index("ix_js_man_session", "js_manifests", ['session_id'], unique=False)

def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())
    if "js_manifests" in existing:
        op.drop_table("js_manifests")
    if "js_dependencies" in existing:
        op.drop_table("js_dependencies")
    if "js_inline_scripts" in existing:
        op.drop_table("js_inline_scripts")
    if "js_inventory_assets" in existing:
        op.drop_table("js_inventory_assets")
    if "js_discovery_sessions" in existing:
        op.drop_table("js_discovery_sessions")
