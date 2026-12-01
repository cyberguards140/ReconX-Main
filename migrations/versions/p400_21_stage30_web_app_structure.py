"""Stage 30 Web App Structure tables

Revision ID: p400_21
Revises: p400_20
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "p400_21"
down_revision: Union[str, Sequence[str], None] = "p400_20"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = set(inspector.get_table_names())
    if "app_boundaries" not in existing:
        op.create_table(
            "app_boundaries",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("snapshot_id", sa.String(length=64), nullable=False),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("boundary_type", sa.String(length=64), nullable=False, server_default='origin_boundary'),
            sa.Column("root_url", sa.Text(), nullable=False),
            sa.Column("confidence", sa.Float(), nullable=False, server_default='1.0'),
            sa.Column("origins_json", sa.Text(), nullable=True),
            sa.Column("hostnames_json", sa.Text(), nullable=True),
            sa.Column("path_prefixes_json", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_app_boundaries_snapshot", "app_boundaries", ['snapshot_id'], unique=False)
        op.create_index("ix_app_boundaries_name", "app_boundaries", ['name'], unique=False)
    if "app_pages" not in existing:
        op.create_table(
            "app_pages",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("snapshot_id", sa.String(length=64), nullable=False),
            sa.Column("boundary_id", sa.String(length=64), nullable=True),
            sa.Column("normalized_url", sa.Text(), nullable=False),
            sa.Column("hostname", sa.String(length=255), nullable=False),
            sa.Column("path", sa.Text(), nullable=False),
            sa.Column("status_code", sa.Integer(), nullable=False, server_default='200'),
            sa.Column("component_category", sa.String(length=64), nullable=False, server_default='content_page'),
            sa.Column("title", sa.String(length=255), nullable=True),
            sa.Column("canonical_url", sa.Text(), nullable=True),
            sa.Column("forms_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("provenance", sa.String(length=64), nullable=False, server_default='directly_observed'),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_app_pages_snapshot", "app_pages", ['snapshot_id'], unique=False)
        op.create_index("ix_app_pages_boundary", "app_pages", ['boundary_id'], unique=False)
        op.create_index("ix_app_pages_category", "app_pages", ['component_category'], unique=False)
    if "app_resources" not in existing:
        op.create_table(
            "app_resources",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("snapshot_id", sa.String(length=64), nullable=False),
            sa.Column("boundary_id", sa.String(length=64), nullable=True),
            sa.Column("normalized_url", sa.Text(), nullable=False),
            sa.Column("resource_category", sa.String(length=64), nullable=False, server_default='static_resource'),
            sa.Column("mime_type", sa.String(length=128), nullable=True),
            sa.Column("size_bytes", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("is_shared", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_app_resources_snapshot", "app_resources", ['snapshot_id'], unique=False)
        op.create_index("ix_app_resources_category", "app_resources", ['resource_category'], unique=False)
    if "app_routes" not in existing:
        op.create_table(
            "app_routes",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("snapshot_id", sa.String(length=64), nullable=False),
            sa.Column("boundary_id", sa.String(length=64), nullable=True),
            sa.Column("route_pattern", sa.Text(), nullable=False),
            sa.Column("framework", sa.String(length=64), nullable=True),
            sa.Column("is_dynamic", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("confidence", sa.Float(), nullable=False, server_default='0.9'),
            sa.Column("discovered_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_app_routes_snapshot", "app_routes", ['snapshot_id'], unique=False)
    if "app_references" not in existing:
        op.create_table(
            "app_references",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("snapshot_id", sa.String(length=64), nullable=False),
            sa.Column("boundary_id", sa.String(length=64), nullable=True),
            sa.Column("source_id", sa.Text(), nullable=False),
            sa.Column("destination_id", sa.Text(), nullable=False),
            sa.Column("relationship_type", sa.String(length=64), nullable=False),
            sa.Column("provenance", sa.String(length=64), nullable=False, server_default='directly_observed'),
            sa.Column("confidence", sa.Float(), nullable=False, server_default='1.0'),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_app_references_snapshot", "app_references", ['snapshot_id'], unique=False)
        op.create_index("ix_app_references_type", "app_references", ['relationship_type'], unique=False)
    if "app_structure_snapshots" not in existing:
        op.create_table(
            "app_structure_snapshots",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=255), nullable=False),
            sa.Column("pages_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("routes_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("resources_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("apis_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("forms_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("architecture", sa.String(length=64), nullable=False, server_default='unknown'),
            sa.Column("framework", sa.String(length=64), nullable=True),
            sa.Column("summary_json", sa.Text(), nullable=True),
            sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_app_snapshots_target", "app_structure_snapshots", ['target'], unique=False)
        op.create_index("ix_app_snapshots_captured", "app_structure_snapshots", ['captured_at'], unique=False)
    if "app_structure_comparisons" not in existing:
        op.create_table(
            "app_structure_comparisons",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("base_snapshot_id", sa.String(length=64), nullable=False),
            sa.Column("target_snapshot_id", sa.String(length=64), nullable=False),
            sa.Column("changes_summary_json", sa.Text(), nullable=True),
            sa.Column("compared_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_app_comparisons_base", "app_structure_comparisons", ['base_snapshot_id'], unique=False)
        op.create_index("ix_app_comparisons_target", "app_structure_comparisons", ['target_snapshot_id'], unique=False)

def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())
    if "app_structure_comparisons" in existing:
        op.drop_table("app_structure_comparisons")
    if "app_structure_snapshots" in existing:
        op.drop_table("app_structure_snapshots")
    if "app_references" in existing:
        op.drop_table("app_references")
    if "app_routes" in existing:
        op.drop_table("app_routes")
    if "app_resources" in existing:
        op.drop_table("app_resources")
    if "app_pages" in existing:
        op.drop_table("app_pages")
    if "app_boundaries" in existing:
        op.drop_table("app_boundaries")
