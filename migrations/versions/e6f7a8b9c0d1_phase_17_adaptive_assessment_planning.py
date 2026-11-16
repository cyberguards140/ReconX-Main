"""phase_17_adaptive_assessment_planning

Revision ID: e6f7a8b9c0d1
Revises: d5e6f7a8b9c0
Create Date: 2026-09-07 18:45:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e6f7a8b9c0d1"
down_revision: str | None = "d5e6f7a8b9c0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. assessment_opportunities
    op.create_table(
        "assessment_opportunities",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("organization_id", sa.String(length=36), nullable=True, index=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("entity_type", sa.String(length=64), nullable=False, index=True),
        sa.Column("entity_id", sa.String(length=64), nullable=False, index=True),
        sa.Column("opportunity_type", sa.String(length=50), nullable=False, index=True),
        sa.Column("risk_score", sa.Float(), nullable=False, default=0.0),
        sa.Column("uncertainty_score", sa.Float(), nullable=False, default=0.5),
        sa.Column("investigation_value", sa.Float(), nullable=False, default=0.0),
        sa.Column("expected_risk_reduction", sa.Float(), nullable=False, default=0.0),
        sa.Column("expected_information_gain", sa.Float(), nullable=False, default=0.0),
        sa.Column("attack_path_relevance", sa.Float(), nullable=False, default=0.0),
        sa.Column("exposure_relevance", sa.Float(), nullable=False, default=0.0),
        sa.Column("business_relevance", sa.Float(), nullable=False, default=0.0),
        sa.Column("confidence", sa.Float(), nullable=False, default=0.5),
        sa.Column("evidence_quality", sa.Float(), nullable=False, default=0.5),
        sa.Column("freshness", sa.Float(), nullable=False, default=1.0),
        sa.Column("estimated_cost", sa.Float(), nullable=False, default=10.0),
        sa.Column("estimated_duration", sa.Float(), nullable=False, default=60.0),
        sa.Column("estimated_requests", sa.Integer(), nullable=False, default=50),
        sa.Column("estimated_resources_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("operational_risk", sa.Float(), nullable=False, default=0.0),
        sa.Column("recommended_strategy", sa.String(length=64), nullable=False, index=True),
        sa.Column("required_approval", sa.Boolean(), nullable=False, default=False, index=True),
        sa.Column("priority", sa.Integer(), nullable=False, default=50, index=True),
        sa.Column("status", sa.String(length=32), nullable=False, default="IDENTIFIED", index=True),
        sa.Column("deduplication_key", sa.String(length=64), nullable=False, index=True),
        sa.Column("rationale", sa.Text(), nullable=False, default=""),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 2. assessment_opportunity_factors
    op.create_table(
        "assessment_opportunity_factors",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("opportunity_id", sa.String(length=36), sa.ForeignKey("assessment_opportunities.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("factor_type", sa.String(length=50), nullable=False, index=True),
        sa.Column("factor_name", sa.String(length=100), nullable=False, index=True),
        sa.Column("contribution", sa.Float(), nullable=False, default=0.0),
        sa.Column("weight", sa.Float(), nullable=False, default=1.0),
        sa.Column("description", sa.Text(), nullable=False, default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 3. assessment_budgets
    op.create_table(
        "assessment_budgets",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("organization_id", sa.String(length=36), nullable=True, index=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True),
        sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("scope_level", sa.String(length=32), nullable=False, default="PROJECT", index=True),
        sa.Column("name", sa.String(length=128), nullable=False, default="Default Budget"),
        sa.Column("max_runtime", sa.Integer(), nullable=False, default=3600),
        sa.Column("max_requests", sa.Integer(), nullable=False, default=500),
        sa.Column("max_concurrent_tasks", sa.Integer(), nullable=False, default=5),
        sa.Column("max_workers", sa.Integer(), nullable=False, default=3),
        sa.Column("max_network_cost", sa.Float(), nullable=False, default=50.0),
        sa.Column("max_storage", sa.Float(), nullable=False, default=1024.0),
        sa.Column("max_cpu", sa.Float(), nullable=False, default=2.0),
        sa.Column("max_memory", sa.Float(), nullable=False, default=2048.0),
        sa.Column("max_depth", sa.Integer(), nullable=False, default=4),
        sa.Column("max_graph_traversal", sa.Integer(), nullable=False, default=100),
        sa.Column("max_verification_steps", sa.Integer(), nullable=False, default=10),
        sa.Column("is_active", sa.Boolean(), nullable=False, default=True, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 4. assessment_plans
    op.create_table(
        "assessment_plans",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("organization_id", sa.String(length=36), nullable=True, index=True),
        sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("opportunity_id", sa.String(length=36), sa.ForeignKey("assessment_opportunities.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("version", sa.Integer(), nullable=False, default=1),
        sa.Column("objective", sa.Text(), nullable=False, default=""),
        sa.Column("scope_snapshot_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("authorization_snapshot_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("policy_snapshot_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("strategy", sa.String(length=64), nullable=False, index=True),
        sa.Column("priority", sa.Integer(), nullable=False, default=50, index=True),
        sa.Column("budget_id", sa.String(length=36), sa.ForeignKey("assessment_budgets.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("budget_snapshot_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("stop_conditions_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("expected_value_score", sa.Float(), nullable=False, default=0.0),
        sa.Column("estimated_cost", sa.Float(), nullable=False, default=0.0),
        sa.Column("approval_requirements_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("approval_id", sa.String(length=36), nullable=True, index=True),
        sa.Column("status", sa.String(length=32), nullable=False, default="DRAFT", index=True),
        sa.Column("stop_reason", sa.String(length=100), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 5. assessment_plan_tasks
    op.create_table(
        "assessment_plan_tasks",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("plan_id", sa.String(length=36), sa.ForeignKey("assessment_plans.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("task_type", sa.String(length=64), nullable=False, index=True),
        sa.Column("target", sa.String(length=1024), nullable=False, default=""),
        sa.Column("sequence_order", sa.Integer(), nullable=False, default=1),
        sa.Column("status", sa.String(length=32), nullable=False, default="PENDING", index=True),
        sa.Column("parameters_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("result_summary", sa.Text(), nullable=False, default=""),
        sa.Column("evidence_refs_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("info_gain_produced", sa.Float(), nullable=False, default=0.0),
        sa.Column("cost_consumed", sa.Float(), nullable=False, default=0.0),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 6. assessment_plan_dependencies
    op.create_table(
        "assessment_plan_dependencies",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("plan_id", sa.String(length=36), sa.ForeignKey("assessment_plans.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("task_id", sa.String(length=36), sa.ForeignKey("assessment_plan_tasks.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("depends_on_task_id", sa.String(length=36), sa.ForeignKey("assessment_plan_tasks.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("dependency_type", sa.String(length=32), nullable=False, default="FINISH_TO_START"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 7. assessment_plan_revisions
    op.create_table(
        "assessment_plan_revisions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("plan_id", sa.String(length=36), sa.ForeignKey("assessment_plans.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("revision_number", sa.Integer(), nullable=False, default=1),
        sa.Column("previous_plan_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("new_plan_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("reason", sa.Text(), nullable=False, default=""),
        sa.Column("evidence_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("actor_id", sa.String(length=36), nullable=False, default="SYSTEM"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 8. assessment_plan_events
    op.create_table(
        "assessment_plan_events",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("plan_id", sa.String(length=36), sa.ForeignKey("assessment_plans.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("event_type", sa.String(length=64), nullable=False, index=True),
        sa.Column("payload_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("actor_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 9. assessment_strategy_statistics
    op.create_table(
        "assessment_strategy_statistics",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("strategy", sa.String(length=64), nullable=False, index=True),
        sa.Column("target_type", sa.String(length=64), nullable=False, default="ASSET", index=True),
        sa.Column("technology", sa.String(length=64), nullable=False, default="GENERIC", index=True),
        sa.Column("executions_count", sa.Integer(), nullable=False, default=0),
        sa.Column("success_count", sa.Integer(), nullable=False, default=0),
        sa.Column("total_information_gain", sa.Float(), nullable=False, default=0.0),
        sa.Column("total_cost", sa.Float(), nullable=False, default=0.0),
        sa.Column("total_runtime_seconds", sa.Float(), nullable=False, default=0.0),
        sa.Column("false_positive_count", sa.Integer(), nullable=False, default=0),
        sa.Column("validation_success_count", sa.Integer(), nullable=False, default=0),
        sa.Column("regression_detection_count", sa.Integer(), nullable=False, default=0),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 10. assessment_objectives
    op.create_table(
        "assessment_objectives",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("campaign_id", sa.String(length=36), nullable=True, index=True),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("objective_type", sa.String(length=64), nullable=False, default="RISK_REDUCTION", index=True),
        sa.Column("weight", sa.Float(), nullable=False, default=1.0),
        sa.Column("priority", sa.Integer(), nullable=False, default=50),
        sa.Column("deadline", sa.DateTime(timezone=True), nullable=True),
        sa.Column("success_conditions_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("is_active", sa.Boolean(), nullable=False, default=True, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 11. assessment_resource_reservations
    op.create_table(
        "assessment_resource_reservations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("plan_id", sa.String(length=36), sa.ForeignKey("assessment_plans.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("target_key", sa.String(length=255), nullable=False, index=True),
        sa.Column("reserved_workers", sa.Integer(), nullable=False, default=1),
        sa.Column("reserved_requests_per_sec", sa.Float(), nullable=False, default=5.0),
        sa.Column("lease_token", sa.String(length=64), nullable=False, index=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("status", sa.String(length=32), nullable=False, default="ACTIVE", index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("assessment_resource_reservations")
    op.drop_table("assessment_objectives")
    op.drop_table("assessment_strategy_statistics")
    op.drop_table("assessment_plan_events")
    op.drop_table("assessment_plan_revisions")
    op.drop_table("assessment_plan_dependencies")
    op.drop_table("assessment_plan_tasks")
    op.drop_table("assessment_plans")
    op.drop_table("assessment_budgets")
    op.drop_table("assessment_opportunity_factors")
    op.drop_table("assessment_opportunities")
