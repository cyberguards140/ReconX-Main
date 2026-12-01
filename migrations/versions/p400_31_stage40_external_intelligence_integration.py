"""Stage 40 — External Intelligence Provider Integration & Unified Intelligence Enrichment Schema.

Revision ID: p400_31
Revises: p400_30
Create Date: 2026-11-28 16:00:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "p400_31"
down_revision = "p400_30"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ext_intel_sessions",
        sa.Column("session_id", sa.String(length=64), primary_key=True),
        sa.Column("target", sa.String(length=512), nullable=False),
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
    op.create_index("ix_ext_intel_sessions_target", "ext_intel_sessions", ["target"])

    op.create_table(
        "ext_provider_registry",
        sa.Column("provider_id", sa.String(length=64), primary_key=True),
        sa.Column("display_name", sa.String(length=256), nullable=False),
        sa.Column("vendor", sa.String(length=256), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("api_version", sa.String(length=64), nullable=False),
        sa.Column("base_url", sa.String(length=512), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("auth_type", sa.String(length=64), nullable=False),
        sa.Column("requires_credentials", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("requires_subscription", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("suitability", sa.String(length=64), nullable=False),
        sa.Column("health_status", sa.String(length=64), nullable=False),
        sa.Column("last_success_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_failure_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("config_json", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ext_provider_registry_cat", "ext_provider_registry", ["category"])

    op.create_table(
        "ext_provider_credential_refs",
        sa.Column("cred_ref_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "provider_id",
            sa.String(length=64),
            sa.ForeignKey("ext_provider_registry.provider_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("credential_label", sa.String(length=128), nullable=False),
        sa.Column("auth_scheme", sa.String(length=64), nullable=False),
        sa.Column("source_kind", sa.String(length=32), nullable=False),
        sa.Column("masked_preview", sa.String(length=64), nullable=False),
        sa.Column("ciphertext_b64", sa.Text(), nullable=True),
        sa.Column("nonce_b64", sa.String(length=64), nullable=True),
        sa.Column("salt_b64", sa.String(length=64), nullable=True),
        sa.Column("key_version", sa.String(length=32), nullable=False),
        sa.Column("env_var_name", sa.String(length=128), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("rotated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_ext_cred_provider", "ext_provider_credential_refs", ["provider_id"])

    op.create_table(
        "ext_provider_quotas",
        sa.Column(
            "provider_id",
            sa.String(length=64),
            sa.ForeignKey("ext_provider_registry.provider_id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("quota_source", sa.String(length=32), nullable=False),
        sa.Column("requests_made_total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("requests_made_day", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("requests_made_month", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("daily_limit", sa.Integer(), nullable=True),
        sa.Column("monthly_limit", sa.Integer(), nullable=True),
        sa.Column("rpm_limit", sa.Integer(), nullable=True),
        sa.Column("remaining_reported", sa.Integer(), nullable=True),
        sa.Column("reset_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cooldown_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("circuit_state", sa.String(length=32), nullable=False, server_default="closed"),
        sa.Column("failure_streak", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "ext_query_plans",
        sa.Column("plan_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("ext_intel_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("target", sa.String(length=512), nullable=False),
        sa.Column("query_type", sa.String(length=64), nullable=False),
        sa.Column("dry_run", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("expected_calls", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("cache_hits", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("selected_providers_json", sa.Text(), nullable=True),
        sa.Column("skipped_providers_json", sa.Text(), nullable=True),
        sa.Column("disclosure_warnings_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ext_query_plans_session", "ext_query_plans", ["session_id"])

    op.create_table(
        "ext_query_executions",
        sa.Column("exec_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("ext_intel_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("provider_id", sa.String(length=64), nullable=False),
        sa.Column("query_type", sa.String(length=64), nullable=False),
        sa.Column("query_value", sa.String(length=512), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("cache_hit", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("http_status", sa.Integer(), nullable=True),
        sa.Column("latency_ms", sa.Float(), nullable=False, server_default="0"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ext_query_exec_session", "ext_query_executions", ["session_id"])
    op.create_index("ix_ext_query_exec_provider", "ext_query_executions", ["provider_id"])

    op.create_table(
        "ext_intel_records",
        sa.Column("result_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("ext_intel_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("provider_id", sa.String(length=64), nullable=False),
        sa.Column("provider_name", sa.String(length=256), nullable=False),
        sa.Column("api_version", sa.String(length=64), nullable=False),
        sa.Column("query_type", sa.String(length=64), nullable=False),
        sa.Column("query_identifier", sa.String(length=512), nullable=False),
        sa.Column("data_category", sa.String(length=64), nullable=False),
        sa.Column("normalized_entity", sa.String(length=512), nullable=False),
        sa.Column("original_entity_ref", sa.String(length=512), nullable=True),
        sa.Column("attributes_json", sa.Text(), nullable=True),
        sa.Column("provider_confidence_raw", sa.String(length=64), nullable=True),
        sa.Column("provider_confidence_semantics", sa.String(length=256), nullable=True),
        sa.Column("source_url", sa.String(length=512), nullable=True),
        sa.Column("cache_status", sa.String(length=32), nullable=False),
        sa.Column("transformation_version", sa.String(length=32), nullable=False),
        sa.Column("limitations", sa.Text(), nullable=True),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_ext_intel_rec_session", "ext_intel_records", ["session_id"])
    op.create_index("ix_ext_intel_rec_entity", "ext_intel_records", ["normalized_entity"])

    op.create_table(
        "ext_provider_evidence",
        sa.Column("evidence_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("ext_intel_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "result_id",
            sa.String(length=64),
            sa.ForeignKey("ext_intel_records.result_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("provider_id", sa.String(length=64), nullable=False),
        sa.Column("source_category", sa.String(length=64), nullable=False),
        sa.Column("query_summary", sa.String(length=512), nullable=False),
        sa.Column("raw_reference", sa.String(length=512), nullable=True),
        sa.Column("raw_retained_excerpt", sa.Text(), nullable=True),
        sa.Column("retention_policy", sa.String(length=64), nullable=False),
        sa.Column("authorization_context", sa.String(length=256), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ext_prov_ev_session", "ext_provider_evidence", ["session_id"])

    op.create_table(
        "ext_intel_correlations",
        sa.Column("corr_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("ext_intel_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("target", sa.String(length=512), nullable=False),
        sa.Column("correlation_domain", sa.String(length=64), nullable=False),
        sa.Column("entity_value", sa.String(length=512), nullable=False),
        sa.Column("native_stage", sa.String(length=64), nullable=True),
        sa.Column("native_summary", sa.String(length=512), nullable=True),
        sa.Column("external_provider_id", sa.String(length=64), nullable=False),
        sa.Column("result_id", sa.String(length=64), nullable=False),
        sa.Column("agreement_state", sa.String(length=32), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ext_corr_session", "ext_intel_correlations", ["session_id"])

    op.create_table(
        "ext_intel_conflicts",
        sa.Column("conflict_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("ext_intel_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("entity_key", sa.String(length=512), nullable=False),
        sa.Column("conflict_kind", sa.String(length=64), nullable=False),
        sa.Column("source_a", sa.String(length=128), nullable=False),
        sa.Column("detail_a", sa.Text(), nullable=False),
        sa.Column("source_b", sa.String(length=128), nullable=False),
        sa.Column("detail_b", sa.Text(), nullable=False),
        sa.Column("resolution_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ext_conf_session", "ext_intel_conflicts", ["session_id"])

    op.create_table(
        "ext_intel_cache",
        sa.Column("cache_key", sa.String(length=128), primary_key=True),
        sa.Column("provider_id", sa.String(length=64), nullable=False),
        sa.Column("query_type", sa.String(length=64), nullable=False),
        sa.Column("normalized_query", sa.String(length=512), nullable=False),
        sa.Column("data_category", sa.String(length=64), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.Column("retention_class", sa.String(length=64), nullable=False),
        sa.Column("hit_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("purge_after", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_ext_cache_prov_q", "ext_intel_cache", ["provider_id", "query_type"])
    op.create_index("ix_ext_cache_exp", "ext_intel_cache", ["expires_at"])

    op.create_table(
        "ext_privacy_disclosures",
        sa.Column("disclosure_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("ext_intel_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("provider_id", sa.String(length=64), nullable=False),
        sa.Column("submitted_identifier", sa.String(length=512), nullable=False),
        sa.Column("identifier_kind", sa.String(length=64), nullable=False),
        sa.Column("confirmed_by_operator", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("retention_warning", sa.Text(), nullable=False),
        sa.Column("quota_impact_note", sa.String(length=256), nullable=True),
        sa.Column("blocked", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("block_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ext_priv_session", "ext_privacy_disclosures", ["session_id"])

    op.create_table(
        "ext_intel_snapshots",
        sa.Column("snapshot_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("ext_intel_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("target", sa.String(length=512), nullable=False),
        sa.Column("canonical_key", sa.String(length=128), nullable=False),
        sa.Column("schema_version", sa.String(length=32), nullable=False),
        sa.Column("content_sha256", sa.String(length=64), nullable=False),
        sa.Column("total_results", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("digest_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ext_snap_session", "ext_intel_snapshots", ["session_id"])

    op.create_table(
        "ext_intel_changes",
        sa.Column("change_id", sa.String(length=64), primary_key=True),
        sa.Column("baseline_snapshot_id", sa.String(length=64), nullable=False),
        sa.Column("current_snapshot_id", sa.String(length=64), nullable=False),
        sa.Column("target", sa.String(length=512), nullable=False),
        sa.Column("subject_identity", sa.String(length=512), nullable=False),
        sa.Column("change_type", sa.String(length=64), nullable=False),
        sa.Column("field_changed", sa.String(length=128), nullable=False),
        sa.Column("before_summary", sa.Text(), nullable=True),
        sa.Column("after_summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ext_chg_target", "ext_intel_changes", ["target"])


def downgrade() -> None:
    op.drop_table("ext_intel_changes")
    op.drop_table("ext_intel_snapshots")
    op.drop_table("ext_privacy_disclosures")
    op.drop_table("ext_intel_cache")
    op.drop_table("ext_intel_conflicts")
    op.drop_table("ext_intel_correlations")
    op.drop_table("ext_provider_evidence")
    op.drop_table("ext_intel_records")
    op.drop_table("ext_query_executions")
    op.drop_table("ext_query_plans")
    op.drop_table("ext_provider_quotas")
    op.drop_table("ext_provider_credential_refs")
    op.drop_table("ext_provider_registry")
    op.drop_table("ext_intel_sessions")
