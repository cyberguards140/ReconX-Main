"""phase_29_security_data_plane

Revision ID: i6c7d8e9f0a1
Revises: h5b6c7d8e9f0
Create Date: 2026-09-12 11:20:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "i6c7d8e9f0a1"
down_revision: str | None = "h5b6c7d8e9f0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_observations
    if "security_observations" not in existing_tables:
        op.create_table(
            "security_observations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("campaign_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("workload_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("attempt_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("observation_type", sa.String(length=64), nullable=False, server_default="HTTP", index=True),
            sa.Column("source", sa.String(length=100), nullable=False, server_default="collector", index=True),
            sa.Column("collector", sa.String(length=100), nullable=False, server_default="recon_worker"),
            sa.Column("target_reference", sa.String(length=1024), nullable=False, server_default="", index=True),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP"), index=True),
            sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP"), index=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("freshness_state", sa.String(length=32), nullable=False, server_default="CURRENT", index=True),
            sa.Column("classification", sa.String(length=32), nullable=False, server_default="INTERNAL", index=True),
            sa.Column("confidence", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("content_hash", sa.String(length=64), nullable=False, index=True),
            sa.Column("raw_content_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("normalized_content_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("provenance_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 2. security_artifacts
    if "security_artifacts" not in existing_tables:
        op.create_table(
            "security_artifacts",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("artifact_type", sa.String(length=64), nullable=False, server_default="HTTP_RESPONSE", index=True),
            sa.Column("content_type", sa.String(length=100), nullable=False, server_default="application/json"),
            sa.Column("size_bytes", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("storage_backend", sa.String(length=32), nullable=False, server_default="LOCAL"),
            sa.Column("storage_reference", sa.String(length=1024), nullable=False),
            sa.Column("content_hash", sa.String(length=64), nullable=False, index=True),
            sa.Column("classification", sa.String(length=32), nullable=False, server_default="SENSITIVE", index=True),
            sa.Column("encryption_state", sa.String(length=32), nullable=False, server_default="NONE"),
            sa.Column("signature", sa.String(length=256), nullable=True),
            sa.Column("retention_policy_id", sa.String(length=36), nullable=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 3. security_evidence_records
    if "security_evidence_records" not in existing_tables:
        op.create_table(
            "security_evidence_records",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("evidence_type", sa.String(length=64), nullable=False, server_default="HTTP_TRANSACTION", index=True),
            sa.Column("source", sa.String(length=100), nullable=False, server_default="validation_engine"),
            sa.Column("artifact_id", sa.String(length=36), sa.ForeignKey("security_artifacts.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("observation_id", sa.String(length=36), sa.ForeignKey("security_observations.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("finding_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("workload_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("attempt_id", sa.String(length=36), nullable=True),
            sa.Column("title", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("sanitized_content", sa.Text(), nullable=False, server_default=""),
            sa.Column("confidence", sa.String(length=20), nullable=False, server_default="HIGH", index=True),
            sa.Column("classification", sa.String(length=32), nullable=False, server_default="SECURITY_SENSITIVE", index=True),
            sa.Column("content_hash", sa.String(length=64), nullable=False, index=True),
            sa.Column("provenance_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("lineage_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 4. security_lineage_edges
    if "security_lineage_edges" not in existing_tables:
        op.create_table(
            "security_lineage_edges",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("from_entity_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("from_entity_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("to_entity_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("to_entity_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("relationship_type", sa.String(length=64), nullable=False, server_default="PRODUCES", index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 5. data_retention_policies
    if "data_retention_policies" not in existing_tables:
        op.create_table(
            "data_retention_policies",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, server_default="Default Policy"),
            sa.Column("data_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("classification", sa.String(length=32), nullable=True, index=True),
            sa.Column("retention_days", sa.Integer(), nullable=False, server_default="90"),
            sa.Column("action", sa.String(length=32), nullable=False, server_default="RETAIN", index=True),
            sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.text("1"), index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 6. retention_holds
    if "retention_holds" not in existing_tables:
        op.create_table(
            "retention_holds",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("scope_pattern", sa.String(length=255), nullable=False, server_default="*"),
            sa.Column("created_by", sa.String(length=128), nullable=False, server_default="system"),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1"), index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 7. data_plane_snapshots
    if "data_plane_snapshots" not in existing_tables:
        op.create_table(
            "data_plane_snapshots",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("snapshot_type", sa.String(length=64), nullable=False, server_default="ATTACK_SURFACE", index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("entity_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("content_hash", sa.String(length=64), nullable=False, index=True),
            sa.Column("data_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 8. data_change_events
    if "data_change_events" not in existing_tables:
        op.create_table(
            "data_change_events",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("entity_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("entity_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("change_type", sa.String(length=32), nullable=False, server_default="UPDATED", index=True),
            sa.Column("before_summary_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("after_summary_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP"), index=True),
            sa.Column("source", sa.String(length=100), nullable=False, server_default="change_detector"),
            sa.Column("confidence", sa.String(length=20), nullable=False, server_default="HIGH"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 9. data_quality_records
    if "data_quality_records" not in existing_tables:
        op.create_table(
            "data_quality_records",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("check_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("entity_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("entity_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="WARNING", index=True),
            sa.Column("details_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP"), index=True),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 10. data_export_jobs
    if "data_export_jobs" not in existing_tables:
        op.create_table(
            "data_export_jobs",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("format", sa.String(length=32), nullable=False, server_default="JSON", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING", index=True),
            sa.Column("query_filters_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("artifact_id", sa.String(length=36), sa.ForeignKey("security_artifacts.id", ondelete="SET NULL"), nullable=True),
            sa.Column("workload_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("download_url", sa.String(length=1024), nullable=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("row_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("error", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )


def downgrade() -> None:
    op.drop_table("data_export_jobs")
    op.drop_table("data_quality_records")
    op.drop_table("data_change_events")
    op.drop_table("data_plane_snapshots")
    op.drop_table("retention_holds")
    op.drop_table("data_retention_policies")
    op.drop_table("security_lineage_edges")
    op.drop_table("security_evidence_records")
    op.drop_table("security_artifacts")
    op.drop_table("security_observations")
