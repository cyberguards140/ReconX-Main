"""phase_38_adaptive_security_strategy

Revision ID: r5f6a7b8c9d0
Revises: q4e5f6a7b8c9
Create Date: 2026-09-12 18:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "r5f6a7b8c9d0"
down_revision: str | None = "q4e5f6a7b8c9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_strategies
    if "security_strategies" not in existing_tables:
        op.create_table(
            "security_strategies",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("strategy_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("objective", sa.String(length=64), nullable=False, index=True),
            sa.Column("scope", sa.String(length=64), nullable=False, server_default="PROJECT"),
            sa.Column("strategy_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PROPOSED", index=True),
            sa.Column("priority", sa.String(length=32), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="MEDIUM"),
            sa.Column("utility_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("expected_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("estimated_cost", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("operational_risk", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("evidence_basis_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("knowledge_references_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("decision_references_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("preconditions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("stop_conditions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("valid_from", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("valid_until", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_evaluated_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 2. security_strategy_recommendations
    if "security_strategy_recommendations" not in existing_tables:
        op.create_table(
            "security_strategy_recommendations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("recommendation_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("strategy_id", sa.String(length=36), sa.ForeignKey("security_strategies.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("subject", sa.String(length=255), nullable=False, index=True),
            sa.Column("objective", sa.String(length=64), nullable=False, index=True),
            sa.Column("recommendation_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("supporting_evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("knowledge_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("pattern_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("prediction_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("verification_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("expected_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("estimated_cost", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("risk_reduction_estimate", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="MEDIUM"),
            sa.Column("alternatives_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("constraints_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="GENERATED", index=True),
            sa.Column("decision_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 3. security_strategy_versions
    if "security_strategy_versions" not in existing_tables:
        op.create_table(
            "security_strategy_versions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("version_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("strategy_id", sa.String(length=36), sa.ForeignKey("security_strategies.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("version_number", sa.Integer(), nullable=False, index=True),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False),
            sa.Column("objective", sa.String(length=64), nullable=False),
            sa.Column("diff_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("changed_by", sa.String(length=64), nullable=True),
            sa.Column("snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 4. security_strategy_outcomes
    if "security_strategy_outcomes" not in existing_tables:
        op.create_table(
            "security_strategy_outcomes",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("outcome_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("strategy_id", sa.String(length=36), sa.ForeignKey("security_strategies.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("objective", sa.String(length=64), nullable=False, index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="SUCCESSFUL", index=True),
            sa.Column("expected_result", sa.Text(), nullable=False, server_default=""),
            sa.Column("actual_result", sa.Text(), nullable=False, server_default=""),
            sa.Column("security_value_delivered", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("cost_incurred", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("duration_seconds", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="MEDIUM"),
            sa.Column("is_degraded", sa.Boolean(), nullable=False, server_default=sa.false(), index=True),
            sa.Column("feedback_logged_to_knowledge", sa.Boolean(), nullable=False, server_default=sa.false(), index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )


def downgrade() -> None:
    op.drop_table("security_strategy_outcomes")
    op.drop_table("security_strategy_versions")
    op.drop_table("security_strategy_recommendations")
    op.drop_table("security_strategies")
