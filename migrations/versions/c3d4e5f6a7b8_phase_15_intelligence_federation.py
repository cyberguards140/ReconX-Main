"""phase_15_threat_intelligence_federation

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-09-07 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c3d4e5f6a7b8"
down_revision: Union[str, Sequence[str], None] = "b2c3d4e5f6a7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    # 1. intelligence_sources
    if "intelligence_sources" not in tables:
        op.create_table(
            "intelligence_sources",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("name", sa.String(length=100), nullable=False, index=True),
            sa.Column("source_type", sa.String(length=50), nullable=False, server_default="COMMUNITY_SOURCE", index=True),
            sa.Column("feed_format", sa.String(length=32), nullable=False, server_default="JSON", index=True),
            sa.Column("endpoint_url", sa.String(length=2048), nullable=True),
            sa.Column("auth_type", sa.String(length=32), nullable=False, server_default="NONE"),
            sa.Column("credential_ref", sa.String(length=100), nullable=True),
            sa.Column("sync_interval_sec", sa.Integer(), nullable=False, server_default="86400"),
            sa.Column("trust_tier", sa.String(length=20), nullable=False, server_default="TIER_3", index=True),
            sa.Column("reliability_score", sa.Float(), nullable=False, server_default="0.7"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("consecutive_failures", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("last_sync_at", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("last_success_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_error", sa.Text(), nullable=True),
            sa.Column("objects_ingested_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("rate_limit_per_minute", sa.Integer(), nullable=False, server_default="60"),
            sa.Column("config_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 2. source_trust_evaluations
    if "source_trust_evaluations" not in tables:
        op.create_table(
            "source_trust_evaluations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("source_id", sa.String(length=36), sa.ForeignKey("intelligence_sources.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("reliability_score", sa.Float(), nullable=False, server_default="0.7"),
            sa.Column("historical_accuracy", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("freshness_score", sa.Float(), nullable=False, server_default="0.9"),
            sa.Column("completeness_score", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("conflict_rate", sa.Float(), nullable=False, server_default="0.05"),
            sa.Column("false_positive_rate", sa.Float(), nullable=False, server_default="0.05"),
            sa.Column("utility_score", sa.Float(), nullable=False, server_default="0.7"),
            sa.Column("evaluation_factors_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 3. intelligence_objects
    if "intelligence_objects" not in tables:
        op.create_table(
            "intelligence_objects",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("intelligence_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("source_id", sa.String(length=36), sa.ForeignKey("intelligence_sources.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("object_type", sa.String(length=50), nullable=False, server_default="INDICATOR", index=True),
            sa.Column("original_value", sa.String(length=2048), nullable=False),
            sa.Column("normalized_value", sa.String(length=2048), nullable=False, index=True),
            sa.Column("normalization_method", sa.String(length=64), nullable=False, server_default="CANONICAL"),
            sa.Column("canonical_hash", sa.String(length=64), nullable=False, index=True),
            sa.Column("title", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.7"),
            sa.Column("severity", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("lifecycle_status", sa.String(length=32), nullable=False, server_default="NORMALIZED", index=True),
            sa.Column("freshness_state", sa.String(length=32), nullable=False, server_default="FRESH", index=True),
            sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column("valid_from", sa.DateTime(timezone=True), nullable=True),
            sa.Column("valid_until", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("raw_payload_id", sa.String(length=36), nullable=True),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("attributes_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 4. raw_intelligence_payloads
    if "raw_intelligence_payloads" not in tables:
        op.create_table(
            "raw_intelligence_payloads",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("source_id", sa.String(length=36), sa.ForeignKey("intelligence_sources.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("payload_hash", sa.String(length=64), nullable=False, index=True),
            sa.Column("content_type", sa.String(length=64), nullable=False, server_default="application/json"),
            sa.Column("raw_payload", sa.Text(), nullable=False),
            sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column("retention_until", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 5. intelligence_provenances
    if "intelligence_provenances" not in tables:
        op.create_table(
            "intelligence_provenances",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("intelligence_object_id", sa.String(length=36), sa.ForeignKey("intelligence_objects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("source_id", sa.String(length=36), sa.ForeignKey("intelligence_sources.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("provider", sa.String(length=100), nullable=False, server_default="EXTERNAL"),
            sa.Column("original_identifier", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("collection_time", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("ingestion_time", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("transformation_steps_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("normalization_rule", sa.String(length=100), nullable=False, server_default="STANDARD_CANONICAL"),
            sa.Column("attribution_uncertainty", sa.Float(), nullable=False, server_default="0.2"),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 6. intelligence_correlations
    if "intelligence_correlations" not in tables:
        op.create_table(
            "intelligence_correlations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("intelligence_object_id", sa.String(length=36), sa.ForeignKey("intelligence_objects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("internal_entity_type", sa.String(length=50), nullable=False, index=True),
            sa.Column("internal_entity_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("target_value", sa.String(length=1024), nullable=False, server_default=""),
            sa.Column("correlation_type", sa.String(length=50), nullable=False, server_default="EXTERNAL_SIGNAL_FOR", index=True),
            sa.Column("correlation_method", sa.String(length=64), nullable=False, server_default="EXACT_MATCH", index=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("relevance_level", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("relevance_factors_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("analyst_override", sa.Boolean(), nullable=False, server_default=sa.false(), index=True),
            sa.Column("analyst_notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 7. intelligence_conflicts
    if "intelligence_conflicts" not in tables:
        op.create_table(
            "intelligence_conflicts",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("conflict_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("subject", sa.String(length=1024), nullable=False, index=True),
            sa.Column("object_id_a", sa.String(length=36), sa.ForeignKey("intelligence_objects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("object_id_b", sa.String(length=36), sa.ForeignKey("intelligence_objects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("source_id_a", sa.String(length=36), nullable=False, index=True),
            sa.Column("source_id_b", sa.String(length=36), nullable=False, index=True),
            sa.Column("claim_a", sa.Text(), nullable=False, server_default=""),
            sa.Column("claim_b", sa.Text(), nullable=False, server_default=""),
            sa.Column("conflict_type", sa.String(length=64), nullable=False, server_default="STATUS_CONTRADICTION", index=True),
            sa.Column("severity", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("resolution_status", sa.String(length=32), nullable=False, server_default="OPEN", index=True),
            sa.Column("resolution_notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("resolved_by", sa.String(length=100), nullable=True),
            sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 8. external_risk_contributions
    if "external_risk_contributions" not in tables:
        op.create_table(
            "external_risk_contributions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("contribution_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("subject_type", sa.String(length=50), nullable=False, server_default="ASSET", index=True),
            sa.Column("subject_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("source_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("intelligence_object_id", sa.String(length=36), sa.ForeignKey("intelligence_objects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("factor_name", sa.String(length=100), nullable=False, index=True),
            sa.Column("initial_value", sa.Float(), nullable=False, server_default="10.0"),
            sa.Column("current_decayed_value", sa.Float(), nullable=False, server_default="10.0"),
            sa.Column("half_life_days", sa.Float(), nullable=False, server_default="14.0"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 9. threat_activities
    if "threat_activities" not in tables:
        op.create_table(
            "threat_activities",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("activity_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("source", sa.String(length=100), nullable=False, index=True),
            sa.Column("category", sa.String(length=50), nullable=False, server_default="EMERGING_THREAT", index=True),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.75"),
            sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column("affected_technologies_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("related_indicators_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 10. intelligence_gaps
    if "intelligence_gaps" not in tables:
        op.create_table(
            "intelligence_gaps",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("gap_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("gap_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("subject_type", sa.String(length=50), nullable=False, index=True),
            sa.Column("subject_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("target", sa.String(length=1024), nullable=False, server_default=""),
            sa.Column("severity", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("recommended_action", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 11. source_performances
    if "source_performances" not in tables:
        op.create_table(
            "source_performances",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("source_id", sa.String(length=36), sa.ForeignKey("intelligence_sources.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("sync_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("objects_imported", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("correlations_formed", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("conflicts_generated", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("false_positives_flagged", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("successful_validations_prompted", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("last_evaluated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )


def downgrade() -> None:
    op.drop_table("source_performances")
    op.drop_table("intelligence_gaps")
    op.drop_table("threat_activities")
    op.drop_table("external_risk_contributions")
    op.drop_table("intelligence_conflicts")
    op.drop_table("intelligence_correlations")
    op.drop_table("intelligence_provenances")
    op.drop_table("raw_intelligence_payloads")
    op.drop_table("intelligence_objects")
    op.drop_table("source_trust_evaluations")
    op.drop_table("intelligence_sources")
