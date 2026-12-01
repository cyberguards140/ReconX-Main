"""Stage 36 API Parameter & Query-String Intelligence tables

Revision ID: p400_27
Revises: p400_26
Create Date: 2026-11-28 05:40:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "p400_27"
down_revision: Union[str, Sequence[str], None] = "p400_26"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())

    # 1. api_param_sessions
    if "api_param_sessions" not in existing:
        op.create_table(
            "api_param_sessions",
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=512), nullable=False),
            sa.Column("profile", sa.String(length=64), nullable=False, server_default="passive_standard"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="completed"),
            sa.Column("total_parameters", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_occurrences", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("query_string_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("body_property_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("header_cookie_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("graphql_param_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("sensitive_candidates_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("conflict_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("shared_group_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("config_json", sa.Text(), nullable=True),
            sa.Column("metrics_json", sa.Text(), nullable=True),
            sa.PrimaryKeyConstraint("session_id"),
        )
        op.create_index("ix_api_param_sess_target", "api_param_sessions", ["target"])
        op.create_index("ix_api_param_sess_status", "api_param_sessions", ["status"])
        op.create_index("ix_api_param_sess_created", "api_param_sessions", ["created_at"])

    # 2. api_param_records
    if "api_param_records" not in existing:
        op.create_table(
            "api_param_records",
            sa.Column("param_key_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("application", sa.String(length=256), nullable=False),
            sa.Column("host", sa.String(length=256), nullable=False),
            sa.Column("endpoint_id", sa.String(length=64), nullable=True),
            sa.Column("endpoint_path", sa.Text(), nullable=False),
            sa.Column("http_method", sa.String(length=16), nullable=False),
            sa.Column("original_name", sa.String(length=512), nullable=False),
            sa.Column("normalized_name", sa.String(length=512), nullable=False),
            sa.Column("structural_path", sa.Text(), nullable=False),
            sa.Column("location", sa.String(length=32), nullable=False),
            sa.Column("original_location", sa.String(length=32), nullable=False),
            sa.Column("structural_type", sa.String(length=32), nullable=False),
            sa.Column("declared_type", sa.String(length=64), nullable=True),
            sa.Column("declared_format", sa.String(length=64), nullable=True),
            sa.Column("requiredness", sa.String(length=32), nullable=False),
            sa.Column("evidence_types_json", sa.Text(), nullable=True),
            sa.Column("primary_evidence", sa.String(length=64), nullable=False),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("sensitivity_label", sa.String(length=64), nullable=False),
            sa.Column("sensitivity_reasons_json", sa.Text(), nullable=True),
            sa.Column("semantic_category", sa.String(length=64), nullable=False),
            sa.Column("enum_json", sa.Text(), nullable=True),
            sa.Column("constraints_json", sa.Text(), nullable=True),
            sa.Column("default_value_redacted", sa.Text(), nullable=True),
            sa.Column("occurrence_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("is_redacted", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["session_id"], ["api_param_sessions.session_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("param_key_id"),
        )
        op.create_index("ix_api_param_rec_sess", "api_param_records", ["session_id"])
        op.create_index("ix_api_param_rec_host", "api_param_records", ["host"])
        op.create_index("ix_api_param_rec_path", "api_param_records", ["endpoint_path"])
        op.create_index("ix_api_param_rec_method", "api_param_records", ["http_method"])
        op.create_index("ix_api_param_rec_name", "api_param_records", ["normalized_name"])
        op.create_index("ix_api_param_rec_loc", "api_param_records", ["location"])
        op.create_index("ix_api_param_rec_sens", "api_param_records", ["sensitivity_label"])

    # 3. api_param_occurrences
    if "api_param_occurrences" not in existing:
        op.create_table(
            "api_param_occurrences",
            sa.Column("occurrence_id", sa.String(length=64), nullable=False),
            sa.Column("param_key_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("source_stage", sa.String(length=32), nullable=False),
            sa.Column("source_type", sa.String(length=32), nullable=False),
            sa.Column("source_location", sa.Text(), nullable=False),
            sa.Column("source_line", sa.Integer(), nullable=True),
            sa.Column("expression_context", sa.Text(), nullable=True),
            sa.Column("original_encoded_name", sa.String(length=512), nullable=False),
            sa.Column("decoded_name", sa.String(length=512), nullable=False),
            sa.Column("has_empty_value", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("occurrence_index", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("value_redacted_summary", sa.String(length=256), nullable=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["param_key_id"], ["api_param_records.param_key_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("occurrence_id"),
        )
        op.create_index("ix_api_param_occ_key", "api_param_occurrences", ["param_key_id"])
        op.create_index("ix_api_param_occ_sess", "api_param_occurrences", ["session_id"])
        op.create_index("ix_api_param_occ_stage", "api_param_occurrences", ["source_stage"])

    # 4. api_param_sources
    if "api_param_sources" not in existing:
        op.create_table(
            "api_param_sources",
            sa.Column("source_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("source_stage", sa.String(length=32), nullable=False),
            sa.Column("source_ref", sa.Text(), nullable=False),
            sa.Column("records_extracted", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("status", sa.String(length=32), nullable=False),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["session_id"], ["api_param_sessions.session_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("source_id"),
        )
        op.create_index("ix_api_param_src_sess", "api_param_sources", ["session_id"])

    # 5. api_param_query_structures
    if "api_param_query_structures" not in existing:
        op.create_table(
            "api_param_query_structures",
            sa.Column("qs_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("param_key_id", sa.String(length=64), nullable=False),
            sa.Column("endpoint_path", sa.Text(), nullable=False),
            sa.Column("source_url_redacted", sa.Text(), nullable=False),
            sa.Column("raw_encoded_key", sa.String(length=512), nullable=False),
            sa.Column("normalized_key", sa.String(length=512), nullable=False),
            sa.Column("notation_style", sa.String(length=32), nullable=False),
            sa.Column("separator_used", sa.String(length=8), nullable=False),
            sa.Column("occurrence_position", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("duplicate_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("has_empty_value", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("associated_page", sa.Text(), nullable=True),
            sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["param_key_id"], ["api_param_records.param_key_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("qs_id"),
        )
        op.create_index("ix_api_param_qs_sess", "api_param_query_structures", ["session_id"])
        op.create_index("ix_api_param_qs_key", "api_param_query_structures", ["normalized_key"])

    # 6. api_param_body_properties
    if "api_param_body_properties" not in existing:
        op.create_table(
            "api_param_body_properties",
            sa.Column("prop_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("param_key_id", sa.String(length=64), nullable=False),
            sa.Column("spec_id", sa.String(length=64), nullable=True),
            sa.Column("operation_id", sa.String(length=256), nullable=True),
            sa.Column("content_type", sa.String(length=256), nullable=False),
            sa.Column("parent_schema", sa.String(length=256), nullable=True),
            sa.Column("parent_path", sa.Text(), nullable=True),
            sa.Column("property_name", sa.String(length=256), nullable=False),
            sa.Column("structural_path", sa.Text(), nullable=False),
            sa.Column("array_depth", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("is_additional_properties", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("composition_origin", sa.String(length=32), nullable=False),
            sa.Column("declared_type", sa.String(length=64), nullable=True),
            sa.Column("declared_format", sa.String(length=64), nullable=True),
            sa.Column("requiredness", sa.String(length=32), nullable=False),
            sa.Column("schema_version", sa.String(length=64), nullable=True),
            sa.ForeignKeyConstraint(["param_key_id"], ["api_param_records.param_key_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("prop_id"),
        )
        op.create_index("ix_api_param_body_sess", "api_param_body_properties", ["session_id"])
        op.create_index("ix_api_param_body_path", "api_param_body_properties", ["structural_path"])

    # 7. api_param_header_cookies
    if "api_param_header_cookies" not in existing:
        op.create_table(
            "api_param_header_cookies",
            sa.Column("hc_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("param_key_id", sa.String(length=64), nullable=False),
            sa.Column("kind", sa.String(length=16), nullable=False),
            sa.Column("original_name", sa.String(length=256), nullable=False),
            sa.Column("normalized_name", sa.String(length=256), nullable=False),
            sa.Column("category", sa.String(length=64), nullable=False),
            sa.Column("cookie_secure", sa.Boolean(), nullable=True),
            sa.Column("cookie_http_only", sa.Boolean(), nullable=True),
            sa.Column("cookie_same_site", sa.String(length=32), nullable=True),
            sa.Column("cookie_domain", sa.String(length=256), nullable=True),
            sa.Column("cookie_path", sa.String(length=512), nullable=True),
            sa.Column("is_redacted", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("observed_count", sa.Integer(), nullable=False, server_default="1"),
            sa.ForeignKeyConstraint(["param_key_id"], ["api_param_records.param_key_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("hc_id"),
        )
        op.create_index("ix_api_param_hc_sess", "api_param_header_cookies", ["session_id"])
        op.create_index("ix_api_param_hc_name", "api_param_header_cookies", ["normalized_name"])

    # 8. api_param_graphql_params
    if "api_param_graphql_params" not in existing:
        op.create_table(
            "api_param_graphql_params",
            sa.Column("gql_param_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("param_key_id", sa.String(length=64), nullable=False),
            sa.Column("endpoint_url", sa.Text(), nullable=True),
            sa.Column("operation_type", sa.String(length=32), nullable=False),
            sa.Column("operation_name", sa.String(length=256), nullable=True),
            sa.Column("param_kind", sa.String(length=32), nullable=False),
            sa.Column("param_name", sa.String(length=256), nullable=False),
            sa.Column("declared_type", sa.String(length=128), nullable=True),
            sa.Column("is_required", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("has_default", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("default_value_redacted", sa.String(length=256), nullable=True),
            sa.Column("source_script_url", sa.Text(), nullable=True),
            sa.Column("source_line", sa.Integer(), nullable=True),
            sa.ForeignKeyConstraint(["param_key_id"], ["api_param_records.param_key_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("gql_param_id"),
        )
        op.create_index("ix_api_param_gql_sess", "api_param_graphql_params", ["session_id"])
        op.create_index("ix_api_param_gql_op", "api_param_graphql_params", ["operation_name"])

    # 9. api_param_correlations
    if "api_param_correlations" not in existing:
        op.create_table(
            "api_param_correlations",
            sa.Column("correlation_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("endpoint_path", sa.Text(), nullable=False),
            sa.Column("http_method", sa.String(length=16), nullable=False),
            sa.Column("param_name", sa.String(length=512), nullable=False),
            sa.Column("classification", sa.String(length=64), nullable=False),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("source_stages_json", sa.Text(), nullable=True),
            sa.Column("doc_present", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("js_present", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("url_present", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("http_present", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("historical_present", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("candidate_ids_json", sa.Text(), nullable=True),
            sa.Column("reasons_json", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["session_id"], ["api_param_sessions.session_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("correlation_id"),
        )
        op.create_index("ix_api_param_corr_sess", "api_param_correlations", ["session_id"])
        op.create_index("ix_api_param_corr_cls", "api_param_correlations", ["classification"])

    # 10. api_param_shared_groups
    if "api_param_shared_groups" not in existing:
        op.create_table(
            "api_param_shared_groups",
            sa.Column("group_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("normalized_name", sa.String(length=512), nullable=False),
            sa.Column("semantic_category", sa.String(length=64), nullable=False),
            sa.Column("endpoint_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("application_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("endpoints_json", sa.Text(), nullable=True),
            sa.Column("api_groups_json", sa.Text(), nullable=True),
            sa.Column("locations_json", sa.Text(), nullable=True),
            sa.Column("evidence_confidence", sa.Float(), nullable=False, server_default="0.7"),
            sa.ForeignKeyConstraint(["session_id"], ["api_param_sessions.session_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("group_id"),
        )
        op.create_index("ix_api_param_grp_sess", "api_param_shared_groups", ["session_id"])
        op.create_index("ix_api_param_grp_name", "api_param_shared_groups", ["normalized_name"])

    # 11. api_param_conflicts
    if "api_param_conflicts" not in existing:
        op.create_table(
            "api_param_conflicts",
            sa.Column("conflict_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("endpoint_path", sa.Text(), nullable=False),
            sa.Column("http_method", sa.String(length=16), nullable=False),
            sa.Column("param_name", sa.String(length=512), nullable=False),
            sa.Column("conflict_kind", sa.String(length=64), nullable=False),
            sa.Column("source_a", sa.String(length=64), nullable=False),
            sa.Column("source_b", sa.String(length=64), nullable=False),
            sa.Column("detail_a", sa.Text(), nullable=True),
            sa.Column("detail_b", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["session_id"], ["api_param_sessions.session_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("conflict_id"),
        )
        op.create_index("ix_api_param_conf_sess", "api_param_conflicts", ["session_id"])
        op.create_index("ix_api_param_conf_kind", "api_param_conflicts", ["conflict_kind"])

    # 12. api_param_snapshots
    if "api_param_snapshots" not in existing:
        op.create_table(
            "api_param_snapshots",
            sa.Column("snapshot_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=512), nullable=False),
            sa.Column("canonical_key", sa.String(length=256), nullable=False),
            sa.Column("content_sha256", sa.String(length=64), nullable=False),
            sa.Column("total_parameters", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("digest_json", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["session_id"], ["api_param_sessions.session_id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("snapshot_id"),
        )
        op.create_index("ix_api_param_snap_key", "api_param_snapshots", ["canonical_key"])
        op.create_index("ix_api_param_snap_created", "api_param_snapshots", ["created_at"])

    # 13. api_param_changes
    if "api_param_changes" not in existing:
        op.create_table(
            "api_param_changes",
            sa.Column("change_id", sa.String(length=64), nullable=False),
            sa.Column("baseline_snapshot_id", sa.String(length=64), nullable=False),
            sa.Column("current_snapshot_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=512), nullable=False),
            sa.Column("param_identity", sa.Text(), nullable=False),
            sa.Column("change_type", sa.String(length=64), nullable=False),
            sa.Column("field_changed", sa.String(length=128), nullable=False),
            sa.Column("before_summary", sa.Text(), nullable=True),
            sa.Column("after_summary", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("change_id"),
        )
        op.create_index("ix_api_param_chg_base", "api_param_changes", ["baseline_snapshot_id"])
        op.create_index("ix_api_param_chg_curr", "api_param_changes", ["current_snapshot_id"])


def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())

    for tbl in [
        "api_param_changes",
        "api_param_snapshots",
        "api_param_conflicts",
        "api_param_shared_groups",
        "api_param_correlations",
        "api_param_graphql_params",
        "api_param_header_cookies",
        "api_param_body_properties",
        "api_param_query_structures",
        "api_param_sources",
        "api_param_occurrences",
        "api_param_records",
        "api_param_sessions",
    ]:
        if tbl in existing:
            op.drop_table(tbl)
