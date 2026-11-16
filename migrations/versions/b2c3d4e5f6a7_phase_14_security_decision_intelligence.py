"""phase_14_security_decision_intelligence

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-09-07 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b2c3d4e5f6a7"
down_revision: Union[str, Sequence[str], None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    # 1. Create security_decisions table
    if "security_decisions" not in tables:
        op.create_table(
            "security_decisions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("decision_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("decision_type", sa.String(length=32), nullable=False, server_default="INVESTIGATE", index=True),
            sa.Column("subject_type", sa.String(length=50), nullable=False, server_default="ASSET", index=True),
            sa.Column("subject_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("target", sa.String(length=1024), nullable=False, server_default="", index=True),
            sa.Column("recommendation", sa.Text(), nullable=False, server_default=""),
            sa.Column("rationale", sa.Text(), nullable=False, server_default=""),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("priority", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("expected_value", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("cost", sa.Float(), nullable=False, server_default="10.0"),
            sa.Column("risk", sa.Float(), nullable=False, server_default="50.0", index=True),
            sa.Column("policy_constraints_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("approval_required", sa.Boolean(), nullable=False, server_default=sa.false(), index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="RECOMMENDED", index=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 2. Create decision_factors table
    if "decision_factors" not in tables:
        op.create_table(
            "decision_factors",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("decision_id", sa.String(length=36), sa.ForeignKey("security_decisions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("factor_name", sa.String(length=100), nullable=False, index=True),
            sa.Column("factor_category", sa.String(length=50), nullable=False, server_default="TECHNICAL", index=True),
            sa.Column("raw_value", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("normalized_value", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("weight", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("source", sa.String(length=100), nullable=False, server_default="SYSTEM"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 3. Create decision_alternatives table
    if "decision_alternatives" not in tables:
        op.create_table(
            "decision_alternatives",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("decision_id", sa.String(length=36), sa.ForeignKey("security_decisions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("action_name", sa.String(length=100), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("cost", sa.Float(), nullable=False, server_default="10.0"),
            sa.Column("expected_value", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("risk", sa.Float(), nullable=False, server_default="20.0"),
            sa.Column("approval_required", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 4. Create decision_conflicts table
    if "decision_conflicts" not in tables:
        op.create_table(
            "decision_conflicts",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("decision_id", sa.String(length=36), sa.ForeignKey("security_decisions.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("conflict_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("conflicting_factors_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("recommended_resolution", sa.Text(), nullable=False, server_default=""),
            sa.Column("required_human_input", sa.Boolean(), nullable=False, server_default=sa.true(), index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 5. Create decision_outcomes table
    if "decision_outcomes" not in tables:
        op.create_table(
            "decision_outcomes",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("decision_id", sa.String(length=36), sa.ForeignKey("security_decisions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("action_taken", sa.String(length=100), nullable=False, index=True),
            sa.Column("result_status", sa.String(length=32), nullable=False, server_default="COMPLETED", index=True),
            sa.Column("analyst_override", sa.Boolean(), nullable=False, server_default=sa.false(), index=True),
            sa.Column("override_reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("feedback_notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 6. Create security_risk_scenarios table
    if "security_risk_scenarios" not in tables:
        op.create_table(
            "security_risk_scenarios",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("scenario_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("target", sa.String(length=1024), nullable=False, index=True),
            sa.Column("asset_id", sa.String(length=36), sa.ForeignKey("assets.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("threat_condition", sa.Text(), nullable=False, server_default=""),
            sa.Column("security_weakness", sa.Text(), nullable=False, server_default=""),
            sa.Column("possible_consequence", sa.Text(), nullable=False, server_default=""),
            sa.Column("supporting_evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.7"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="HYPOTHETICAL", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 7. Create risk_factors table
    if "risk_factors" not in tables:
        op.create_table(
            "risk_factors",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("subject_type", sa.String(length=50), nullable=False, server_default="ASSET", index=True),
            sa.Column("subject_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("category", sa.String(length=50), nullable=False, server_default="TECHNICAL", index=True),
            sa.Column("name", sa.String(length=100), nullable=False, index=True),
            sa.Column("raw_value", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("normalized_value", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("source", sa.String(length=100), nullable=False, server_default="SYSTEM"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 8. Create remediation_opportunities table
    if "remediation_opportunities" not in tables:
        op.create_table(
            "remediation_opportunities",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("opportunity_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("cluster_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("title", sa.String(length=255), nullable=False, index=True),
            sa.Column("affected_issues_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("affected_assets_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("current_risk", sa.Float(), nullable=False, server_default="50.0", index=True),
            sa.Column("potential_risk_reduction", sa.Float(), nullable=False, server_default="20.0"),
            sa.Column("estimated_effort", sa.String(length=32), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("regression_risk", sa.Float(), nullable=False, server_default="10.0"),
            sa.Column("recommended_action", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 9. Create strategy_performances table
    if "strategy_performances" not in tables:
        op.create_table(
            "strategy_performances",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("strategy_name", sa.String(length=100), nullable=False, index=True),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("successes", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("false_positives", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("inconclusive_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("avg_cost", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("avg_info_gain", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("avg_duration_ms", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("last_updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 10. Create security_posture_snapshots table
    if "security_posture_snapshots" not in tables:
        op.create_table(
            "security_posture_snapshots",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("snapshot_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("exposure_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("vulnerability_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("control_effectiveness_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("detection_coverage_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("remediation_health_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("regression_rate_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("security_debt_score", sa.Float(), nullable=False, server_default="50.0"),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("overall_posture_score", sa.Float(), nullable=False, server_default="50.0", index=True),
            sa.Column("metrics_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    for table in [
        "security_posture_snapshots",
        "strategy_performances",
        "remediation_opportunities",
        "risk_factors",
        "security_risk_scenarios",
        "decision_outcomes",
        "decision_conflicts",
        "decision_alternatives",
        "decision_factors",
        "security_decisions",
    ]:
        if table in tables:
            op.drop_table(table)
