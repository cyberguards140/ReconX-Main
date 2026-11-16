"""phase_18_campaign_orchestration

Revision ID: f7a8b9c0d1e2
Revises: e6f7a8b9c0d1
Create Date: 2026-09-07 19:15:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f7a8b9c0d1e2"
down_revision: str | None = "e6f7a8b9c0d1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)

    # 1. Alter security_campaigns to add Phase 18 columns
    sec_cols = {c["name"] for c in insp.get_columns("security_campaigns")}
    with op.batch_alter_table("security_campaigns") as batch_op:
        if "organization_id" not in sec_cols:
            batch_op.add_column(sa.Column("organization_id", sa.String(length=36), nullable=True))
        if "description" not in sec_cols:
            batch_op.add_column(sa.Column("description", sa.Text(), nullable=False, server_default=""))
        if "campaign_type" not in sec_cols:
            batch_op.add_column(sa.Column("campaign_type", sa.String(length=64), nullable=False, server_default="ATTACK_SURFACE_REVIEW"))
        if "authorization_snapshot_json" not in sec_cols:
            batch_op.add_column(sa.Column("authorization_snapshot_json", sa.Text(), nullable=False, server_default="{}"))
        if "policy_snapshot_json" not in sec_cols:
            batch_op.add_column(sa.Column("policy_snapshot_json", sa.Text(), nullable=False, server_default="{}"))
        if "deadline" not in sec_cols:
            batch_op.add_column(sa.Column("deadline", sa.DateTime(timezone=True), nullable=True))
        if "budget_id" not in sec_cols:
            batch_op.add_column(sa.Column("budget_id", sa.String(length=36), nullable=True))
        if "resource_limits_json" not in sec_cols:
            batch_op.add_column(sa.Column("resource_limits_json", sa.Text(), nullable=False, server_default="{}"))
        if "assessment_count" not in sec_cols:
            batch_op.add_column(sa.Column("assessment_count", sa.Integer(), nullable=False, server_default="0"))
        if "finding_count" not in sec_cols:
            batch_op.add_column(sa.Column("finding_count", sa.Integer(), nullable=False, server_default="0"))
        if "issue_count" not in sec_cols:
            batch_op.add_column(sa.Column("issue_count", sa.Integer(), nullable=False, server_default="0"))
        if "validation_count" not in sec_cols:
            batch_op.add_column(sa.Column("validation_count", sa.Integer(), nullable=False, server_default="0"))
        if "remediation_count" not in sec_cols:
            batch_op.add_column(sa.Column("remediation_count", sa.Integer(), nullable=False, server_default="0"))
        if "risk_before" not in sec_cols:
            batch_op.add_column(sa.Column("risk_before", sa.Float(), nullable=False, server_default="0.0"))
        if "risk_current" not in sec_cols:
            batch_op.add_column(sa.Column("risk_current", sa.Float(), nullable=False, server_default="0.0"))
        if "risk_reduced" not in sec_cols:
            batch_op.add_column(sa.Column("risk_reduced", sa.Float(), nullable=False, server_default="0.0"))
        if "objective_progress" not in sec_cols:
            batch_op.add_column(sa.Column("objective_progress", sa.Float(), nullable=False, server_default="0.0"))
        if "created_by" not in sec_cols:
            batch_op.add_column(sa.Column("created_by", sa.String(length=64), nullable=True))
        if "updated_by" not in sec_cols:
            batch_op.add_column(sa.Column("updated_by", sa.String(length=64), nullable=True))

    # 2. Alter campaign_plans to add Phase 18 columns
    plan_cols = {c["name"] for c in insp.get_columns("campaign_plans")}
    with op.batch_alter_table("campaign_plans") as batch_op:
        if "version" not in plan_cols:
            batch_op.add_column(sa.Column("version", sa.Integer(), nullable=False, server_default="1"))
        if "dag_json" not in plan_cols:
            batch_op.add_column(sa.Column("dag_json", sa.Text(), nullable=False, server_default="{}"))
        if "milestones_json" not in plan_cols:
            batch_op.add_column(sa.Column("milestones_json", sa.Text(), nullable=False, server_default="[]"))
        if "stop_conditions_json" not in plan_cols:
            batch_op.add_column(sa.Column("stop_conditions_json", sa.Text(), nullable=False, server_default="[]"))
        if "rejection_reason" not in plan_cols:
            batch_op.add_column(sa.Column("rejection_reason", sa.Text(), nullable=True))

    # 3. campaign_objectives
    op.create_table(
        "campaign_objectives",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("campaign_id", sa.String(length=36), sa.ForeignKey("security_campaigns.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("organization_id", sa.String(length=36), nullable=True, index=True),
        sa.Column("name", sa.String(length=255), nullable=False, index=True),
        sa.Column("description", sa.Text(), nullable=False, default=""),
        sa.Column("objective_type", sa.String(length=64), nullable=False, default="REDUCE_EXPOSURE", index=True),
        sa.Column("priority", sa.Integer(), nullable=False, default=50, index=True),
        sa.Column("weight", sa.Float(), nullable=False, default=1.0),
        sa.Column("success_criteria_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("target_scope_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("risk_threshold", sa.Float(), nullable=False, default=0.0),
        sa.Column("required_confidence", sa.Float(), nullable=False, default=0.7),
        sa.Column("deadline", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, default="PENDING", index=True),
        sa.Column("progress", sa.Float(), nullable=False, default=0.0),
        sa.Column("evidence_refs_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("eval_details_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 4. campaign_objective_dependencies
    op.create_table(
        "campaign_objective_dependencies",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("campaign_id", sa.String(length=36), sa.ForeignKey("security_campaigns.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("objective_id", sa.String(length=36), sa.ForeignKey("campaign_objectives.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("depends_on_objective_id", sa.String(length=36), sa.ForeignKey("campaign_objectives.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("dependency_type", sa.String(length=32), nullable=False, default="DEPENDS_ON", index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 5. campaign_plan_revisions
    op.create_table(
        "campaign_plan_revisions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("campaign_id", sa.String(length=36), sa.ForeignKey("security_campaigns.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("plan_id", sa.String(length=36), nullable=True, index=True),
        sa.Column("revision_number", sa.Integer(), nullable=False, default=1),
        sa.Column("trigger", sa.String(length=128), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("evidence_refs_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("previous_plan_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("new_plan_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("actor", sa.String(length=64), nullable=False, default="SYSTEM"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 6. campaign_milestones
    op.create_table(
        "campaign_milestones",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("campaign_id", sa.String(length=36), sa.ForeignKey("security_campaigns.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("milestone_type", sa.String(length=64), nullable=False, index=True),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, default=""),
        sa.Column("status", sa.String(length=32), nullable=False, default="PENDING", index=True),
        sa.Column("reached_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("evidence_refs_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 7. campaign_checkpoints
    op.create_table(
        "campaign_checkpoints",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("campaign_id", sa.String(length=36), sa.ForeignKey("security_campaigns.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("checkpoint_type", sa.String(length=64), nullable=False, default="PERIODIC", index=True),
        sa.Column("checkpoint_name", sa.String(length=128), nullable=False),
        sa.Column("risk_score", sa.Float(), nullable=False, default=0.0),
        sa.Column("exposure_count", sa.Integer(), nullable=False, default=0),
        sa.Column("objectives_satisfied", sa.Integer(), nullable=False, default=0),
        sa.Column("open_issues_count", sa.Integer(), nullable=False, default=0),
        sa.Column("control_coverage", sa.Float(), nullable=False, default=0.0),
        sa.Column("detection_coverage", sa.Float(), nullable=False, default=0.0),
        sa.Column("resource_usage_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("evidence_quality", sa.Float(), nullable=False, default=1.0),
        sa.Column("metrics_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 8. campaign_blockers
    op.create_table(
        "campaign_blockers",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("campaign_id", sa.String(length=36), sa.ForeignKey("security_campaigns.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("objective_id", sa.String(length=36), nullable=True, index=True),
        sa.Column("blocker_type", sa.String(length=64), nullable=False, index=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("impact", sa.Text(), nullable=False, default=""),
        sa.Column("status", sa.String(length=32), nullable=False, default="ACTIVE", index=True),
        sa.Column("required_action", sa.Text(), nullable=False, default=""),
        sa.Column("owner", sa.String(length=64), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 9. campaign_resource_allocations
    op.create_table(
        "campaign_resource_allocations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("campaign_id", sa.String(length=36), sa.ForeignKey("security_campaigns.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("objective_id", sa.String(length=36), nullable=True, index=True),
        sa.Column("budget_id", sa.String(length=36), nullable=True, index=True),
        sa.Column("allocated_requests", sa.Integer(), nullable=False, default=500),
        sa.Column("allocated_runtime_sec", sa.Integer(), nullable=False, default=3600),
        sa.Column("allocated_workers", sa.Integer(), nullable=False, default=2),
        sa.Column("allocated_cost", sa.Float(), nullable=False, default=20.0),
        sa.Column("used_requests", sa.Integer(), nullable=False, default=0),
        sa.Column("used_runtime_sec", sa.Integer(), nullable=False, default=0),
        sa.Column("used_cost", sa.Float(), nullable=False, default=0.0),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 10. campaign_objective_evaluations
    op.create_table(
        "campaign_objective_evaluations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("campaign_id", sa.String(length=36), sa.ForeignKey("security_campaigns.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("objective_id", sa.String(length=36), sa.ForeignKey("campaign_objectives.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("evaluation_result", sa.String(length=32), nullable=False, default="NOT_SATISFIED", index=True),
        sa.Column("score", sa.Float(), nullable=False, default=0.0),
        sa.Column("confidence", sa.Float(), nullable=False, default=1.0),
        sa.Column("evidence_summary_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("rationale", sa.Text(), nullable=False, default=""),
        sa.Column("evaluated_by", sa.String(length=64), nullable=False, default="SYSTEM"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 11. campaign_snapshots
    op.create_table(
        "campaign_snapshots",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("campaign_id", sa.String(length=36), sa.ForeignKey("security_campaigns.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("snapshot_type", sa.String(length=32), nullable=False, default="CURRENT", index=True),
        sa.Column("state_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("risk_score", sa.Float(), nullable=False, default=0.0),
        sa.Column("exposure_count", sa.Integer(), nullable=False, default=0),
        sa.Column("findings_count", sa.Integer(), nullable=False, default=0),
        sa.Column("issues_count", sa.Integer(), nullable=False, default=0),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 12. campaign_diffs
    op.create_table(
        "campaign_diffs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("campaign_id", sa.String(length=36), sa.ForeignKey("security_campaigns.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("base_snapshot_id", sa.String(length=36), sa.ForeignKey("campaign_snapshots.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("target_snapshot_id", sa.String(length=36), sa.ForeignKey("campaign_snapshots.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("diff_summary_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("risk_delta", sa.Float(), nullable=False, default=0.0),
        sa.Column("exposure_delta", sa.Integer(), nullable=False, default=0),
        sa.Column("resolved_issues_count", sa.Integer(), nullable=False, default=0),
        sa.Column("new_findings_count", sa.Integer(), nullable=False, default=0),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 13. campaign_events
    op.create_table(
        "campaign_events",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("campaign_id", sa.String(length=36), sa.ForeignKey("security_campaigns.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("organization_id", sa.String(length=36), nullable=True, index=True),
        sa.Column("event_type", sa.String(length=64), nullable=False, index=True),
        sa.Column("correlation_id", sa.String(length=64), nullable=False, index=True),
        sa.Column("payload_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("actor", sa.String(length=64), nullable=False, default="SYSTEM"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("campaign_events")
    op.drop_table("campaign_diffs")
    op.drop_table("campaign_snapshots")
    op.drop_table("campaign_objective_evaluations")
    op.drop_table("campaign_resource_allocations")
    op.drop_table("campaign_blockers")
    op.drop_table("campaign_checkpoints")
    op.drop_table("campaign_milestones")
    op.drop_table("campaign_plan_revisions")
    op.drop_table("campaign_objective_dependencies")
    op.drop_table("campaign_objectives")

    conn = op.get_bind()
    insp = sa.inspect(conn)
    tables = set(insp.get_table_names())

    if "campaign_plans" in tables:
        plan_cols = {c["name"] for c in insp.get_columns("campaign_plans")}
        with op.batch_alter_table("campaign_plans") as batch_op:
            for col in ["rejection_reason", "stop_conditions_json", "milestones_json", "dag_json", "version"]:
                if col in plan_cols:
                    batch_op.drop_column(col)

    if "security_campaigns" in tables:
        sec_cols = {c["name"] for c in insp.get_columns("security_campaigns")}
        with op.batch_alter_table("security_campaigns") as batch_op:
            for col in [
                "updated_by", "created_by", "objective_progress", "risk_reduced",
                "risk_current", "risk_before", "remediation_count", "validation_count",
                "issue_count", "finding_count", "assessment_count", "resource_limits_json",
                "budget_id", "deadline", "policy_snapshot_json", "authorization_snapshot_json",
                "campaign_type", "description", "organization_id"
            ]:
                if col in sec_cols:
                    batch_op.drop_column(col)
