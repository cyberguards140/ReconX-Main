"""Stage 42 — External Tool Health, Compatibility, Version & Update Intelligence Schema.

Revision ID: p400_33
Revises: p400_32
Create Date: 2026-11-29 03:34:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "p400_33"
down_revision = "p400_32"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "th_sessions",
        sa.Column("session_id", sa.String(length=64), primary_key=True),
        sa.Column("profile", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("cancelled", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("dry_run", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("config_json", sa.Text(), nullable=True),
        sa.Column("metrics_json", sa.Text(), nullable=True),
        sa.Column("warnings_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "th_tool_records",
        sa.Column("record_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("th_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("tool_id", sa.String(length=128), nullable=False),
        sa.Column("display_name", sa.String(length=256), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("tool_type", sa.String(length=64), nullable=False),
        sa.Column("vendor", sa.String(length=256), nullable=True),
        sa.Column("overall_health", sa.String(length=64), nullable=False),
        sa.Column("execution_readiness", sa.String(length=64), nullable=False),
        sa.Column("compatibility_state", sa.String(length=64), nullable=False),
        sa.Column("update_state", sa.String(length=64), nullable=False),
        sa.Column("lifecycle_status", sa.String(length=64), nullable=False),
        sa.Column("selected_executable_path", sa.String(length=1024), nullable=True),
        sa.Column("detected_version", sa.String(length=128), nullable=True),
        sa.Column("latest_known_version", sa.String(length=128), nullable=True),
        sa.Column("user_enabled", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("retired", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("metadata_json", sa.Text(), nullable=True),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_th_tools_session_tid", "th_tool_records", ["session_id", "tool_id"])

    op.create_table(
        "th_executable_candidates",
        sa.Column("cand_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("th_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("tool_id", sa.String(length=128), nullable=False),
        sa.Column("binary_name", sa.String(length=256), nullable=False),
        sa.Column("resolved_path", sa.String(length=1024), nullable=False),
        sa.Column("symlink_target", sa.String(length=1024), nullable=True),
        sa.Column("discovery_method", sa.String(length=64), nullable=False),
        sa.Column("exists_flag", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("is_regular_file", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("permissions_octal", sa.String(length=16), nullable=True),
        sa.Column("executable_flag", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("file_size_bytes", sa.Integer(), nullable=True),
        sa.Column("sha256_prefix", sa.String(length=32), nullable=True),
        sa.Column("mtime_iso", sa.String(length=64), nullable=True),
        sa.Column("is_selected", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("identity_verified", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("discovered_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_th_cands_session_tid", "th_executable_candidates", ["session_id", "tool_id"])

    op.create_table(
        "th_version_observations",
        sa.Column("obs_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("th_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("tool_id", sa.String(length=128), nullable=False),
        sa.Column("executable_path", sa.String(length=1024), nullable=True),
        sa.Column("detection_method", sa.String(length=64), nullable=False),
        sa.Column("raw_output", sa.Text(), nullable=True),
        sa.Column("normalized_version", sa.String(length=128), nullable=True),
        sa.Column("version_scheme", sa.String(length=64), nullable=True),
        sa.Column("major", sa.Integer(), nullable=True),
        sa.Column("minor", sa.Integer(), nullable=True),
        sa.Column("patch", sa.Integer(), nullable=True),
        sa.Column("build_id", sa.String(length=128), nullable=True),
        sa.Column("release_channel", sa.String(length=32), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("error_output", sa.Text(), nullable=True),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_th_vers_session_tid", "th_version_observations", ["session_id", "tool_id"])

    op.create_table(
        "th_health_dimensions",
        sa.Column("dim_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("th_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("tool_id", sa.String(length=128), nullable=False),
        sa.Column("dimension_name", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("severity", sa.String(length=32), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("details_json", sa.Text(), nullable=True),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_th_dims_session_tid", "th_health_dimensions", ["session_id", "tool_id"])

    op.create_table(
        "th_health_checks",
        sa.Column("check_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("th_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("tool_id", sa.String(length=128), nullable=False),
        sa.Column("check_category", sa.String(length=64), nullable=False),
        sa.Column("command_or_op", sa.String(length=512), nullable=False),
        sa.Column("args_json", sa.Text(), nullable=True),
        sa.Column("timeout_seconds", sa.Float(), nullable=False, server_default="2.0"),
        sa.Column("expected_exit_code", sa.Integer(), nullable=True),
        sa.Column("actual_exit_code", sa.Integer(), nullable=True),
        sa.Column("passed", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("duration_ms", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("error_details", sa.Text(), nullable=True),
        sa.Column("evidence_ref", sa.String(length=64), nullable=True),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_th_checks_session_tid", "th_health_checks", ["session_id", "tool_id"])

    op.create_table(
        "th_compatibility_policies",
        sa.Column("policy_id", sa.String(length=64), primary_key=True),
        sa.Column("tool_id", sa.String(length=128), nullable=False),
        sa.Column("adapter_id", sa.String(length=128), nullable=True),
        sa.Column("adapter_version", sa.String(length=64), nullable=False),
        sa.Column("min_supported_version", sa.String(length=64), nullable=True),
        sa.Column("max_tested_version", sa.String(length=64), nullable=True),
        sa.Column("known_incompatible_json", sa.Text(), nullable=True),
        sa.Column("deprecated_args_json", sa.Text(), nullable=True),
        sa.Column("changed_args_json", sa.Text(), nullable=True),
        sa.Column("param_version_rules_json", sa.Text(), nullable=True),
        sa.Column("release_notes_ref", sa.String(length=512), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_th_cpol_tid", "th_compatibility_policies", ["tool_id"])

    op.create_table(
        "th_adapter_compat_records",
        sa.Column("compat_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("th_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("tool_id", sa.String(length=128), nullable=False),
        sa.Column("adapter_id", sa.String(length=128), nullable=True),
        sa.Column("installed_version", sa.String(length=128), nullable=True),
        sa.Column("compatibility_state", sa.String(length=64), nullable=False),
        sa.Column("incompatible_args_json", sa.Text(), nullable=True),
        sa.Column("warnings_json", sa.Text(), nullable=True),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_th_acomp_session_tid", "th_adapter_compat_records", ["session_id", "tool_id"])

    op.create_table(
        "th_capability_states",
        sa.Column("cap_rec_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("th_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("tool_id", sa.String(length=128), nullable=False),
        sa.Column("capability_id", sa.String(length=128), nullable=False),
        sa.Column("tool_supports", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("adapter_implements", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("registered", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("configured", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("tested", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("currently_executable", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("min_version", sa.String(length=64), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
    )
    op.create_index("ix_th_caps_session_tid", "th_capability_states", ["session_id", "tool_id"])

    op.create_table(
        "th_dependency_records",
        sa.Column("dep_rec_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("th_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("dep_id", sa.String(length=128), nullable=False),
        sa.Column("name", sa.String(length=256), nullable=False),
        sa.Column("dep_type", sa.String(length=64), nullable=False),
        sa.Column("required_flag", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("expected_version", sa.String(length=64), nullable=True),
        sa.Column("detected_version", sa.String(length=128), nullable=True),
        sa.Column("compatibility_state", sa.String(length=64), nullable=False),
        sa.Column("detection_method", sa.String(length=64), nullable=False),
        sa.Column("related_tools_json", sa.Text(), nullable=True),
        sa.Column("remediation_guidance", sa.Text(), nullable=True),
        sa.Column("docs_url", sa.String(length=512), nullable=True),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_th_deps_session", "th_dependency_records", ["session_id"])

    op.create_table(
        "th_update_advisories",
        sa.Column("upd_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("th_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("tool_id", sa.String(length=128), nullable=False),
        sa.Column("installed_version", sa.String(length=128), nullable=True),
        sa.Column("latest_known_version", sa.String(length=128), nullable=True),
        sa.Column("latest_stable_version", sa.String(length=128), nullable=True),
        sa.Column("latest_supported_version", sa.String(length=128), nullable=True),
        sa.Column("release_channel", sa.String(length=32), nullable=True),
        sa.Column("update_state", sa.String(length=64), nullable=False),
        sa.Column("lifecycle_status", sa.String(length=64), nullable=False),
        sa.Column("source_name", sa.String(length=128), nullable=True),
        sa.Column("release_url", sa.String(length=512), nullable=True),
        sa.Column("release_date", sa.String(length=64), nullable=True),
        sa.Column("advisory_summary", sa.Text(), nullable=True),
        sa.Column("breaking_changes", sa.Text(), nullable=True),
        sa.Column("manual_guidance", sa.Text(), nullable=True),
        sa.Column("target_vuln_assessed", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_th_upd_session_tid", "th_update_advisories", ["session_id", "tool_id"])

    op.create_table(
        "th_provider_health",
        sa.Column("prov_rec_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("th_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("provider_id", sa.String(length=128), nullable=False),
        sa.Column("display_name", sa.String(length=256), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("base_url", sa.String(length=512), nullable=True),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("connectivity_state", sa.String(length=64), nullable=False),
        sa.Column("auth_state", sa.String(length=64), nullable=False),
        sa.Column("rate_limit_state", sa.String(length=64), nullable=False),
        sa.Column("quota_remaining", sa.Integer(), nullable=True),
        sa.Column("latency_ms", sa.Float(), nullable=True),
        sa.Column("api_version", sa.String(length=64), nullable=True),
        sa.Column("error_category", sa.String(length=64), nullable=True),
        sa.Column("retry_eligible", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("last_success_at", sa.String(length=64), nullable=True),
        sa.Column("last_failure_at", sa.String(length=64), nullable=True),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_th_prov_session_pid", "th_provider_health", ["session_id", "provider_id"])

    op.create_table(
        "th_health_changes",
        sa.Column("change_id", sa.String(length=64), primary_key=True),
        sa.Column("baseline_session_id", sa.String(length=64), nullable=False),
        sa.Column("current_session_id", sa.String(length=64), nullable=False),
        sa.Column("tool_id", sa.String(length=128), nullable=False),
        sa.Column("change_type", sa.String(length=64), nullable=False),
        sa.Column("field_changed", sa.String(length=128), nullable=False),
        sa.Column("before_summary", sa.Text(), nullable=True),
        sa.Column("after_summary", sa.Text(), nullable=True),
        sa.Column("distinction_note", sa.Text(), nullable=True),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_th_chg_cur_tid", "th_health_changes", ["current_session_id", "tool_id"])

    op.create_table(
        "th_diagnostic_evidence",
        sa.Column("ev_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("th_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("tool_id", sa.String(length=128), nullable=False),
        sa.Column("evidence_kind", sa.String(length=64), nullable=False),
        sa.Column("truncated_flag", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("redacted_flag", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("byte_length", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("content_excerpt", sa.Text(), nullable=True),
        sa.Column("sha256_hex", sa.String(length=64), nullable=False),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_th_ev_session_tid", "th_diagnostic_evidence", ["session_id", "tool_id"])

    op.create_table(
        "th_config_settings",
        sa.Column("tool_id", sa.String(length=128), primary_key=True),
        sa.Column("selected_executable_path", sa.String(length=1024), nullable=True),
        sa.Column("user_enabled", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("custom_search_paths_json", sa.Text(), nullable=True),
        sa.Column("check_interval_seconds", sa.Integer(), nullable=False, server_default="3600"),
        sa.Column("policy_notes", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("th_config_settings")
    op.drop_index("ix_th_ev_session_tid", table_name="th_diagnostic_evidence")
    op.drop_table("th_diagnostic_evidence")
    op.drop_index("ix_th_chg_cur_tid", table_name="th_health_changes")
    op.drop_table("th_health_changes")
    op.drop_index("ix_th_prov_session_pid", table_name="th_provider_health")
    op.drop_table("th_provider_health")
    op.drop_index("ix_th_upd_session_tid", table_name="th_update_advisories")
    op.drop_table("th_update_advisories")
    op.drop_index("ix_th_deps_session", table_name="th_dependency_records")
    op.drop_table("th_dependency_records")
    op.drop_index("ix_th_caps_session_tid", table_name="th_capability_states")
    op.drop_table("th_capability_states")
    op.drop_index("ix_th_acomp_session_tid", table_name="th_adapter_compat_records")
    op.drop_table("th_adapter_compat_records")
    op.drop_index("ix_th_cpol_tid", table_name="th_compatibility_policies")
    op.drop_table("th_compatibility_policies")
    op.drop_index("ix_th_checks_session_tid", table_name="th_health_checks")
    op.drop_table("th_health_checks")
    op.drop_index("ix_th_dims_session_tid", table_name="th_health_dimensions")
    op.drop_table("th_health_dimensions")
    op.drop_index("ix_th_vers_session_tid", table_name="th_version_observations")
    op.drop_table("th_version_observations")
    op.drop_index("ix_th_cands_session_tid", table_name="th_executable_candidates")
    op.drop_table("th_executable_candidates")
    op.drop_index("ix_th_tools_session_tid", table_name="th_tool_records")
    op.drop_table("th_tool_records")
    op.drop_table("th_sessions")
