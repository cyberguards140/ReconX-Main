"""phase_19_portfolio_intelligence

Revision ID: a8b9c0d1e2f3
Revises: f7a8b9c0d1e2
Create Date: 2026-09-07 20:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a8b9c0d1e2f3"
down_revision: str | None = "f7a8b9c0d1e2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_portfolios
    if "security_portfolios" not in existing_tables:
        op.create_table(
            "security_portfolios",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("strategy_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("risk_tolerance", sa.String(length=32), nullable=False, server_default="MEDIUM"),
            sa.Column("business_context_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("budget_cost", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("resource_limits_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_by", sa.String(length=64), nullable=True),
            sa.Column("updated_by", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 2. portfolio_objectives
    if "portfolio_objectives" not in existing_tables:
        op.create_table(
            "portfolio_objectives",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("portfolio_id", sa.String(length=36), sa.ForeignKey("security_portfolios.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("objective_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("target_metric", sa.String(length=64), nullable=False),
            sa.Column("target_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("current_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("baseline_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ON_TRACK", index=True),
            sa.Column("deadline", sa.DateTime(timezone=True), nullable=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("weight", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("criteria_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 3. portfolio_strategies
    if "portfolio_strategies" not in existing_tables:
        op.create_table(
            "portfolio_strategies",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("portfolio_id", sa.String(length=36), sa.ForeignKey("security_portfolios.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("time_horizon_days", sa.Integer(), nullable=False, server_default="90"),
            sa.Column("risk_tolerance", sa.String(length=32), nullable=False, server_default="MEDIUM"),
            sa.Column("priority_areas_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("resource_constraints_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("security_targets_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 4. portfolio_risk_snapshots
    if "portfolio_risk_snapshots" not in existing_tables:
        op.create_table(
            "portfolio_risk_snapshots",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("portfolio_id", sa.String(length=36), sa.ForeignKey("security_portfolios.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("overall_risk", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("inherent_risk", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("current_risk", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("residual_risk", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("uncertainty", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("risk_trend", sa.String(length=32), nullable=False, server_default="STABLE"),
            sa.Column("risk_factors_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("concentration_data_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 5. portfolio_opportunities
    if "portfolio_opportunities" not in existing_tables:
        op.create_table(
            "portfolio_opportunities",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("portfolio_id", sa.String(length=36), sa.ForeignKey("security_portfolios.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("opportunity_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("risk_reduction", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("exposure_reduction", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("control_improvement", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("detection_improvement", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("estimated_cost", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("operational_risk", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("expected_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("dependencies_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="IDENTIFIED", index=True),
            sa.Column("priority_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("target_entity_type", sa.String(length=64), nullable=True),
            sa.Column("target_entity_id", sa.String(length=64), nullable=True),
            sa.Column("aligned_objectives_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("roadmap_phase", sa.String(length=32), nullable=False, server_default="NOW", index=True),
            sa.Column("horizon", sa.String(length=32), nullable=False, server_default="IMMEDIATE"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 6. portfolio_allocations
    if "portfolio_allocations" not in existing_tables:
        op.create_table(
            "portfolio_allocations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("portfolio_id", sa.String(length=36), sa.ForeignKey("security_portfolios.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("resource_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("total_capacity", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("allocated_capacity", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("used_capacity", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("unit", sa.String(length=32), nullable=False, server_default="HOURS"),
            sa.Column("allocation_breakdown_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("period_start", sa.DateTime(timezone=True), nullable=True),
            sa.Column("period_end", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 7. portfolio_bottlenecks
    if "portfolio_bottlenecks" not in existing_tables:
        op.create_table(
            "portfolio_bottlenecks",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("portfolio_id", sa.String(length=36), sa.ForeignKey("security_portfolios.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("bottleneck_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("cause", sa.Text(), nullable=False),
            sa.Column("impact", sa.Text(), nullable=False, server_default=""),
            sa.Column("waiting_time_hours", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("affected_entities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("owner", sa.String(length=64), nullable=True),
            sa.Column("recommended_mitigation", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 8. portfolio_scenarios
    if "portfolio_scenarios" not in existing_tables:
        op.create_table(
            "portfolio_scenarios",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("portfolio_id", sa.String(length=36), sa.ForeignKey("security_portfolios.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("scenario_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("parameters_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("simulated_risk_delta", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("simulated_exposure_delta", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("assumptions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("result_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("is_simulated", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 9. portfolio_forecasts
    if "portfolio_forecasts" not in existing_tables:
        op.create_table(
            "portfolio_forecasts",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("portfolio_id", sa.String(length=36), sa.ForeignKey("security_portfolios.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("forecast_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("horizon_days", sa.Integer(), nullable=False, server_default="90"),
            sa.Column("historical_window_days", sa.Integer(), nullable=False, server_default="90"),
            sa.Column("trajectory_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("assumptions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("uncertainty_range_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("is_forecast", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 10. portfolio_data_quality_records
    if "portfolio_data_quality_records" not in existing_tables:
        op.create_table(
            "portfolio_data_quality_records",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("portfolio_id", sa.String(length=36), sa.ForeignKey("security_portfolios.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("freshness_score", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("completeness_score", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("stale_assets_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("stale_findings_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("missing_ownership_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("missing_criticality_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("missing_evidence_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("data_quality_issues_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 11. portfolio_events
    if "portfolio_events" not in existing_tables:
        op.create_table(
            "portfolio_events",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("portfolio_id", sa.String(length=36), sa.ForeignKey("security_portfolios.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("event_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("correlation_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("actor", sa.String(length=64), nullable=False, server_default="SYSTEM"),
            sa.Column("payload_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    tables = set(insp.get_table_names())

    for tbl in [
        "portfolio_events",
        "portfolio_data_quality_records",
        "portfolio_forecasts",
        "portfolio_scenarios",
        "portfolio_bottlenecks",
        "portfolio_allocations",
        "portfolio_opportunities",
        "portfolio_risk_snapshots",
        "portfolio_strategies",
        "portfolio_objectives",
        "security_portfolios",
    ]:
        if tbl in tables:
            op.drop_table(tbl)
