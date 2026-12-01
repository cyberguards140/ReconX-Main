"""Stage 35 OpenAPI / Swagger / API Schema Discovery & Intelligence tables

Revision ID: p400_26
Revises: p400_25
Create Date: 2026-11-28 05:15:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "p400_26"
down_revision: Union[str, Sequence[str], None] = "p400_25"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = set(inspector.get_table_names())

    # 1. api_schema_sessions
    if "api_schema_sessions" not in existing:
        op.create_table(
            "api_schema_sessions",
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=512), nullable=False),
            sa.Column("profile", sa.String(length=64), nullable=False, server_default="passive_local"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="completed"),
            sa.Column("specs_discovered", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("specs_parsed", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("specs_valid", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_operations", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_parameters", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_components", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_security_schemes", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_references", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("unresolved_references", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("matched_operations", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("undocumented_endpoints", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("documented_only_operations", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("config_json", sa.Text(), nullable=True),
            sa.Column("metrics_json", sa.Text(), nullable=True),
            sa.PrimaryKeyConstraint("session_id"),
        )
        op.create_index("ix_api_schema_sess_target", "api_schema_sessions", ["target"])
        op.create_index("ix_api_schema_sess_created_at", "api_schema_sessions", ["created_at"])
        op.create_index("ix_api_schema_sess_status", "api_schema_sessions", ["status"])

    # 2. api_schema_documents
    if "api_schema_documents" not in existing:
        op.create_table(
            "api_schema_documents",
            sa.Column("spec_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=512), nullable=False),
            sa.Column("format_family", sa.String(length=64), nullable=False),
            sa.Column("declared_version", sa.String(length=64), nullable=True),
            sa.Column("detected_format", sa.String(length=64), nullable=False),
            sa.Column("source_kind", sa.String(length=32), nullable=False),
            sa.Column("source_location", sa.Text(), nullable=False),
            sa.Column("canonical_url", sa.Text(), nullable=True),
            sa.Column("content_sha256", sa.String(length=64), nullable=False),
            sa.Column("title", sa.String(length=512), nullable=True),
            sa.Column("api_version", sa.String(length=128), nullable=True),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("validation_status", sa.String(length=32), nullable=False),
            sa.Column("is_supported", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("is_partial", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("operation_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("parameter_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("component_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("security_scheme_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("unresolved_ref_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("servers_json", sa.Text(), nullable=True),
            sa.Column("tags_json", sa.Text(), nullable=True),
            sa.Column("security_requirements_json", sa.Text(), nullable=True),
            sa.Column("external_docs_json", sa.Text(), nullable=True),
            sa.Column("validation_issues_json", sa.Text(), nullable=True),
            sa.Column("raw_redacted_text", sa.Text(), nullable=True),
            sa.Column("parsed_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["session_id"], ["api_schema_sessions.session_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("spec_id"),
        )
        op.create_index("ix_api_schema_doc_session", "api_schema_documents", ["session_id"])
        op.create_index("ix_api_schema_doc_target", "api_schema_documents", ["target"])
        op.create_index("ix_api_schema_doc_format", "api_schema_documents", ["detected_format"])
        op.create_index("ix_api_schema_doc_sha256", "api_schema_documents", ["content_sha256"])
        op.create_index("ix_api_schema_doc_status", "api_schema_documents", ["validation_status"])

    # 3. api_schema_snapshots
    if "api_schema_snapshots" not in existing:
        op.create_table(
            "api_schema_snapshots",
            sa.Column("snapshot_id", sa.String(length=64), nullable=False),
            sa.Column("spec_id", sa.String(length=64), nullable=False),
            sa.Column("content_sha256", sa.String(length=64), nullable=False),
            sa.Column("canonical_key", sa.String(length=512), nullable=False),
            sa.Column("declared_version", sa.String(length=64), nullable=True),
            sa.Column("operation_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("raw_redacted_text", sa.Text(), nullable=True),
            sa.Column("normalized_digest_json", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["spec_id"], ["api_schema_documents.spec_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("snapshot_id"),
        )
        op.create_index("ix_api_schema_snap_spec", "api_schema_snapshots", ["spec_id"])
        op.create_index("ix_api_schema_snap_sha", "api_schema_snapshots", ["content_sha256"])
        op.create_index("ix_api_schema_snap_key", "api_schema_snapshots", ["canonical_key"])

    # 4. api_schema_servers
    if "api_schema_servers" not in existing:
        op.create_table(
            "api_schema_servers",
            sa.Column("server_id", sa.String(length=64), nullable=False),
            sa.Column("spec_id", sa.String(length=64), nullable=False),
            sa.Column("url", sa.Text(), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("resolved_base_url", sa.Text(), nullable=True),
            sa.Column("variables_json", sa.Text(), nullable=True),
            sa.Column("is_relative", sa.Boolean(), nullable=False, server_default="0"),
            sa.ForeignKeyConstraint(["spec_id"], ["api_schema_documents.spec_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("server_id"),
        )
        op.create_index("ix_api_schema_srv_spec", "api_schema_servers", ["spec_id"])

    # 5. api_schema_operations
    if "api_schema_operations" not in existing:
        op.create_table(
            "api_schema_operations",
            sa.Column("op_id", sa.String(length=64), nullable=False),
            sa.Column("spec_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("operation_id", sa.String(length=256), nullable=True),
            sa.Column("path", sa.Text(), nullable=False),
            sa.Column("normalized_path", sa.Text(), nullable=False),
            sa.Column("http_method", sa.String(length=16), nullable=False),
            sa.Column("base_url", sa.String(length=512), nullable=True),
            sa.Column("summary", sa.Text(), nullable=True),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("tags_json", sa.Text(), nullable=True),
            sa.Column("deprecated", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("consumes_json", sa.Text(), nullable=True),
            sa.Column("produces_json", sa.Text(), nullable=True),
            sa.Column("security_json", sa.Text(), nullable=True),
            sa.Column("external_docs_json", sa.Text(), nullable=True),
            sa.Column("servers_json", sa.Text(), nullable=True),
            sa.Column("correlation_status", sa.String(length=32), nullable=False, server_default="uncorrelated"),
            sa.Column("source_order", sa.Integer(), nullable=False, server_default="0"),
            sa.ForeignKeyConstraint(["spec_id"], ["api_schema_documents.spec_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("op_id"),
        )
        op.create_index("ix_api_schema_op_spec", "api_schema_operations", ["spec_id"])
        op.create_index("ix_api_schema_op_sess", "api_schema_operations", ["session_id"])
        op.create_index("ix_api_schema_op_norm_path", "api_schema_operations", ["normalized_path"])
        op.create_index("ix_api_schema_op_method", "api_schema_operations", ["http_method"])

    # 6. api_schema_parameters
    if "api_schema_parameters" not in existing:
        op.create_table(
            "api_schema_parameters",
            sa.Column("param_id", sa.String(length=64), nullable=False),
            sa.Column("op_id", sa.String(length=64), nullable=False),
            sa.Column("spec_id", sa.String(length=64), nullable=False),
            sa.Column("name", sa.String(length=256), nullable=False),
            sa.Column("location", sa.String(length=32), nullable=False),
            sa.Column("required", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("deprecated", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("schema_type", sa.String(length=64), nullable=True),
            sa.Column("schema_format", sa.String(length=64), nullable=True),
            sa.Column("enum_json", sa.Text(), nullable=True),
            sa.Column("default_value_redacted", sa.Text(), nullable=True),
            sa.Column("pattern", sa.Text(), nullable=True),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("schema_ref", sa.Text(), nullable=True),
            sa.ForeignKeyConstraint(["op_id"], ["api_schema_operations.op_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("param_id"),
        )
        op.create_index("ix_api_schema_param_op", "api_schema_parameters", ["op_id"])
        op.create_index("ix_api_schema_param_spec", "api_schema_parameters", ["spec_id"])
        op.create_index("ix_api_schema_param_name", "api_schema_parameters", ["name"])

    # 7. api_schema_request_bodies
    if "api_schema_request_bodies" not in existing:
        op.create_table(
            "api_schema_request_bodies",
            sa.Column("body_id", sa.String(length=64), nullable=False),
            sa.Column("op_id", sa.String(length=64), nullable=False),
            sa.Column("spec_id", sa.String(length=64), nullable=False),
            sa.Column("content_type", sa.String(length=256), nullable=False),
            sa.Column("required", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("schema_ref", sa.Text(), nullable=True),
            sa.Column("schema_summary_json", sa.Text(), nullable=True),
            sa.Column("required_fields_json", sa.Text(), nullable=True),
            sa.Column("field_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("description", sa.Text(), nullable=True),
            sa.ForeignKeyConstraint(["op_id"], ["api_schema_operations.op_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("body_id"),
        )
        op.create_index("ix_api_schema_body_op", "api_schema_request_bodies", ["op_id"])
        op.create_index("ix_api_schema_body_ct", "api_schema_request_bodies", ["content_type"])

    # 8. api_schema_responses
    if "api_schema_responses" not in existing:
        op.create_table(
            "api_schema_responses",
            sa.Column("resp_id", sa.String(length=64), nullable=False),
            sa.Column("op_id", sa.String(length=64), nullable=False),
            sa.Column("spec_id", sa.String(length=64), nullable=False),
            sa.Column("status_code", sa.String(length=16), nullable=False),
            sa.Column("content_type", sa.String(length=256), nullable=True),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("schema_ref", sa.Text(), nullable=True),
            sa.Column("schema_summary_json", sa.Text(), nullable=True),
            sa.Column("headers_json", sa.Text(), nullable=True),
            sa.ForeignKeyConstraint(["op_id"], ["api_schema_operations.op_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("resp_id"),
        )
        op.create_index("ix_api_schema_resp_op", "api_schema_responses", ["op_id"])
        op.create_index("ix_api_schema_resp_code", "api_schema_responses", ["status_code"])

    # 9. api_schema_components
    if "api_schema_components" not in existing:
        op.create_table(
            "api_schema_components",
            sa.Column("component_id", sa.String(length=64), nullable=False),
            sa.Column("spec_id", sa.String(length=64), nullable=False),
            sa.Column("component_kind", sa.String(length=64), nullable=False),
            sa.Column("name", sa.String(length=256), nullable=False),
            sa.Column("json_pointer", sa.Text(), nullable=False),
            sa.Column("schema_type", sa.String(length=64), nullable=True),
            sa.Column("required_fields_json", sa.Text(), nullable=True),
            sa.Column("properties_json", sa.Text(), nullable=True),
            sa.Column("composition_kind", sa.String(length=32), nullable=True),
            sa.Column("referenced_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("description", sa.Text(), nullable=True),
            sa.ForeignKeyConstraint(["spec_id"], ["api_schema_documents.spec_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("component_id"),
        )
        op.create_index("ix_api_schema_comp_spec", "api_schema_components", ["spec_id"])
        op.create_index("ix_api_schema_comp_name", "api_schema_components", ["name"])

    # 10. api_schema_security_schemes
    if "api_schema_security_schemes" not in existing:
        op.create_table(
            "api_schema_security_schemes",
            sa.Column("scheme_id", sa.String(length=64), nullable=False),
            sa.Column("spec_id", sa.String(length=64), nullable=False),
            sa.Column("scheme_name", sa.String(length=256), nullable=False),
            sa.Column("scheme_type", sa.String(length=64), nullable=False),
            sa.Column("http_scheme", sa.String(length=64), nullable=True),
            sa.Column("bearer_format", sa.String(length=64), nullable=True),
            sa.Column("api_key_name", sa.String(length=256), nullable=True),
            sa.Column("api_key_in", sa.String(length=32), nullable=True),
            sa.Column("flows_json", sa.Text(), nullable=True),
            sa.Column("open_id_connect_url", sa.Text(), nullable=True),
            sa.Column("scopes_json", sa.Text(), nullable=True),
            sa.Column("is_global", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("description", sa.Text(), nullable=True),
            sa.ForeignKeyConstraint(["spec_id"], ["api_schema_documents.spec_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("scheme_id"),
        )
        op.create_index("ix_api_schema_sec_spec", "api_schema_security_schemes", ["spec_id"])
        op.create_index("ix_api_schema_sec_name", "api_schema_security_schemes", ["scheme_name"])

    # 11. api_schema_references
    if "api_schema_references" not in existing:
        op.create_table(
            "api_schema_references",
            sa.Column("ref_id", sa.String(length=64), nullable=False),
            sa.Column("spec_id", sa.String(length=64), nullable=False),
            sa.Column("source_pointer", sa.Text(), nullable=False),
            sa.Column("raw_ref", sa.Text(), nullable=False),
            sa.Column("ref_kind", sa.String(length=32), nullable=False),
            sa.Column("resolution_status", sa.String(length=64), nullable=False),
            sa.Column("target_pointer", sa.Text(), nullable=True),
            sa.Column("target_component_name", sa.String(length=256), nullable=True),
            sa.Column("detail", sa.Text(), nullable=True),
            sa.ForeignKeyConstraint(["spec_id"], ["api_schema_documents.spec_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("ref_id"),
        )
        op.create_index("ix_api_schema_ref_spec", "api_schema_references", ["spec_id"])
        op.create_index("ix_api_schema_ref_status", "api_schema_references", ["resolution_status"])

    # 12. api_schema_correlations
    if "api_schema_correlations" not in existing:
        op.create_table(
            "api_schema_correlations",
            sa.Column("correlation_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("spec_id", sa.String(length=64), nullable=True),
            sa.Column("op_id", sa.String(length=64), nullable=True),
            sa.Column("endpoint_id", sa.String(length=64), nullable=True),
            sa.Column("classification", sa.String(length=64), nullable=False),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("match_reasons_json", sa.Text(), nullable=True),
            sa.Column("spec_path", sa.Text(), nullable=True),
            sa.Column("spec_method", sa.String(length=16), nullable=True),
            sa.Column("endpoint_path", sa.Text(), nullable=True),
            sa.Column("endpoint_method", sa.String(length=16), nullable=True),
            sa.Column("auth_discrepancy", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("parameter_discrepancies_json", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("correlation_id"),
        )
        op.create_index("ix_api_schema_corr_sess", "api_schema_correlations", ["session_id"])
        op.create_index("ix_api_schema_corr_spec", "api_schema_correlations", ["spec_id"])
        op.create_index("ix_api_schema_corr_class", "api_schema_correlations", ["classification"])

    # 13. api_schema_changes
    if "api_schema_changes" not in existing:
        op.create_table(
            "api_schema_changes",
            sa.Column("change_id", sa.String(length=64), nullable=False),
            sa.Column("baseline_snapshot_id", sa.String(length=64), nullable=False),
            sa.Column("current_snapshot_id", sa.String(length=64), nullable=False),
            sa.Column("spec_key", sa.String(length=512), nullable=False),
            sa.Column("category", sa.String(length=64), nullable=False),
            sa.Column("change_type", sa.String(length=32), nullable=False),
            sa.Column("impact", sa.String(length=64), nullable=False),
            sa.Column("subject_path", sa.Text(), nullable=False),
            sa.Column("before_summary", sa.Text(), nullable=True),
            sa.Column("after_summary", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("change_id"),
        )
        op.create_index("ix_api_schema_chg_base", "api_schema_changes", ["baseline_snapshot_id"])
        op.create_index("ix_api_schema_chg_curr", "api_schema_changes", ["current_snapshot_id"])

    # 14. api_schema_sources
    if "api_schema_sources" not in existing:
        op.create_table(
            "api_schema_sources",
            sa.Column("source_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("source_type", sa.String(length=64), nullable=False),
            sa.Column("source_ref", sa.Text(), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False),
            sa.Column("http_status", sa.Integer(), nullable=True),
            sa.Column("content_type", sa.String(length=256), nullable=True),
            sa.Column("byte_size", sa.Integer(), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("source_id"),
        )
        op.create_index("ix_api_schema_src_sess", "api_schema_sources", ["session_id"])
        op.create_index("ix_api_schema_src_status", "api_schema_sources", ["status"])


def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())

    for tbl in [
        "api_schema_sources",
        "api_schema_changes",
        "api_schema_correlations",
        "api_schema_references",
        "api_schema_security_schemes",
        "api_schema_components",
        "api_schema_responses",
        "api_schema_request_bodies",
        "api_schema_parameters",
        "api_schema_operations",
        "api_schema_servers",
        "api_schema_snapshots",
        "api_schema_documents",
        "api_schema_sessions",
    ]:
        if tbl in existing:
            op.drop_table(tbl)
