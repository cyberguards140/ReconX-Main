"""phase_10_autonomous_security_intelligence_and_adaptive_bug_bounty_engine

Revision ID: d0e1f2a3b4c5
Revises: c9d0e1f2a3b4
Create Date: 2026-09-06 21:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d0e1f2a3b4c5"
down_revision: Union[str, Sequence[str], None] = "c9d0e1f2a3b4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    # 1. Augment security_relationships
    if "security_relationships" in tables:
        rel_cols = [c["name"] for c in inspector.get_columns("security_relationships")]
        if "status" not in rel_cols:
            op.add_column("security_relationships", sa.Column("status", sa.String(length=32), nullable=False, server_default="CONFIRMED"))
            op.create_index("ix_security_relationships_status", "security_relationships", ["status"])
        if "discovery_method" not in rel_cols:
            op.add_column("security_relationships", sa.Column("discovery_method", sa.String(length=50), nullable=False, server_default="DIRECT_OBSERVATION"))
            op.create_index("ix_security_relationships_discovery_method", "security_relationships", ["discovery_method"])
        if "last_observed_at" not in rel_cols:
            op.add_column("security_relationships", sa.Column("last_observed_at", sa.DateTime(timezone=True), nullable=True))

    # 2. Augment security_hypotheses
    if "security_hypotheses" in tables:
        hypo_cols = [c["name"] for c in inspector.get_columns("security_hypotheses")]
        if "target" not in hypo_cols:
            op.add_column("security_hypotheses", sa.Column("target", sa.String(length=1024), nullable=False, server_default=""))
            op.create_index("ix_security_hypotheses_target", "security_hypotheses", ["target"])
        if "hypothesis_type" not in hypo_cols:
            op.add_column("security_hypotheses", sa.Column("hypothesis_type", sa.String(length=100), nullable=False, server_default="GENERAL"))
            op.create_index("ix_security_hypotheses_hypothesis_type", "security_hypotheses", ["hypothesis_type"])
        if "description" not in hypo_cols:
            op.add_column("security_hypotheses", sa.Column("description", sa.Text(), nullable=False, server_default=""))
        if "rationale" not in hypo_cols:
            op.add_column("security_hypotheses", sa.Column("rationale", sa.Text(), nullable=False, server_default=""))
        if "supporting_observations_json" not in hypo_cols:
            op.add_column("security_hypotheses", sa.Column("supporting_observations_json", sa.Text(), nullable=False, server_default="[]"))
        if "contradicting_observations_json" not in hypo_cols:
            op.add_column("security_hypotheses", sa.Column("contradicting_observations_json", sa.Text(), nullable=False, server_default="[]"))
        if "priority" not in hypo_cols:
            op.add_column("security_hypotheses", sa.Column("priority", sa.String(length=20), nullable=False, server_default="MEDIUM"))
            op.create_index("ix_security_hypotheses_priority", "security_hypotheses", ["priority"])
        if "last_evaluated_at" not in hypo_cols:
            op.add_column("security_hypotheses", sa.Column("last_evaluated_at", sa.DateTime(timezone=True), nullable=True))
        if "related_findings_json" not in hypo_cols:
            op.add_column("security_hypotheses", sa.Column("related_findings_json", sa.Text(), nullable=False, server_default="[]"))
        if "related_tasks_json" not in hypo_cols:
            op.add_column("security_hypotheses", sa.Column("related_tasks_json", sa.Text(), nullable=False, server_default="[]"))
        if "evidence_refs_json" not in hypo_cols:
            op.add_column("security_hypotheses", sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"))

    # 3. intelligence_decisions
    if "intelligence_decisions" not in tables:
        op.create_table(
            "intelligence_decisions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
            sa.Column("hypothesis_id", sa.String(length=36), sa.ForeignKey("security_hypotheses.id", ondelete="SET NULL"), nullable=True),
            sa.Column("target", sa.String(length=1024), nullable=False),
            sa.Column("decision", sa.String(length=50), nullable=False, server_default="INVESTIGATE"),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("expected_value", sa.String(length=50), nullable=False, server_default="MEDIUM"),
            sa.Column("estimated_cost", sa.String(length=50), nullable=False, server_default="LOW"),
            sa.Column("required_approval", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("policy_status", sa.String(length=50), nullable=False, server_default="ALLOWED"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("executed", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("execution_details_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_intelligence_decisions_project_id", "intelligence_decisions", ["project_id"])
        op.create_index("ix_intelligence_decisions_hypothesis_id", "intelligence_decisions", ["hypothesis_id"])
        op.create_index("ix_intelligence_decisions_target", "intelligence_decisions", ["target"])
        op.create_index("ix_intelligence_decisions_decision", "intelligence_decisions", ["decision"])
        op.create_index("ix_intelligence_decisions_expected_value", "intelligence_decisions", ["expected_value"])
        op.create_index("ix_intelligence_decisions_estimated_cost", "intelligence_decisions", ["estimated_cost"])
        op.create_index("ix_intelligence_decisions_required_approval", "intelligence_decisions", ["required_approval"])
        op.create_index("ix_intelligence_decisions_policy_status", "intelligence_decisions", ["policy_status"])
        op.create_index("ix_intelligence_decisions_executed", "intelligence_decisions", ["executed"])

    # 4. opportunity_scores
    if "opportunity_scores" not in tables:
        op.create_table(
            "opportunity_scores",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
            sa.Column("hypothesis_id", sa.String(length=36), sa.ForeignKey("security_hypotheses.id", ondelete="SET NULL"), nullable=True),
            sa.Column("target", sa.String(length=1024), nullable=False),
            sa.Column("relevance", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("exposure", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("impact_potential", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("investigation_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("novelty", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("chain_potential", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("regression_risk", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("investigation_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("reasons_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_opportunity_scores_project_id", "opportunity_scores", ["project_id"])
        op.create_index("ix_opportunity_scores_hypothesis_id", "opportunity_scores", ["hypothesis_id"])
        op.create_index("ix_opportunity_scores_target", "opportunity_scores", ["target"])
        op.create_index("ix_opportunity_scores_investigation_score", "opportunity_scores", ["investigation_score"])
        op.create_index("ix_opportunity_scores_status", "opportunity_scores", ["status"])

    # 5. intelligence_observations
    if "intelligence_observations" not in tables:
        op.create_table(
            "intelligence_observations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
            sa.Column("hypothesis_id", sa.String(length=36), sa.ForeignKey("security_hypotheses.id", ondelete="SET NULL"), nullable=True),
            sa.Column("observation_type", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=1024), nullable=False),
            sa.Column("endpoint", sa.String(length=1024), nullable=False, server_default=""),
            sa.Column("parameter", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("context_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("evidence_id", sa.String(length=36), nullable=True),
            sa.Column("impact_on_hypothesis", sa.String(length=50), nullable=False, server_default="NEUTRAL"),
            sa.Column("confidence_delta", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_intelligence_observations_project_id", "intelligence_observations", ["project_id"])
        op.create_index("ix_intelligence_observations_hypothesis_id", "intelligence_observations", ["hypothesis_id"])
        op.create_index("ix_intelligence_observations_observation_type", "intelligence_observations", ["observation_type"])
        op.create_index("ix_intelligence_observations_target", "intelligence_observations", ["target"])
        op.create_index("ix_intelligence_observations_endpoint", "intelligence_observations", ["endpoint"])
        op.create_index("ix_intelligence_observations_impact_on_hypothesis", "intelligence_observations", ["impact_on_hypothesis"])

    # 6. security_cases
    if "security_cases" not in tables:
        op.create_table(
            "security_cases",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("hypothesis_id", sa.String(length=36), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN"),
            sa.Column("priority", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("assigned_to", sa.String(length=36), nullable=True),
            sa.Column("report_ready", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("duplicate_status", sa.String(length=32), nullable=False, server_default="UNIQUE"),
            sa.Column("findings_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("affected_assets_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("attack_path_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("timeline_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("analyst_notes_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_security_cases_project_id", "security_cases", ["project_id"])
        op.create_index("ix_security_cases_title", "security_cases", ["title"])
        op.create_index("ix_security_cases_hypothesis_id", "security_cases", ["hypothesis_id"])
        op.create_index("ix_security_cases_status", "security_cases", ["status"])
        op.create_index("ix_security_cases_priority", "security_cases", ["priority"])
        op.create_index("ix_security_cases_assigned_to", "security_cases", ["assigned_to"])
        op.create_index("ix_security_cases_report_ready", "security_cases", ["report_ready"])
        op.create_index("ix_security_cases_duplicate_status", "security_cases", ["duplicate_status"])

    # 7. security_regressions
    if "security_regressions" not in tables:
        op.create_table(
            "security_regressions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
            sa.Column("target", sa.String(length=1024), nullable=False),
            sa.Column("property_name", sa.String(length=255), nullable=False),
            sa.Column("previous_state_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("current_state_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("significance", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("evidence_id", sa.String(length=36), nullable=True),
            sa.Column("recommended_verification", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="DETECTED"),
            sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_security_regressions_project_id", "security_regressions", ["project_id"])
        op.create_index("ix_security_regressions_target", "security_regressions", ["target"])
        op.create_index("ix_security_regressions_property_name", "security_regressions", ["property_name"])
        op.create_index("ix_security_regressions_significance", "security_regressions", ["significance"])
        op.create_index("ix_security_regressions_status", "security_regressions", ["status"])
        op.create_index("ix_security_regressions_detected_at", "security_regressions", ["detected_at"])

    # 8. strategy_statistics
    if "strategy_statistics" not in tables:
        op.create_table(
            "strategy_statistics",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), nullable=True),
            sa.Column("strategy_name", sa.String(length=100), nullable=False),
            sa.Column("total_runs", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("success_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("failure_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("timeout_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("avg_duration_ms", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("findings_produced", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("duplicates_produced", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("target_compatibility_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_strategy_statistics_project_id", "strategy_statistics", ["project_id"])
        op.create_index("ix_strategy_statistics_strategy_name", "strategy_statistics", ["strategy_name"])

    # 9. intelligence_approvals
    if "intelligence_approvals" not in tables:
        op.create_table(
            "intelligence_approvals",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
            sa.Column("requested_action", sa.String(length=100), nullable=False),
            sa.Column("target", sa.String(length=1024), nullable=False),
            sa.Column("rationale", sa.Text(), nullable=False, server_default=""),
            sa.Column("policy_context_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("risk_level", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("evidence_id", sa.String(length=36), nullable=True),
            sa.Column("requester_id", sa.String(length=36), nullable=True),
            sa.Column("approver_id", sa.String(length=36), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING"),
            sa.Column("rejection_reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_intelligence_approvals_project_id", "intelligence_approvals", ["project_id"])
        op.create_index("ix_intelligence_approvals_requested_action", "intelligence_approvals", ["requested_action"])
        op.create_index("ix_intelligence_approvals_target", "intelligence_approvals", ["target"])
        op.create_index("ix_intelligence_approvals_risk_level", "intelligence_approvals", ["risk_level"])
        op.create_index("ix_intelligence_approvals_status", "intelligence_approvals", ["status"])
        op.create_index("ix_intelligence_approvals_requested_at", "intelligence_approvals", ["requested_at"])


def downgrade() -> None:
    op.drop_table("intelligence_approvals")
    op.drop_table("strategy_statistics")
    op.drop_table("security_regressions")
    op.drop_table("security_cases")
    op.drop_table("intelligence_observations")
    op.drop_table("opportunity_scores")
    op.drop_table("intelligence_decisions")
