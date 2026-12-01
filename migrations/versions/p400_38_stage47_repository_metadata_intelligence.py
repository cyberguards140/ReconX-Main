"""Stage 47 — Repository Intelligence, Exposed Metadata & Package Dependency Schema.

Revision ID: p400_38
Revises: p400_37
Create Date: 2026-11-29 13:50:00.000000
"""

from alembic import op
import sqlalchemy as sa

revision = "p400_38"
down_revision = "p400_37"
branch_labels = None
depends_on = None


def _has_table(name: str) -> bool:
    conn = op.get_bind()
    return sa.inspect(conn).has_table(name)


def upgrade() -> None:
    if not _has_table("repo_records"):
        op.create_table(
            "repo_records",
            sa.Column("repo_id", sa.String(64), primary_key=True),
            sa.Column("canonical_id", sa.String(128), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default", index=True),
            sa.Column("platform", sa.String(64), nullable=False, index=True),
            sa.Column("namespace", sa.String(256), nullable=True, index=True),
            sa.Column("repo_name", sa.String(256), nullable=True, index=True),
            sa.Column("canonical_url", sa.String(1024), nullable=False),
            sa.Column("original_url", sa.String(1024), nullable=False),
            sa.Column("visibility", sa.String(64), nullable=False, server_default="unknown"),
            sa.Column("default_branch", sa.String(128), nullable=True),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("language", sa.String(64), nullable=True),
            sa.Column("license_spdx", sa.String(64), nullable=True),
            sa.Column("is_fork", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("public_metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.7"),
            sa.Column("verification_state", sa.String(64), nullable=False, server_default="unverified"),
            sa.Column("enrichment_provider", sa.String(64), nullable=True),
            sa.Column("first_observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("enriched_at", sa.DateTime(timezone=True), nullable=True),
            sa.UniqueConstraint("workspace_id", "canonical_url", name="uq_repo_ws_canonical_url"),
        )
        op.create_index("ix_repo_records_ws_plat", "repo_records", ["workspace_id", "platform"])

    if not _has_table("repo_references"):
        op.create_table(
            "repo_references",
            sa.Column("ref_id", sa.String(64), primary_key=True),
            sa.Column("repo_id", sa.String(64), sa.ForeignKey("repo_records.repo_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("reference_type", sa.String(64), nullable=False, index=True),
            sa.Column("platform", sa.String(64), nullable=False),
            sa.Column("original_reference", sa.String(2048), nullable=False),
            sa.Column("normalized_reference", sa.String(1024), nullable=False),
            sa.Column("branch_or_tag", sa.String(256), nullable=True),
            sa.Column("commit_sha", sa.String(64), nullable=True),
            sa.Column("subpath", sa.String(512), nullable=True),
            sa.Column("source_url", sa.String(2048), nullable=False),
            sa.Column("source_asset_id", sa.String(256), nullable=True),
            sa.Column("extraction_context", sa.Text(), nullable=True),
            sa.Column("discovery_method", sa.String(64), nullable=False),
            sa.Column("evidence_ref", sa.String(256), nullable=True),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.75"),
            sa.Column("verification_state", sa.String(64), nullable=False, server_default="unverified"),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_repo_refs_ws_src", "repo_references", ["workspace_id", "discovery_method"])

    if not _has_table("repo_manifests"):
        op.create_table(
            "repo_manifests",
            sa.Column("manifest_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("repo_id", sa.String(64), nullable=True, index=True),
            sa.Column("source_url", sa.String(2048), nullable=False),
            sa.Column("manifest_format", sa.String(64), nullable=False, index=True),
            sa.Column("package_manager", sa.String(64), nullable=False, index=True),
            sa.Column("ecosystem", sa.String(64), nullable=False, index=True),
            sa.Column("is_lockfile", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("declared_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("locked_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("repo_url_extracted", sa.String(1024), nullable=True),
            sa.Column("license_spdx", sa.String(64), nullable=True),
            sa.Column("raw_summary_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("repo_dependencies"):
        op.create_table(
            "repo_dependencies",
            sa.Column("dep_id", sa.String(64), primary_key=True),
            sa.Column("manifest_id", sa.String(64), sa.ForeignKey("repo_manifests.manifest_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("repo_id", sa.String(64), nullable=True, index=True),
            sa.Column("ecosystem", sa.String(64), nullable=False, index=True),
            sa.Column("package_name", sa.String(256), nullable=False, index=True),
            sa.Column("version_constraint", sa.String(128), nullable=True),
            sa.Column("resolved_version", sa.String(128), nullable=True),
            sa.Column("dependency_state", sa.String(64), nullable=False, server_default="declared"),
            sa.Column("dependency_category", sa.String(64), nullable=False, server_default="runtime"),
            sa.Column("is_direct", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("license_spdx", sa.String(64), nullable=True),
            sa.Column("source_repo_url", sa.String(1024), nullable=True),
            sa.Column("registry_url", sa.String(1024), nullable=True),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_repo_deps_ws_eco_pkg", "repo_dependencies", ["workspace_id", "ecosystem", "package_name"])

    if not _has_table("repo_build_artifacts"):
        op.create_table(
            "repo_build_artifacts",
            sa.Column("art_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("repo_id", sa.String(64), nullable=True, index=True),
            sa.Column("artifact_category", sa.String(64), nullable=False, index=True),
            sa.Column("build_tool", sa.String(64), nullable=False),
            sa.Column("source_url", sa.String(2048), nullable=False),
            sa.Column("sourcemap_url", sa.String(2048), nullable=True),
            sa.Column("sourcemap_fetched", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("revision_sha", sa.String(128), nullable=True),
            sa.Column("bundler_metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.75"),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("repo_exposure_assessments"):
        op.create_table(
            "repo_exposure_assessments",
            sa.Column("exp_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("repo_id", sa.String(64), nullable=True, index=True),
            sa.Column("artifact_type", sa.String(64), nullable=False, index=True),
            sa.Column("source_location", sa.String(2048), nullable=False),
            sa.Column("exposure_classification", sa.String(64), nullable=False, index=True),
            sa.Column("data_classification", sa.String(64), nullable=False, server_default="public_metadata"),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.7"),
            sa.Column("verification_status", sa.String(64), nullable=False, server_default="unverified"),
            sa.Column("secret_fingerprint", sa.String(128), nullable=True, index=True),
            sa.Column("redacted_snippet", sa.Text(), nullable=False, server_default=""),
            sa.Column("recommended_action", sa.Text(), nullable=False, server_default=""),
            sa.Column("assessed_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("repo_correlations"):
        op.create_table(
            "repo_correlations",
            sa.Column("rcorr_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("repo_id", sa.String(64), nullable=False, index=True),
            sa.Column("entity_canonical_id", sa.String(256), nullable=False, index=True),
            sa.Column("entity_type", sa.String(64), nullable=False),
            sa.Column("entity_value", sa.String(1024), nullable=False),
            sa.Column("relationship_type", sa.String(128), nullable=False, index=True),
            sa.Column("evidence_kind", sa.String(64), nullable=False),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.75"),
            sa.Column("source_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("explanation", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("repo_history_events"):
        op.create_table(
            "repo_history_events",
            sa.Column("rhist_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("repo_id", sa.String(64), nullable=False, index=True),
            sa.Column("event_type", sa.String(64), nullable=False, index=True),
            sa.Column("previous_value", sa.Text(), nullable=True),
            sa.Column("new_value", sa.Text(), nullable=True),
            sa.Column("change_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("repo_jobs"):
        op.create_table(
            "repo_jobs",
            sa.Column("job_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("profile", sa.String(64), nullable=False),
            sa.Column("status", sa.String(32), nullable=False),
            sa.Column("dry_run", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("config_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("refs_discovered", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("manifests_parsed", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("dependencies_extracted", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("exposures_classified", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("errors_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        )

    if not _has_table("repo_audit_logs"):
        op.create_table(
            "repo_audit_logs",
            sa.Column("raud_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("action", sa.String(64), nullable=False, index=True),
            sa.Column("actor", sa.String(128), nullable=False),
            sa.Column("target_ref", sa.String(256), nullable=True),
            sa.Column("detail", sa.Text(), nullable=False, server_default=""),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    for tbl in (
        "repo_audit_logs",
        "repo_jobs",
        "repo_history_events",
        "repo_correlations",
        "repo_exposure_assessments",
        "repo_build_artifacts",
        "repo_dependencies",
        "repo_manifests",
        "repo_references",
        "repo_records",
    ):
        if _has_table(tbl):
            op.drop_table(tbl)
