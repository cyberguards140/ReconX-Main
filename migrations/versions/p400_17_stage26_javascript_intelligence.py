"""Stage 26 JavaScript Intelligence tables

Revision ID: p400_17
Revises: p400_16
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "p400_17"
down_revision: Union[str, Sequence[str], None] = "p400_16"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = set(inspector.get_table_names())
    if "javascript_assets" not in existing:
        op.create_table(
            "javascript_assets",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("asset_id", sa.String(length=64), nullable=False),
            sa.Column("url", sa.String(length=1024), nullable=False),
            sa.Column("origin", sa.String(length=256), nullable=False),
            sa.Column("content_hash", sa.String(length=64), nullable=False),
            sa.Column("size", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("content_type", sa.String(length=128), nullable=False, server_default='application/javascript'),
            sa.Column("source", sa.String(length=64), nullable=False, server_default='script_tag'),
            sa.Column("framework", sa.String(length=64), nullable=False, server_default='UNKNOWN'),
            sa.Column("tenant_id", sa.String(length=64), nullable=False, server_default='default-tenant'),
            sa.Column("discovered_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default='{}'),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_javascript_assets_url", "javascript_assets", ['url'], unique=False)
        op.create_index("ix_javascript_assets_asset_id", "javascript_assets", ['asset_id'], unique=True)
        op.create_index("ix_javascript_assets_origin", "javascript_assets", ['origin'], unique=False)
        op.create_index("ix_javascript_assets_tenant_id", "javascript_assets", ['tenant_id'], unique=False)
        op.create_index("ix_javascript_assets_content_hash", "javascript_assets", ['content_hash'], unique=False)
    if "javascript_references" not in existing:
        op.create_table(
            "javascript_references",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("reference_id", sa.String(length=64), nullable=False),
            sa.Column("asset_id", sa.String(length=64), nullable=False),
            sa.Column("reference_type", sa.String(length=32), nullable=False),
            sa.Column("raw_value", sa.Text(), nullable=False),
            sa.Column("normalized_value", sa.String(length=1024), nullable=False),
            sa.Column("source_location_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("confidence", sa.String(length=16), nullable=False, server_default='MEDIUM'),
            sa.Column("provenance", sa.String(length=64), nullable=False, server_default='AST_LITERAL'),
            sa.Column("epistemic_status", sa.String(length=32), nullable=False, server_default='OBSERVED_STATIC_REFERENCE'),
            sa.Column("tenant_id", sa.String(length=64), nullable=False, server_default='default-tenant'),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_javascript_references_reference_type", "javascript_references", ['reference_type'], unique=False)
        op.create_index("ix_javascript_references_reference_id", "javascript_references", ['reference_id'], unique=True)
        op.create_index("ix_javascript_references_tenant_id", "javascript_references", ['tenant_id'], unique=False)
        op.create_index("ix_javascript_references_normalized_value", "javascript_references", ['normalized_value'], unique=False)
        op.create_index("ix_javascript_references_asset_id", "javascript_references", ['asset_id'], unique=False)
    if "javascript_routes" not in existing:
        op.create_table(
            "javascript_routes",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=255), nullable=False),
            sa.Column("path_pattern", sa.Text(), nullable=False),
            sa.Column("framework", sa.String(length=64), nullable=False, server_default='unknown'),
            sa.Column("is_dynamic", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("dynamic_segments_json", sa.Text(), nullable=False, server_default='[]'),
            sa.Column("source_script_url", sa.Text(), nullable=False),
            sa.Column("source_page_url", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_js_routes_session", "javascript_routes", ['session_id'], unique=False)
        op.create_index("ix_js_routes_target", "javascript_routes", ['target'], unique=False)
    if "javascript_extracted_endpoints" not in existing:
        op.create_table(
            "javascript_extracted_endpoints",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=255), nullable=False),
            sa.Column("raw_reference", sa.Text(), nullable=False),
            sa.Column("normalized_url", sa.Text(), nullable=False),
            sa.Column("category", sa.String(length=64), nullable=False, server_default='rest_api'),
            sa.Column("source_script_url", sa.Text(), nullable=False),
            sa.Column("line_number", sa.Integer(), nullable=True),
            sa.Column("discovery_method", sa.String(length=64), nullable=False, server_default='static_ast'),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default='high'),
            sa.Column("is_static", sa.Boolean(), nullable=False, server_default='1'),
            sa.Column("scope_decision", sa.String(length=64), nullable=False, server_default='in_scope'),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_js_endpoints_session", "javascript_extracted_endpoints", ['session_id'], unique=False)
        op.create_index("ix_js_endpoints_target", "javascript_extracted_endpoints", ['target'], unique=False)
        op.create_index("ix_js_endpoints_category", "javascript_extracted_endpoints", ['category'], unique=False)
    if "javascript_historical_snapshots" not in existing:
        op.create_table(
            "javascript_historical_snapshots",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=255), nullable=False),
            sa.Column("total_scripts", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("total_endpoints", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("total_routes", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("endpoints_hash", sa.String(length=64), nullable=False),
            sa.Column("frameworks_json", sa.Text(), nullable=False, server_default='[]'),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_js_snapshots_session", "javascript_historical_snapshots", ['session_id'], unique=False)
        op.create_index("ix_js_snapshots_target", "javascript_historical_snapshots", ['target'], unique=False)

def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())
    if "javascript_historical_snapshots" in existing:
        op.drop_table("javascript_historical_snapshots")
    if "javascript_extracted_endpoints" in existing:
        op.drop_table("javascript_extracted_endpoints")
    if "javascript_routes" in existing:
        op.drop_table("javascript_routes")
    if "javascript_references" in existing:
        op.drop_table("javascript_references")
    if "javascript_assets" in existing:
        op.drop_table("javascript_assets")
