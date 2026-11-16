"""phase_42_security_mission_control

Revision ID: v9d0e1f2a3b4
Revises: u8c9d0e1f2a3
Create Date: 2026-09-12 23:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "v9d0e1f2a3b4"
down_revision: str | None = "u8c9d0e1f2a3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_missions
    if "security_missions" not in existing_tables:
        op.create_table(
            "security_missions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("mission_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("program_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("objective", sa.Text(), nullable=False),
            sa.Column("mission_type", sa.String(length=64), nullable=False, server_default="SECURITY_ASSESSMENT", index=True),
            sa.Column("scope_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("criticality", sa.String(length=32), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("decision_reference", sa.String(length=64), nullable=True, index=True),
            sa.Column("strategy_reference", sa.String(length=64), nullable=True, index=True),
            sa.Column("coordination_reference", sa.String(length=64), nullable=True, index=True),
            sa.Column("campaign_reference", sa.String(length=64), nullable=True, index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="DRAFT", index=True),
            sa.Column("success_criteria_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("failure_criteria_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("baseline_state_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("target_state_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("owner", sa.String(length=128), nullable=False, server_default="system"),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 2. security_mission_objectives
    if "security_mission_objectives" not in existing_tables:
        op.create_table(
            "security_mission_objectives",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("objective_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("mission_id", sa.String(length=64), sa.ForeignKey("security_missions.mission_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("parent_objective_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("success_criteria_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="NOT_STARTED", index=True),
            sa.Column("priority", sa.Integer(), nullable=False, server_default="50"),
            sa.Column("dependencies_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("coverage_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 3. security_mission_outcomes
    if "security_mission_outcomes" not in existing_tables:
        op.create_table(
            "security_mission_outcomes",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("outcome_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("mission_id", sa.String(length=64), sa.ForeignKey("security_missions.mission_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="INCONCLUSIVE", index=True),
            sa.Column("expected_result", sa.Text(), nullable=False, server_default=""),
            sa.Column("actual_result", sa.Text(), nullable=False, server_default=""),
            sa.Column("evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("limitations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("coverage_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("data_quality", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("security_impact", sa.Text(), nullable=False, server_default=""),
            sa.Column("lessons_learned", sa.Text(), nullable=False, server_default=""),
            sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 4. security_mission_unknowns
    if "security_mission_unknowns" not in existing_tables:
        op.create_table(
            "security_mission_unknowns",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("unknown_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("mission_id", sa.String(length=64), sa.ForeignKey("security_missions.mission_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("unknown_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("impact", sa.String(length=32), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("affected_scope", sa.String(length=255), nullable=False, server_default="*"),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("evidence_needed", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 5. security_mission_contradictions
    if "security_mission_contradictions" not in existing_tables:
        op.create_table(
            "security_mission_contradictions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("contradiction_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("mission_id", sa.String(length=64), sa.ForeignKey("security_missions.mission_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("claim", sa.Text(), nullable=False),
            sa.Column("supporting_evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("contradicting_evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("source", sa.String(length=128), nullable=False, server_default="SYSTEM"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN", index=True),
            sa.Column("resolution_notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("resolved_by", sa.String(length=128), nullable=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 6. security_mission_metrics
    if "security_mission_metrics" not in existing_tables:
        op.create_table(
            "security_mission_metrics",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("metric_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("mission_id", sa.String(length=64), sa.ForeignKey("security_missions.mission_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("task_progress", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("objective_progress", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("coverage_progress", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("evidence_progress", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("validation_progress", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("remediation_progress", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("assurance_progress", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("health_status", sa.String(length=32), nullable=False, server_default="HEALTHY", index=True),
            sa.Column("health_dimensions_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("operational_vs_security_discrepancy", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("blind_spots_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("bottlenecks_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("drift_indicators_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 7. security_mission_reviews
    if "security_mission_reviews" not in existing_tables:
        op.create_table(
            "security_mission_reviews",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("review_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("mission_id", sa.String(length=64), sa.ForeignKey("security_missions.mission_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("reviewer", sa.String(length=128), nullable=False),
            sa.Column("review_type", sa.String(length=32), nullable=False, index=True),
            sa.Column("comments", sa.Text(), nullable=False),
            sa.Column("decision", sa.String(length=32), nullable=False, server_default="ACKNOWLEDGED", index=True),
            sa.Column("action_items_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    op.drop_table("security_mission_reviews")
    op.drop_table("security_mission_metrics")
    op.drop_table("security_mission_contradictions")
    op.drop_table("security_mission_unknowns")
    op.drop_table("security_mission_outcomes")
    op.drop_table("security_mission_objectives")
    op.drop_table("security_missions")
