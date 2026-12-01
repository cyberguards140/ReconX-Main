"""Stage 37 Frontend <-> Backend API Relationship & Application Communication Intelligence tables

Revision ID: p400_28
Revises: p400_27
Create Date: 2026-11-28 06:36:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "p400_28"
down_revision: Union[str, Sequence[str], None] = "p400_27"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())

    # 1. app_comm_sessions
    if "app_comm_sessions" not in existing:
        op.create_table(
            "app_comm_sessions",
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=512), nullable=False),
            sa.Column("profile", sa.String(length=64), nullable=False, server_default="passive_standard"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="completed"),
            sa.Column("total_applications", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_pages", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_assets", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_clients", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_call_sites", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_relationships", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("third_party_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("unmatched_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("orphaned_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("parameter_flow_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("config_json", sa.Text(), nullable=True),
            sa.Column("metrics_json", sa.Text(), nullable=True),
            sa.PrimaryKeyConstraint("session_id"),
        )
        op.create_index("ix_app_comm_sess_target", "app_comm_sessions", ["target"])
        op.create_index("ix_app_comm_sess_created", "app_comm_sessions", ["created_at"])

    # 2. app_comm_applications
    if "app_comm_applications" not in existing:
        op.create_table(
            "app_comm_applications",
            sa.Column("app_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("name", sa.String(length=256), nullable=False),
            sa.Column("origin", sa.String(length=512), nullable=False),
            sa.Column("host", sa.String(length=256), nullable=False),
            sa.Column("port", sa.Integer(), nullable=True),
            sa.Column("base_url", sa.String(length=512), nullable=False),
            sa.Column("environment", sa.String(length=64), nullable=False, server_default="unknown"),
            sa.Column("source_stage", sa.String(length=64), nullable=False),
            sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["session_id"], ["app_comm_sessions.session_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("app_id"),
        )
        op.create_index("ix_app_comm_app_sess", "app_comm_applications", ["session_id"])
        op.create_index("ix_app_comm_app_host", "app_comm_applications", ["host"])

    # 3. app_comm_pages
    if "app_comm_pages" not in existing:
        op.create_table(
            "app_comm_pages",
            sa.Column("page_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("app_id", sa.String(length=64), nullable=False),
            sa.Column("original_url", sa.Text(), nullable=False),
            sa.Column("normalized_url", sa.Text(), nullable=False),
            sa.Column("page_path", sa.Text(), nullable=False),
            sa.Column("classification", sa.String(length=64), nullable=False),
            sa.Column("title", sa.String(length=512), nullable=True),
            sa.Column("discovery_source", sa.String(length=64), nullable=False),
            sa.Column("referenced_assets_json", sa.Text(), nullable=True),
            sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["session_id"], ["app_comm_sessions.session_id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["app_id"], ["app_comm_applications.app_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("page_id"),
        )
        op.create_index("ix_app_comm_page_sess", "app_comm_pages", ["session_id"])
        op.create_index("ix_app_comm_page_app", "app_comm_pages", ["app_id"])

    # 4. app_comm_assets
    if "app_comm_assets" not in existing:
        op.create_table(
            "app_comm_assets",
            sa.Column("asset_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("app_id", sa.String(length=64), nullable=False),
            sa.Column("original_url", sa.Text(), nullable=False),
            sa.Column("normalized_url", sa.Text(), nullable=False),
            sa.Column("asset_type", sa.String(length=64), nullable=False),
            sa.Column("content_hash", sa.String(length=128), nullable=True),
            sa.Column("framework", sa.String(length=64), nullable=True),
            sa.Column("chunk_type", sa.String(length=64), nullable=True),
            sa.Column("sourcemap_url", sa.Text(), nullable=True),
            sa.Column("hosting_classification", sa.String(length=64), nullable=False),
            sa.Column("is_third_party", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("page_ids_json", sa.Text(), nullable=True),
            sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["session_id"], ["app_comm_sessions.session_id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["app_id"], ["app_comm_applications.app_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("asset_id"),
        )
        op.create_index("ix_app_comm_asset_sess", "app_comm_assets", ["session_id"])
        op.create_index("ix_app_comm_asset_app", "app_comm_assets", ["app_id"])

    # 5. app_comm_clients
    if "app_comm_clients" not in existing:
        op.create_table(
            "app_comm_clients",
            sa.Column("client_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("app_id", sa.String(length=64), nullable=False),
            sa.Column("asset_id", sa.String(length=64), nullable=False),
            sa.Column("library", sa.String(length=64), nullable=False),
            sa.Column("client_name", sa.String(length=128), nullable=False),
            sa.Column("configured_base_url", sa.Text(), nullable=True),
            sa.Column("default_header_names_json", sa.Text(), nullable=True),
            sa.Column("default_content_type", sa.String(length=128), nullable=True),
            sa.Column("evidence_state", sa.String(length=64), nullable=False),
            sa.Column("source_location", sa.Text(), nullable=False),
            sa.Column("source_line", sa.Integer(), nullable=True),
            sa.Column("is_redacted", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["session_id"], ["app_comm_sessions.session_id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["app_id"], ["app_comm_applications.app_id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["asset_id"], ["app_comm_assets.asset_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("client_id"),
        )
        op.create_index("ix_app_comm_client_sess", "app_comm_clients", ["session_id"])
        op.create_index("ix_app_comm_client_lib", "app_comm_clients", ["library"])

    # 6. app_comm_call_sites
    if "app_comm_call_sites" not in existing:
        op.create_table(
            "app_comm_call_sites",
            sa.Column("call_site_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("app_id", sa.String(length=64), nullable=False),
            sa.Column("asset_id", sa.String(length=64), nullable=False),
            sa.Column("client_id", sa.String(length=64), nullable=True),
            sa.Column("library", sa.String(length=64), nullable=False),
            sa.Column("static_pattern", sa.String(length=128), nullable=False),
            sa.Column("raw_expression_redacted", sa.Text(), nullable=False),
            sa.Column("referenced_endpoint", sa.Text(), nullable=False),
            sa.Column("http_method", sa.String(length=16), nullable=True),
            sa.Column("resolution_classification", sa.String(length=64), nullable=False),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("evidence_state", sa.String(length=64), nullable=False),
            sa.Column("source_location", sa.Text(), nullable=False),
            sa.Column("source_line", sa.Integer(), nullable=True),
            sa.Column("parameter_names_json", sa.Text(), nullable=True),
            sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["session_id"], ["app_comm_sessions.session_id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["asset_id"], ["app_comm_assets.asset_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("call_site_id"),
        )
        op.create_index("ix_app_comm_cs_sess", "app_comm_call_sites", ["session_id"])
        op.create_index("ix_app_comm_cs_asset", "app_comm_call_sites", ["asset_id"])

    # 7. app_comm_relationships
    if "app_comm_relationships" not in existing:
        op.create_table(
            "app_comm_relationships",
            sa.Column("relationship_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("app_id", sa.String(length=64), nullable=False),
            sa.Column("page_id", sa.String(length=64), nullable=True),
            sa.Column("asset_id", sa.String(length=64), nullable=True),
            sa.Column("client_id", sa.String(length=64), nullable=True),
            sa.Column("call_site_id", sa.String(length=64), nullable=True),
            sa.Column("endpoint_id", sa.String(length=64), nullable=True),
            sa.Column("endpoint_url", sa.Text(), nullable=False),
            sa.Column("endpoint_host", sa.String(length=256), nullable=False),
            sa.Column("endpoint_path", sa.Text(), nullable=False),
            sa.Column("http_method", sa.String(length=16), nullable=False),
            sa.Column("api_group", sa.String(length=128), nullable=True),
            sa.Column("spec_operation_id", sa.String(length=256), nullable=True),
            sa.Column("classification", sa.String(length=64), nullable=False),
            sa.Column("protocol", sa.String(length=32), nullable=False),
            sa.Column("direction", sa.String(length=64), nullable=False),
            sa.Column("service_category", sa.String(length=64), nullable=False),
            sa.Column("evidence_state", sa.String(length=64), nullable=False),
            sa.Column("relationship_state", sa.String(length=32), nullable=False),
            sa.Column("is_third_party", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("rules_json", sa.Text(), nullable=True),
            sa.Column("supporting_evidence_json", sa.Text(), nullable=True),
            sa.Column("conflicting_evidence_json", sa.Text(), nullable=True),
            sa.Column("algorithm_version", sa.String(length=32), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["session_id"], ["app_comm_sessions.session_id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["app_id"], ["app_comm_applications.app_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("relationship_id"),
        )
        op.create_index("ix_app_comm_rel_sess", "app_comm_relationships", ["session_id"])
        op.create_index("ix_app_comm_rel_app", "app_comm_relationships", ["app_id"])
        op.create_index("ix_app_comm_rel_host", "app_comm_relationships", ["endpoint_host"])
        op.create_index("ix_app_comm_rel_cls", "app_comm_relationships", ["classification"])
        op.create_index("ix_app_comm_rel_ev", "app_comm_relationships", ["evidence_state"])

    # 8. app_comm_group_associations
    if "app_comm_group_associations" not in existing:
        op.create_table(
            "app_comm_group_associations",
            sa.Column("assoc_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("app_id", sa.String(length=64), nullable=False),
            sa.Column("api_group_name", sa.String(length=128), nullable=False),
            sa.Column("backend_host", sa.String(length=256), nullable=False),
            sa.Column("base_url", sa.String(length=512), nullable=False),
            sa.Column("service_category", sa.String(length=64), nullable=False),
            sa.Column("protocol", sa.String(length=32), nullable=False),
            sa.Column("is_third_party", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("endpoint_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("relationship_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("evidence_state", sa.String(length=64), nullable=False),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
            sa.ForeignKeyConstraint(["session_id"], ["app_comm_sessions.session_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("assoc_id"),
        )
        op.create_index("ix_app_comm_grp_sess", "app_comm_group_associations", ["session_id"])

    # 9. app_comm_parameter_flows
    if "app_comm_parameter_flows" not in existing:
        op.create_table(
            "app_comm_parameter_flows",
            sa.Column("flow_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("relationship_id", sa.String(length=64), nullable=False),
            sa.Column("app_id", sa.String(length=64), nullable=False),
            sa.Column("asset_id", sa.String(length=64), nullable=True),
            sa.Column("call_site_id", sa.String(length=64), nullable=True),
            sa.Column("endpoint_path", sa.Text(), nullable=False),
            sa.Column("param_key_id", sa.String(length=64), nullable=True),
            sa.Column("param_name", sa.String(length=256), nullable=False),
            sa.Column("location", sa.String(length=32), nullable=False),
            sa.Column("structural_path", sa.Text(), nullable=False),
            sa.Column("declared_type", sa.String(length=64), nullable=True),
            sa.Column("requiredness", sa.String(length=32), nullable=False),
            sa.Column("sensitivity_label", sa.String(length=64), nullable=False),
            sa.Column("source_evidence", sa.String(length=64), nullable=False),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("is_redacted", sa.Boolean(), nullable=False, server_default="1"),
            sa.ForeignKeyConstraint(["session_id"], ["app_comm_sessions.session_id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["relationship_id"], ["app_comm_relationships.relationship_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("flow_id"),
        )
        op.create_index("ix_app_comm_flow_sess", "app_comm_parameter_flows", ["session_id"])
        op.create_index("ix_app_comm_flow_rel", "app_comm_parameter_flows", ["relationship_id"])

    # 10. app_comm_unmatched_orphans
    if "app_comm_unmatched_orphans" not in existing:
        op.create_table(
            "app_comm_unmatched_orphans",
            sa.Column("item_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("kind", sa.String(length=64), nullable=False),
            sa.Column("app_id", sa.String(length=64), nullable=True),
            sa.Column("asset_id", sa.String(length=64), nullable=True),
            sa.Column("endpoint_id", sa.String(length=64), nullable=True),
            sa.Column("subject", sa.Text(), nullable=False),
            sa.Column("http_method", sa.String(length=16), nullable=True),
            sa.Column("possible_explanation", sa.String(length=64), nullable=False),
            sa.Column("evidence_state", sa.String(length=64), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["session_id"], ["app_comm_sessions.session_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("item_id"),
        )
        op.create_index("ix_app_comm_uo_sess", "app_comm_unmatched_orphans", ["session_id"])
        op.create_index("ix_app_comm_uo_kind", "app_comm_unmatched_orphans", ["kind"])

    # 11. app_comm_snapshots
    if "app_comm_snapshots" not in existing:
        op.create_table(
            "app_comm_snapshots",
            sa.Column("snapshot_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=512), nullable=False),
            sa.Column("canonical_key", sa.String(length=256), nullable=False),
            sa.Column("content_sha256", sa.String(length=64), nullable=False),
            sa.Column("total_relationships", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("digest_json", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["session_id"], ["app_comm_sessions.session_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("snapshot_id"),
        )
        op.create_index("ix_app_comm_snap_key", "app_comm_snapshots", ["canonical_key"])

    # 12. app_comm_changes
    if "app_comm_changes" not in existing:
        op.create_table(
            "app_comm_changes",
            sa.Column("change_id", sa.String(length=64), nullable=False),
            sa.Column("baseline_snapshot_id", sa.String(length=64), nullable=False),
            sa.Column("current_snapshot_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=512), nullable=False),
            sa.Column("subject_identity", sa.Text(), nullable=False),
            sa.Column("change_type", sa.String(length=64), nullable=False),
            sa.Column("field_changed", sa.String(length=128), nullable=False),
            sa.Column("before_summary", sa.Text(), nullable=True),
            sa.Column("after_summary", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("change_id"),
        )
        op.create_index("ix_app_comm_chg_base", "app_comm_changes", ["baseline_snapshot_id"])
        op.create_index("ix_app_comm_chg_curr", "app_comm_changes", ["current_snapshot_id"])


def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())

    for tbl in [
        "app_comm_changes",
        "app_comm_snapshots",
        "app_comm_unmatched_orphans",
        "app_comm_parameter_flows",
        "app_comm_group_associations",
        "app_comm_relationships",
        "app_comm_call_sites",
        "app_comm_clients",
        "app_comm_assets",
        "app_comm_pages",
        "app_comm_applications",
        "app_comm_sessions",
    ]:
        if tbl in existing:
            op.drop_table(tbl)
