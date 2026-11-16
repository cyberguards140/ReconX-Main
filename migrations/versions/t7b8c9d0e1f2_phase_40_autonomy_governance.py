"""phase_40_autonomy_governance

Revision ID: t7b8c9d0e1f2
Revises: s6a7b8c9d0e1
Create Date: 2026-09-12 20:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "t7b8c9d0e1f2"
down_revision: str | None = "s6a7b8c9d0e1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_autonomy_profiles
    if "security_autonomy_profiles" not in existing_tables:
        op.create_table(
            "security_autonomy_profiles",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("autonomy_profile_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("scope", sa.String(length=255), nullable=False, server_default="*"),
            sa.Column("subject_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("subject_id", sa.String(length=128), nullable=False, index=True),
            sa.Column("requested_level", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("approved_level", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("effective_level", sa.Integer(), nullable=False, server_default="1", index=True),
            sa.Column("risk_class", sa.String(length=32), nullable=False, server_default="LOW", index=True),
            sa.Column("trust_class", sa.String(length=32), nullable=False, server_default="UNASSESSED", index=True),
            sa.Column("reliability_class", sa.String(length=32), nullable=False, server_default="MEDIUM"),
            sa.Column("authorization_reference", sa.String(length=128), nullable=False, server_default=""),
            sa.Column("policy_reference", sa.String(length=128), nullable=False, server_default=""),
            sa.Column("required_approval_level", sa.String(length=64), nullable=False, server_default="NONE"),
            sa.Column("required_human_oversight", sa.String(length=64), nullable=False, server_default="PRE_ACTION_APPROVAL", index=True),
            sa.Column("constraints_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("owner", sa.String(length=128), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("valid_from", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("valid_until", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 2. security_autonomy_policies
    if "security_autonomy_policies" not in existing_tables:
        op.create_table(
            "security_autonomy_policies",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("policy_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("program_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("hierarchy_tier", sa.String(length=32), nullable=False, server_default="PROJECT", index=True),
            sa.Column("priority", sa.Integer(), nullable=False, server_default="100"),
            sa.Column("subject_type", sa.String(length=64), nullable=True, index=True),
            sa.Column("subject_id", sa.String(length=128), nullable=True, index=True),
            sa.Column("maximum_autonomy", sa.Integer(), nullable=False, server_default="2"),
            sa.Column("default_autonomy", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("allowed_actions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("denied_actions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("approval_requirements_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("resource_limits_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("rate_limits_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("scope_constraints_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("environment_constraints_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("target_constraints_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("time_constraints_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("human_oversight_requirements_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("emergency_stop_requirements_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true(), index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 3. security_autonomy_assessments
    if "security_autonomy_assessments" not in existing_tables:
        op.create_table(
            "security_autonomy_assessments",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("assessment_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("autonomy_profile_id", sa.String(length=36), sa.ForeignKey("security_autonomy_profiles.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("subject_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("subject_id", sa.String(length=128), nullable=False, index=True),
            sa.Column("eligible_level", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("recommended_level", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("maximum_allowed_level", sa.Integer(), nullable=False, server_default="2"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("reasons_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("constraints_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("required_approvals_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("required_oversight", sa.String(length=64), nullable=False, server_default="PRE_ACTION_APPROVAL"),
            sa.Column("evaluated_factors_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("is_authoritative", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 4. security_automation_trust
    if "security_automation_trust" not in existing_tables:
        op.create_table(
            "security_automation_trust",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("trust_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("subject_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("subject_id", sa.String(length=128), nullable=False, index=True),
            sa.Column("overall_trust_state", sa.String(length=32), nullable=False, server_default="UNASSESSED", index=True),
            sa.Column("composite_trust_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("reliability_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("security_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("accuracy_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("reproducibility_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("failure_history_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("scope_discipline_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("policy_compliance_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("evidence_quality_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("recovery_behavior_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("audit_completeness_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("dimension_metrics_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("violation_history_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("degradation_reasons_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("restoration_criteria_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("last_assessed_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 5. security_autonomy_change_proposals
    if "security_autonomy_change_proposals" not in existing_tables:
        op.create_table(
            "security_autonomy_change_proposals",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("proposal_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("autonomy_profile_id", sa.String(length=36), sa.ForeignKey("security_autonomy_profiles.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("subject_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("subject_id", sa.String(length=128), nullable=False, index=True),
            sa.Column("current_level", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("proposed_level", sa.Integer(), nullable=False, server_default="2"),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("supporting_evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("reliability_history_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("risk_analysis_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("policy_basis", sa.Text(), nullable=False, server_default=""),
            sa.Column("expected_benefit", sa.Text(), nullable=False, server_default=""),
            sa.Column("expected_risk", sa.Text(), nullable=False, server_default=""),
            sa.Column("required_approval", sa.String(length=64), nullable=False, server_default="OPERATOR_SIGN_OFF"),
            sa.Column("oversight", sa.String(length=64), nullable=False, server_default="PRE_ACTION_APPROVAL"),
            sa.Column("valid_from", sa.DateTime(timezone=True), nullable=True),
            sa.Column("valid_until", sa.DateTime(timezone=True), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PROPOSED", index=True),
            sa.Column("reviewed_by", sa.String(length=128), nullable=True),
            sa.Column("review_notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 6. security_autonomy_budgets
    if "security_autonomy_budgets" not in existing_tables:
        op.create_table(
            "security_autonomy_budgets",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("budget_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("autonomy_profile_id", sa.String(length=36), sa.ForeignKey("security_autonomy_profiles.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("max_action_count", sa.Integer(), nullable=False, server_default="50"),
            sa.Column("current_action_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("max_duration_seconds", sa.Float(), nullable=False, server_default="1800.0"),
            sa.Column("elapsed_duration_seconds", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("max_resource_credits", sa.Float(), nullable=False, server_default="100.0"),
            sa.Column("consumed_resource_credits", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("max_concurrency", sa.Integer(), nullable=False, server_default="2"),
            sa.Column("max_risk_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("max_external_effects", sa.Integer(), nullable=False, server_default="5"),
            sa.Column("current_external_effects", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("is_exhausted", sa.Boolean(), nullable=False, server_default=sa.false(), index=True),
            sa.Column("stop_conditions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 7. security_autonomy_emergency_stops
    if "security_autonomy_emergency_stops" not in existing_tables:
        op.create_table(
            "security_autonomy_emergency_stops",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("stop_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("scope", sa.String(length=32), nullable=False, index=True),
            sa.Column("scope_target_id", sa.String(length=128), nullable=False, server_default="*", index=True),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("triggered_by", sa.String(length=128), nullable=False, server_default="operator", index=True),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true(), index=True),
            sa.Column("actions_halted_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("evidence_preserved_ref", sa.String(length=128), nullable=False, server_default=""),
            sa.Column("recovered_by", sa.String(length=128), nullable=True),
            sa.Column("recovered_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("recovery_justification", sa.Text(), nullable=False, server_default=""),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    op.drop_table("security_autonomy_emergency_stops")
    op.drop_table("security_autonomy_budgets")
    op.drop_table("security_autonomy_change_proposals")
    op.drop_table("security_automation_trust")
    op.drop_table("security_autonomy_assessments")
    op.drop_table("security_autonomy_policies")
    op.drop_table("security_autonomy_profiles")
