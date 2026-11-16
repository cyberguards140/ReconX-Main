"""phase_20_security_assurance

Revision ID: b9c0d1e2f3a4
Revises: a8b9c0d1e2f3
Create Date: 2026-09-07 20:30:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b9c0d1e2f3a4"
down_revision: str | None = "a8b9c0d1e2f3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_outcomes
    if "security_outcomes" not in existing_tables:
        op.create_table(
            "security_outcomes",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("program_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("portfolio_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("objective_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("outcome_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PLANNED", index=True),
            sa.Column("baseline_snapshot_id", sa.String(length=64), nullable=True),
            sa.Column("target_snapshot_id", sa.String(length=64), nullable=True),
            sa.Column("current_snapshot_id", sa.String(length=64), nullable=True),
            sa.Column("baseline_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("target_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("current_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("unit", sa.String(length=32), nullable=False, server_default="count"),
            sa.Column("direction", sa.String(length=32), nullable=False, server_default="LOWER_IS_BETTER"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("evidence_quality", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("durability_score", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("regression_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 2. security_metric_definitions
    if "security_metric_definitions" not in existing_tables:
        op.create_table(
            "security_metric_definitions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("category", sa.String(length=64), nullable=False, index=True),
            sa.Column("formula", sa.Text(), nullable=False, server_default=""),
            sa.Column("unit", sa.String(length=32), nullable=False, server_default="count"),
            sa.Column("direction", sa.String(length=32), nullable=False, server_default="LOWER_IS_BETTER"),
            sa.Column("aggregation_method", sa.String(length=64), nullable=False, server_default="SUM"),
            sa.Column("minimum_data_requirements_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("freshness_requirement_hours", sa.Integer(), nullable=False, server_default="24"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 3. security_metric_observations
    if "security_metric_observations" not in existing_tables:
        op.create_table(
            "security_metric_observations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("project_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("metric_id", sa.String(length=36), sa.ForeignKey("security_metric_definitions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("metric_name", sa.String(length=255), nullable=False, index=True),
            sa.Column("value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("scope_type", sa.String(length=64), nullable=False, server_default="PROJECT"),
            sa.Column("scope_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("source", sa.String(length=100), nullable=False, server_default="SCAN"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("freshness_hours", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 4. security_outcome_contributions
    if "security_outcome_contributions" not in existing_tables:
        op.create_table(
            "security_outcome_contributions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("outcome_id", sa.String(length=36), sa.ForeignKey("security_outcomes.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("contributor_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("contributor_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("attribution_level", sa.String(length=32), nullable=False, index=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("contribution_details_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 5. security_assurance_claims
    if "security_assurance_claims" not in existing_tables:
        op.create_table(
            "security_assurance_claims",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("project_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("scope", sa.String(length=255), nullable=False),
            sa.Column("statement", sa.Text(), nullable=False),
            sa.Column("claim_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="DRAFT", index=True),
            sa.Column("assurance_level", sa.String(length=32), nullable=False, server_default="LEVEL_1", index=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("validation_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("outcome_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("freshness_hours", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("last_validated_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 6. security_assurance_reviews
    if "security_assurance_reviews" not in existing_tables:
        op.create_table(
            "security_assurance_reviews",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("claim_id", sa.String(length=36), sa.ForeignKey("security_assurance_claims.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("reviewer_id", sa.String(length=64), nullable=False),
            sa.Column("action", sa.String(length=32), nullable=False),
            sa.Column("decision", sa.String(length=64), nullable=False),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 7. security_assurance_policies
    if "security_assurance_policies" not in existing_tables:
        op.create_table(
            "security_assurance_policies",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("scope_type", sa.String(length=32), nullable=False, server_default="ORGANIZATION"),
            sa.Column("scope_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("policy_rules_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 8. security_assurance_expirations
    if "security_assurance_expirations" not in existing_tables:
        op.create_table(
            "security_assurance_expirations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("claim_id", sa.String(length=36), sa.ForeignKey("security_assurance_claims.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("reason", sa.String(length=64), nullable=False),
            sa.Column("details", sa.Text(), nullable=False, server_default=""),
            sa.Column("expired_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 9. security_assurance_snapshots
    if "security_assurance_snapshots" not in existing_tables:
        op.create_table(
            "security_assurance_snapshots",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("project_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("posture_summary_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("claims_summary_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("outcomes_summary_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 10. security_outcome_evaluations
    if "security_outcome_evaluations" not in existing_tables:
        op.create_table(
            "security_outcome_evaluations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("outcome_id", sa.String(length=36), sa.ForeignKey("security_outcomes.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("previous_status", sa.String(length=32), nullable=False),
            sa.Column("new_status", sa.String(length=32), nullable=False),
            sa.Column("measured_delta", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("evidence_score", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    tables = set(insp.get_table_names())

    for tbl in [
        "security_outcome_evaluations",
        "security_assurance_snapshots",
        "security_assurance_expirations",
        "security_assurance_policies",
        "security_assurance_reviews",
        "security_assurance_claims",
        "security_outcome_contributions",
        "security_metric_observations",
        "security_metric_definitions",
        "security_outcomes",
    ]:
        if tbl in tables:
            op.drop_table(tbl)
