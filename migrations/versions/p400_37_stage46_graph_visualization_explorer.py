"""Stage 46 — Attack Surface Relationship Visualization, Saved Views & Annotations Schema.

Revision ID: p400_37
Revises: p400_36
Create Date: 2026-11-29 13:20:00.000000
"""

from alembic import op
import sqlalchemy as sa

revision = "p400_37"
down_revision = "p400_36"
branch_labels = None
depends_on = None


def _has_table(name: str) -> bool:
    conn = op.get_bind()
    return sa.inspect(conn).has_table(name)


def upgrade() -> None:
    if not _has_table("viz_saved_views"):
        op.create_table(
            "viz_saved_views",
            sa.Column("view_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default", index=True),
            sa.Column("view_name", sa.String(160), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("projection", sa.String(64), nullable=False, server_default="full"),
            sa.Column("layout", sa.String(64), nullable=False, server_default="force_directed"),
            sa.Column("filters_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("viewport_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("selected_nodes_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("hidden_nodes_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("pinned_nodes_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("snapshot_id", sa.String(64), nullable=True),
            sa.Column("created_by", sa.String(128), nullable=False, server_default="operator"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_viz_saved_views_ws_scope", "viz_saved_views", ["workspace_id", "target_scope"])

    if not _has_table("viz_annotations"):
        op.create_table(
            "viz_annotations",
            sa.Column("ann_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default", index=True),
            sa.Column("target_kind", sa.String(32), nullable=False, index=True),  # node | edge | cluster | view | comparison
            sa.Column("target_ref_id", sa.String(256), nullable=False, index=True),
            sa.Column("note_text", sa.Text(), nullable=False),
            sa.Column("tag", sa.String(64), nullable=True),
            sa.Column("author", sa.String(128), nullable=False, server_default="operator"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_viz_ann_ws_kind_ref", "viz_annotations", ["workspace_id", "target_kind", "target_ref_id"])

    if not _has_table("viz_projection_prefs"):
        op.create_table(
            "viz_projection_prefs",
            sa.Column("pref_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("preference_key", sa.String(128), nullable=False),
            sa.Column("preference_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("updated_by", sa.String(128), nullable=False, server_default="operator"),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("workspace_id", "preference_key", name="uq_viz_pref_ws_key"),
        )

    if not _has_table("viz_export_jobs"):
        op.create_table(
            "viz_export_jobs",
            sa.Column("export_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("projection", sa.String(64), nullable=False, server_default="full"),
            sa.Column("fmt", sa.String(32), nullable=False),
            sa.Column("node_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("edge_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("status", sa.String(32), nullable=False, server_default="completed"),
            sa.Column("created_by", sa.String(128), nullable=False, server_default="operator"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_viz_export_ws_ts", "viz_export_jobs", ["workspace_id", "created_at"])

    if not _has_table("viz_query_audits"):
        op.create_table(
            "viz_query_audits",
            sa.Column("audit_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("action", sa.String(64), nullable=False, index=True),
            sa.Column("actor", sa.String(128), nullable=False, server_default="system"),
            sa.Column("projection", sa.String(64), nullable=False, server_default="full"),
            sa.Column("seed_id", sa.String(256), nullable=True),
            sa.Column("depth", sa.Integer(), nullable=False, server_default="2"),
            sa.Column("node_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("edge_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("truncated", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("elapsed_ms", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_viz_audit_ws_ts", "viz_query_audits", ["workspace_id", "recorded_at"])

    if not _has_table("viz_clusters_cache"):
        op.create_table(
            "viz_clusters_cache",
            sa.Column("cluster_key", sa.String(160), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("cluster_by", sa.String(64), nullable=False),
            sa.Column("cluster_label", sa.String(512), nullable=False),
            sa.Column("member_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("member_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("computed_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_viz_clusters_ws_by", "viz_clusters_cache", ["workspace_id", "cluster_by"])


def downgrade() -> None:
    for tbl in (
        "viz_clusters_cache",
        "viz_query_audits",
        "viz_export_jobs",
        "viz_projection_prefs",
        "viz_annotations",
        "viz_saved_views",
    ):
        if _has_table(tbl):
            op.drop_table(tbl)
