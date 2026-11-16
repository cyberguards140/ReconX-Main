"""phase_39_closed_loop_optimization

Revision ID: s6a7b8c9d0e1
Revises: r5f6a7b8c9d0
Create Date: 2026-09-12 19:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "s6a7b8c9d0e1"
down_revision: str | None = "r5f6a7b8c9d0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_optimization_profiles
    if "security_optimization_profiles" not in existing_tables:
        op.create_table(
            "security_optimization_profiles",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("optimization_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("objective", sa.String(length=64), nullable=False, index=True),
            sa.Column("scope", sa.String(length=64), nullable=False, server_default="PROJECT"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("optimization_mode", sa.String(length=32), nullable=False, server_default="OBSERVE", index=True),
            sa.Column("baseline_period", sa.String(length=32), nullable=False, server_default="30d"),
            sa.Column("evaluation_period", sa.String(length=32), nullable=False, server_default="7d"),
            sa.Column("metrics_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("thresholds_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("current_state_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("target_state_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("owner", sa.String(length=128), nullable=True),
            sa.Column("configuration_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("valid_from", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("valid_until", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 2. security_performance_metrics
    if "security_performance_metrics" not in existing_tables:
        op.create_table(
            "security_performance_metrics",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("metric_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("category", sa.String(length=64), nullable=False, index=True),
            sa.Column("definition", sa.Text(), nullable=False, server_default=""),
            sa.Column("formula", sa.Text(), nullable=False, server_default=""),
            sa.Column("unit", sa.String(length=32), nullable=False, server_default="ratio"),
            sa.Column("direction", sa.String(length=32), nullable=False, server_default="HIGHER_IS_BETTER"),
            sa.Column("baseline", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("current_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("target_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="MEDIUM"),
            sa.Column("data_quality", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("source_references_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("period_start", sa.DateTime(timezone=True), nullable=True),
            sa.Column("period_end", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 3. security_strategy_performances
    if "security_strategy_performances" not in existing_tables:
        op.create_table(
            "security_strategy_performances",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("performance_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("strategy_id", sa.String(length=36), sa.ForeignKey("security_strategies.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("evaluation_period", sa.String(length=64), nullable=False, server_default="ALL_TIME"),
            sa.Column("expected_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("actual_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("expected_cost", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("actual_cost", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("expected_outcome", sa.Text(), nullable=False, server_default=""),
            sa.Column("actual_outcome", sa.Text(), nullable=False, server_default=""),
            sa.Column("effectiveness_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("efficiency_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("security_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("operational_cost", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="MEDIUM"),
            sa.Column("data_quality", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("failure_reasons_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("success_factors_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("drift_state", sa.String(length=32), nullable=False, server_default="STABLE", index=True),
            sa.Column("recommendation_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 4. security_optimization_opportunities
    if "security_optimization_opportunities" not in existing_tables:
        op.create_table(
            "security_optimization_opportunities",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("opportunity_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("subject", sa.String(length=255), nullable=False, index=True),
            sa.Column("objective", sa.String(length=64), nullable=False, index=True),
            sa.Column("problem", sa.Text(), nullable=False, server_default=""),
            sa.Column("observed_gap", sa.Text(), nullable=False, server_default=""),
            sa.Column("supporting_metrics_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("supporting_evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("historical_references_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("expected_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("estimated_cost", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("operational_risk", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="MEDIUM"),
            sa.Column("data_quality", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("alternatives_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("constraints_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("dependencies_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("recommended_action", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="IDENTIFIED", index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 5. security_optimization_bottlenecks
    if "security_optimization_bottlenecks" not in existing_tables:
        op.create_table(
            "security_optimization_bottlenecks",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("bottleneck_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("bottleneck_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("severity", sa.String(length=32), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("duration_hours", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("affected_scope", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("impact_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("root_cause_hypothesis", sa.Text(), nullable=False, server_default=""),
            sa.Column("recommended_next_step", sa.Text(), nullable=False, server_default=""),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="MEDIUM"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 6. security_optimization_outcomes
    if "security_optimization_outcomes" not in existing_tables:
        op.create_table(
            "security_optimization_outcomes",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("outcome_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("optimization_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("strategy_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("objective", sa.String(length=64), nullable=False, index=True),
            sa.Column("expected_result", sa.Text(), nullable=False, server_default=""),
            sa.Column("actual_result", sa.Text(), nullable=False, server_default=""),
            sa.Column("security_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("cost", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("duration_seconds", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("risk_change", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("coverage_change", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="MEDIUM"),
            sa.Column("data_quality", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="SUCCESSFUL", index=True),
            sa.Column("attribution_level", sa.String(length=64), nullable=False, server_default="OBSERVED_IMPROVEMENT"),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 7. security_optimization_experiments
    if "security_optimization_experiments" not in existing_tables:
        op.create_table(
            "security_optimization_experiments",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("experiment_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("variant_a_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("variant_b_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("metrics_evaluated_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="DRAFT", index=True),
            sa.Column("start_time", sa.DateTime(timezone=True), nullable=True),
            sa.Column("end_time", sa.DateTime(timezone=True), nullable=True),
            sa.Column("winner_variant", sa.String(length=32), nullable=True),
            sa.Column("evaluation_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )


def downgrade() -> None:
    op.drop_table("security_optimization_experiments")
    op.drop_table("security_optimization_outcomes")
    op.drop_table("security_optimization_bottlenecks")
    op.drop_table("security_optimization_opportunities")
    op.drop_table("security_strategy_performances")
    op.drop_table("security_performance_metrics")
    op.drop_table("security_optimization_profiles")
