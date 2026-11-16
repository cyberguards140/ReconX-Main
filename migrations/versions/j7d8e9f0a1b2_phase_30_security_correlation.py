"""phase_30_security_correlation

Revision ID: j7d8e9f0a1b2
Revises: i6c7d8e9f0a1
Create Date: 2026-09-12 12:20:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "j7d8e9f0a1b2"
down_revision: str | None = "i6c7d8e9f0a1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_correlations
    if "security_correlations" not in existing_tables:
        op.create_table(
            "security_correlations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("correlation_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("correlation_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("source_objects_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("derived_relationships_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("risk_relevance", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("explanation_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("evidence_references_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("rule_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("is_suppressed", sa.Boolean(), nullable=False, server_default=sa.false(), index=True),
            sa.Column("suppression_reason", sa.Text(), nullable=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 2. correlation_sources
    if "correlation_sources" not in existing_tables:
        op.create_table(
            "correlation_sources",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("correlation_id", sa.String(length=36), sa.ForeignKey("security_correlations.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("source_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("source_id", sa.String(length=128), nullable=False, index=True),
            sa.Column("signal_type", sa.String(length=64), nullable=False, server_default="DIRECT", index=True),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="MEDIUM"),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP"), index=True),
            sa.Column("provenance_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 3. correlation_rules
    if "correlation_rules" not in existing_tables:
        op.create_table(
            "correlation_rules",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("rule_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("scope_level", sa.String(length=32), nullable=False, server_default="SYSTEM", index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("priority", sa.Integer(), nullable=False, server_default="100", index=True),
            sa.Column("inputs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("conditions_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("output_relationship", sa.String(length=64), nullable=False, index=True),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="MEDIUM"),
            sa.Column("explanation_template", sa.Text(), nullable=False, server_default=""),
            sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true(), index=True),
            sa.Column("version", sa.String(length=32), nullable=False, server_default="1.0.0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 4. correlation_feedback
    if "correlation_feedback" not in existing_tables:
        op.create_table(
            "correlation_feedback",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("correlation_id", sa.String(length=36), sa.ForeignKey("security_correlations.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("analyst_id", sa.String(length=64), nullable=False, server_default="analyst-system", index=True),
            sa.Column("action", sa.String(length=32), nullable=False, index=True),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("feedback_metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 5. attack_path_conditions
    if "attack_path_conditions" not in existing_tables:
        op.create_table(
            "attack_path_conditions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("path_id", sa.String(length=36), sa.ForeignKey("attack_paths.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("edge_id", sa.String(length=36), sa.ForeignKey("attack_path_edges.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("condition_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("control_name", sa.String(length=128), nullable=True),
            sa.Column("control_type", sa.String(length=64), nullable=True),
            sa.Column("observed_effectiveness", sa.String(length=32), nullable=False, server_default="UNKNOWN", index=True),
            sa.Column("validation_state", sa.String(length=32), nullable=False, server_default="UNVALIDATED", index=True),
            sa.Column("evidence_id", sa.String(length=36), nullable=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 6. attack_path_validations
    if "attack_path_validations" not in existing_tables:
        op.create_table(
            "attack_path_validations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("path_id", sa.String(length=36), sa.ForeignKey("attack_paths.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workload_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("validation_type", sa.String(length=64), nullable=False, server_default="CONTROLLED_VALIDATION", index=True),
            sa.Column("target_entity_id", sa.String(length=128), nullable=False, index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="REQUESTED", index=True),
            sa.Column("result_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("evidence_references_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("requested_by", sa.String(length=64), nullable=False, server_default="system", index=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 7. security_signal_conflicts
    if "security_signal_conflicts" not in existing_tables:
        op.create_table(
            "security_signal_conflicts",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("entity_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("entity_id", sa.String(length=128), nullable=False, index=True),
            sa.Column("property_name", sa.String(length=128), nullable=False, index=True),
            sa.Column("source_a_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("source_b_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("conflict_reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("resolution_state", sa.String(length=32), nullable=False, server_default="UNRESOLVED", index=True),
            sa.Column("resolution_notes", sa.Text(), nullable=True),
            sa.Column("resolved_by", sa.String(length=64), nullable=True),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 8. signal_suppressions
    if "signal_suppressions" not in existing_tables:
        op.create_table(
            "signal_suppressions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("scope_pattern", sa.String(length=255), nullable=False, index=True),
            sa.Column("suppression_type", sa.String(length=32), nullable=False, server_default="CORRELATION", index=True),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_by", sa.String(length=64), nullable=False, server_default="analyst", index=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true(), index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )


def downgrade() -> None:
    op.drop_table("signal_suppressions")
    op.drop_table("security_signal_conflicts")
    op.drop_table("attack_path_validations")
    op.drop_table("attack_path_conditions")
    op.drop_table("correlation_feedback")
    op.drop_table("correlation_rules")
    op.drop_table("correlation_sources")
    op.drop_table("security_correlations")
