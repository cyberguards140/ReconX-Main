"""phase_31_continuous_risk

Revision ID: k8e9f0a1b2c3
Revises: j7d8e9f0a1b2
Create Date: 2026-09-12 12:45:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "k8e9f0a1b2c3"
down_revision: str | None = "j7d8e9f0a1b2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_risks
    if "security_risks" not in existing_tables:
        op.create_table(
            "security_risks",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("risk_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("subject_type", sa.String(length=50), nullable=False, server_default="FINDING", index=True),
            sa.Column("subject_id", sa.String(length=128), nullable=False, index=True),
            sa.Column("target", sa.String(length=1024), nullable=False, server_default="", index=True),
            sa.Column("severity", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("likelihood", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("likelihood_label", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("impact", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("impact_label", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("confidence_tier", sa.String(length=20), nullable=False, server_default="HIGH", index=True),
            sa.Column("exposure", sa.String(length=32), nullable=False, server_default="UNKNOWN", index=True),
            sa.Column("asset_criticality", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("control_effectiveness", sa.String(length=20), nullable=False, server_default="UNKNOWN", index=True),
            sa.Column("threat_relevance", sa.String(length=20), nullable=False, server_default="NONE", index=True),
            sa.Column("attack_path_relevance", sa.String(length=20), nullable=False, server_default="NONE", index=True),
            sa.Column("business_context", sa.String(length=64), nullable=False, server_default="production", index=True),
            sa.Column("risk_score", sa.Float(), nullable=False, server_default="50.0", index=True),
            sa.Column("priority", sa.String(length=10), nullable=False, server_default="P2", index=True),
            sa.Column("urgency", sa.String(length=20), nullable=False, server_default="NORMAL", index=True),
            sa.Column("risk_state", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("calculated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("model_version", sa.String(length=32), nullable=False, server_default="v3.1.0"),
            sa.Column("rule_version", sa.String(length=32), nullable=False, server_default="v1.0.0"),
            sa.Column("explanation_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("factor_scores_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("evidence_references_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 2. security_priority_items
    if "security_priority_items" not in existing_tables:
        op.create_table(
            "security_priority_items",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("risk_id", sa.String(length=36), sa.ForeignKey("security_risks.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("priority_level", sa.String(length=10), nullable=False, server_default="P2", index=True),
            sa.Column("urgency", sa.String(length=20), nullable=False, server_default="NORMAL", index=True),
            sa.Column("recommended_action", sa.String(length=50), nullable=False, server_default="INVESTIGATE", index=True),
            sa.Column("rank_score", sa.Float(), nullable=False, server_default="50.0", index=True),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="QUEUED", index=True),
            sa.Column("assigned_to", sa.String(length=64), nullable=True, index=True),
            sa.Column("due_date", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 3. risk_acceptances
    if "risk_acceptances" not in existing_tables:
        op.create_table(
            "risk_acceptances",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("risk_id", sa.String(length=36), sa.ForeignKey("security_risks.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("scope", sa.String(length=255), nullable=False, server_default="SINGLE_RISK"),
            sa.Column("approver_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("approver_role", sa.String(length=64), nullable=False, server_default="SECURITY_LEAD"),
            sa.Column("approved_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("review_date", sa.DateTime(timezone=True), nullable=True),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true(), index=True),
            sa.Column("reassessment_notes", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 4. risk_policies
    if "risk_policies" not in existing_tables:
        op.create_table(
            "risk_policies",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("name", sa.String(length=128), nullable=False, index=True),
            sa.Column("scope_level", sa.String(length=32), nullable=False, server_default="ORGANIZATION", index=True),
            sa.Column("priority_order", sa.Integer(), nullable=False, server_default="100", index=True),
            sa.Column("policy_definition_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true(), index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 5. risk_assessment_history
    if "risk_assessment_history" not in existing_tables:
        op.create_table(
            "risk_assessment_history",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("risk_id", sa.String(length=36), sa.ForeignKey("security_risks.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("risk_score_previous", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("risk_score_current", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("priority_previous", sa.String(length=10), nullable=False, server_default="P2"),
            sa.Column("priority_current", sa.String(length=10), nullable=False, server_default="P2"),
            sa.Column("delta", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("change_reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("trigger_event", sa.String(length=64), nullable=False, server_default="MANUAL_CALCULATION", index=True),
            sa.Column("model_version", sa.String(length=32), nullable=False, server_default="v3.1.0"),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 6. systemic_risk_candidates
    if "systemic_risk_candidates" not in existing_tables:
        op.create_table(
            "systemic_risk_candidates",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("title", sa.String(length=255), nullable=False, index=True),
            sa.Column("common_factor_type", sa.String(length=50), nullable=False, index=True),
            sa.Column("common_factor_value", sa.String(length=255), nullable=False, index=True),
            sa.Column("affected_entities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("affected_risks_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.7"),
            sa.Column("aggregate_risk_score", sa.Float(), nullable=False, server_default="60.0"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="CANDIDATE", index=True),
            sa.Column("rationale", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 7. risk_propagation_events
    if "risk_propagation_events" not in existing_tables:
        op.create_table(
            "risk_propagation_events",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("source_entity_id", sa.String(length=128), nullable=False, index=True),
            sa.Column("target_entity_id", sa.String(length=128), nullable=False, index=True),
            sa.Column("depth", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("hop_risk_delta", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("propagation_reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    op.drop_table("risk_propagation_events")
    op.drop_table("systemic_risk_candidates")
    op.drop_table("risk_assessment_history")
    op.drop_table("risk_policies")
    op.drop_table("risk_acceptances")
    op.drop_table("security_priority_items")
    op.drop_table("security_risks")
