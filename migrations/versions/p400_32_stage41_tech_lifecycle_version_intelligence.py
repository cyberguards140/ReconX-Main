"""Stage 41 — Technology Lifecycle, Version Intelligence & Software Support Status Schema.

Revision ID: p400_32
Revises: p400_31
Create Date: 2026-11-28 16:31:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "p400_32"
down_revision = "p400_31"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tl_sessions",
        sa.Column("session_id", sa.String(length=64), primary_key=True),
        sa.Column("target", sa.String(length=512), nullable=False),
        sa.Column("profile", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("cancelled", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("dry_run", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("as_of_date", sa.String(length=32), nullable=True),
        sa.Column("config_json", sa.Text(), nullable=True),
        sa.Column("metrics_json", sa.Text(), nullable=True),
        sa.Column("warnings_json", sa.Text(), nullable=True),
        sa.Column("refreshed_sources_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_tl_sessions_target", "tl_sessions", ["target"])

    op.create_table(
        "tl_vendors_products",
        sa.Column("product_id", sa.String(length=128), primary_key=True),
        sa.Column("canonical_name", sa.String(length=256), nullable=False),
        sa.Column("product_name", sa.String(length=256), nullable=False),
        sa.Column("vendor_name", sa.String(length=256), nullable=False),
        sa.Column("product_family", sa.String(length=128), nullable=True),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("aliases_json", sa.Text(), nullable=True),
        sa.Column("website", sa.String(length=512), nullable=True),
        sa.Column("docs_url", sa.String(length=512), nullable=True),
        sa.Column("release_notes_url", sa.String(length=512), nullable=True),
        sa.Column("lifecycle_policy_url", sa.String(length=512), nullable=True),
        sa.Column("advisory_url", sa.String(length=512), nullable=True),
        sa.Column("versioning_scheme", sa.String(length=64), nullable=False),
        sa.Column("channels_json", sa.Text(), nullable=True),
        sa.Column("provider_ids_json", sa.Text(), nullable=True),
        sa.Column("catalogue_source", sa.String(length=128), nullable=False),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tl_vp_cat", "tl_vendors_products", ["category"])
    op.create_index("ix_tl_vp_vendor", "tl_vendors_products", ["vendor_name"])

    op.create_table(
        "tl_release_records",
        sa.Column("release_rec_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "product_id",
            sa.String(length=128),
            sa.ForeignKey("tl_vendors_products.product_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("version_str", sa.String(length=128), nullable=False),
        sa.Column("channel", sa.String(length=64), nullable=False),
        sa.Column("release_date", sa.String(length=32), nullable=True),
        sa.Column("is_maintenance", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("is_security_only", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("branch", sa.String(length=64), nullable=True),
        sa.Column("deprecated_branch", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("release_notes_summary", sa.Text(), nullable=True),
        sa.Column("source_name", sa.String(length=128), nullable=False),
        sa.Column("source_url", sa.String(length=512), nullable=True),
        sa.Column("confidence_level", sa.String(length=64), nullable=False),
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("product_id", "version_str", "source_name", name="uq_tl_release_prod_ver_src"),
    )
    op.create_index("ix_tl_rel_product", "tl_release_records", ["product_id"])

    op.create_table(
        "tl_lifecycle_policies",
        sa.Column("policy_id", sa.String(length=128), primary_key=True),
        sa.Column(
            "product_id",
            sa.String(length=128),
            sa.ForeignKey("tl_vendors_products.product_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("branch_cycle", sa.String(length=64), nullable=False),
        sa.Column("lifecycle_status", sa.String(length=64), nullable=False),
        sa.Column("initial_release_date", sa.String(length=32), nullable=True),
        sa.Column("ga_date", sa.String(length=32), nullable=True),
        sa.Column("standard_support_start", sa.String(length=32), nullable=True),
        sa.Column("standard_support_end", sa.String(length=32), nullable=True),
        sa.Column("maintenance_support_end", sa.String(length=32), nullable=True),
        sa.Column("security_support_end", sa.String(length=32), nullable=True),
        sa.Column("extended_support_end", sa.String(length=32), nullable=True),
        sa.Column("eol_announced_date", sa.String(length=32), nullable=True),
        sa.Column("eol_effective_date", sa.String(length=32), nullable=True),
        sa.Column("extended_maintenance_available", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("latest_branch_release", sa.String(length=128), nullable=True),
        sa.Column("latest_release_date", sa.String(length=32), nullable=True),
        sa.Column("date_confidence", sa.String(length=64), nullable=False),
        sa.Column("date_source", sa.String(length=128), nullable=False),
        sa.Column("vendor_terminology", sa.String(length=128), nullable=True),
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("product_id", "branch_cycle", "date_source", name="uq_tl_policy_prod_branch_src"),
    )
    op.create_index("ix_tl_pol_product", "tl_lifecycle_policies", ["product_id"])

    op.create_table(
        "tl_version_observations",
        sa.Column("obs_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("tl_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("application", sa.String(length=512), nullable=False),
        sa.Column("raw_tech_name", sa.String(length=256), nullable=False),
        sa.Column("product_id", sa.String(length=128), nullable=True),
        sa.Column("canonical_name", sa.String(length=256), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("raw_version", sa.String(length=256), nullable=True),
        sa.Column("normalized_version", sa.String(length=256), nullable=True),
        sa.Column("major", sa.Integer(), nullable=True),
        sa.Column("minor", sa.Integer(), nullable=True),
        sa.Column("patch", sa.Integer(), nullable=True),
        sa.Column("build_or_revision", sa.String(length=128), nullable=True),
        sa.Column("release_channel", sa.String(length=64), nullable=False),
        sa.Column("version_format", sa.String(length=64), nullable=False),
        sa.Column("parsing_result", sa.String(length=64), nullable=False),
        sa.Column("parsing_confidence", sa.Float(), nullable=False),
        sa.Column("version_id_confidence", sa.String(length=64), nullable=False),
        sa.Column("normalization_method", sa.String(length=128), nullable=False),
        sa.Column("source_stage", sa.String(length=64), nullable=False),
        sa.Column("source_location", sa.String(length=512), nullable=True),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tl_obs_session", "tl_version_observations", ["session_id"])

    op.create_table(
        "tl_lifecycle_evaluations",
        sa.Column("eval_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("tl_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "obs_id",
            sa.String(length=64),
            sa.ForeignKey("tl_version_observations.obs_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("product_id", sa.String(length=128), nullable=True),
        sa.Column("policy_id", sa.String(length=128), nullable=True),
        sa.Column("lifecycle_status", sa.String(length=64), nullable=False),
        sa.Column("tech_confidence", sa.Float(), nullable=False),
        sa.Column("version_confidence", sa.Float(), nullable=False),
        sa.Column("lifecycle_confidence", sa.Float(), nullable=False),
        sa.Column("freshness_state", sa.String(length=32), nullable=False),
        sa.Column("comparison_result", sa.String(length=64), nullable=False),
        sa.Column("latest_known_release", sa.String(length=128), nullable=True),
        sa.Column("latest_supported_release", sa.String(length=128), nullable=True),
        sa.Column("latest_security_release", sa.String(length=128), nullable=True),
        sa.Column("eol_date", sa.String(length=32), nullable=True),
        sa.Column("support_end_date", sa.String(length=32), nullable=True),
        sa.Column("advisory_present", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("advisory_refs_json", sa.Text(), nullable=True),
        sa.Column("vulnerability_status", sa.String(length=64), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("unknown_fields_json", sa.Text(), nullable=True),
        sa.Column("has_conflict", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tl_eval_session", "tl_lifecycle_evaluations", ["session_id"])

    op.create_table(
        "tl_source_provenance",
        sa.Column("prov_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("tl_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "eval_id",
            sa.String(length=64),
            sa.ForeignKey("tl_lifecycle_evaluations.eval_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("source_type", sa.String(length=64), nullable=False),
        sa.Column("source_name", sa.String(length=128), nullable=False),
        sa.Column("source_url", sa.String(length=512), nullable=True),
        sa.Column("external_provider_id", sa.String(length=64), nullable=True),
        sa.Column("confidence_level", sa.String(length=64), nullable=False),
        sa.Column("date_confidence", sa.String(length=64), nullable=True),
        sa.Column("raw_excerpt", sa.Text(), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tl_prov_session", "tl_source_provenance", ["session_id"])

    op.create_table(
        "tl_conflicts",
        sa.Column("conflict_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("tl_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("eval_id", sa.String(length=64), nullable=True),
        sa.Column("product_id", sa.String(length=128), nullable=False),
        sa.Column("conflict_kind", sa.String(length=64), nullable=False),
        sa.Column("source_a", sa.String(length=128), nullable=False),
        sa.Column("detail_a", sa.Text(), nullable=False),
        sa.Column("source_b", sa.String(length=128), nullable=False),
        sa.Column("detail_b", sa.Text(), nullable=False),
        sa.Column("resolution_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tl_conf_session", "tl_conflicts", ["session_id"])

    op.create_table(
        "tl_snapshots",
        sa.Column("snapshot_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(length=64),
            sa.ForeignKey("tl_sessions.session_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("target", sa.String(length=512), nullable=False),
        sa.Column("canonical_key", sa.String(length=128), nullable=False),
        sa.Column("schema_version", sa.String(length=32), nullable=False),
        sa.Column("content_sha256", sa.String(length=64), nullable=False),
        sa.Column("total_evaluated", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("digest_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tl_snap_session", "tl_snapshots", ["session_id"])

    op.create_table(
        "tl_historical_changes",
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
    op.create_index("ix_tl_chg_target", "tl_historical_changes", ["target"])

    op.create_table(
        "tl_refresh_history",
        sa.Column("refresh_id", sa.String(length=64), primary_key=True),
        sa.Column("source_id", sa.String(length=128), nullable=False),
        sa.Column("scope", sa.String(length=256), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("items_updated", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("freshness_ttl_seconds", sa.Integer(), nullable=False),
        sa.Column("cache_hit", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("refreshed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("next_refresh_due_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_tl_ref_source", "tl_refresh_history", ["source_id"])

    op.create_table(
        "tl_dataset_imports",
        sa.Column("import_id", sa.String(length=64), primary_key=True),
        sa.Column("source_label", sa.String(length=256), nullable=False),
        sa.Column("file_hash_sha256", sa.String(length=64), nullable=False),
        sa.Column("products_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("policies_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("tl_dataset_imports")
    op.drop_table("tl_refresh_history")
    op.drop_table("tl_historical_changes")
    op.drop_table("tl_snapshots")
    op.drop_table("tl_conflicts")
    op.drop_table("tl_source_provenance")
    op.drop_table("tl_lifecycle_evaluations")
    op.drop_table("tl_version_observations")
    op.drop_table("tl_lifecycle_policies")
    op.drop_table("tl_release_records")
    op.drop_table("tl_vendors_products")
    op.drop_table("tl_sessions")
