"""phase_33_security_response

Revision ID: m0a1b2c3d4e5
Revises: l9f0a1b2c3d4
Create Date: 2026-09-12 13:30:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "m0a1b2c3d4e5"
down_revision: str | None = "l9f0a1b2c3d4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_responses
    if "security_responses" not in existing_tables:
        op.create_table(
            "security_responses",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("response_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("title", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("response_type", sa.String(length=64), nullable=False, server_default="SECURITY_INCIDENT", index=True),
            sa.Column("severity", sa.String(length=16), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("priority", sa.String(length=16), nullable=False, server_default="P2", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="DETECTED", index=True),
            sa.Column("source_type", sa.String(length=64), nullable=False, server_default="MANUAL", index=True),
            sa.Column("source_reference", sa.String(length=128), nullable=True, index=True),
            sa.Column("case_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("primary_asset_id", sa.String(length=128), nullable=True, index=True),
            sa.Column("primary_finding_id", sa.String(length=128), nullable=True, index=True),
            sa.Column("primary_issue_id", sa.String(length=128), nullable=True, index=True),
            sa.Column("impact_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("exposure_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("response_objective", sa.String(length=64), nullable=False, server_default="UNDERSTAND_IMPACT"),
            sa.Column("risk_reference", sa.String(length=128), nullable=True, index=True),
            sa.Column("decision_reference", sa.String(length=128), nullable=True, index=True),
            sa.Column("scope_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("authorization_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("policy_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("owner_id", sa.String(length=128), nullable=True, index=True),
            sa.Column("coordinator_id", sa.String(length=128), nullable=True, index=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("evidence_completeness", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("data_classification", sa.String(length=32), nullable=False, server_default="CONFIDENTIAL", index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 2. security_response_clusters
    if "security_response_clusters" not in existing_tables:
        op.create_table(
            "security_response_clusters",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("response_id", sa.String(length=36), sa.ForeignKey("security_responses.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("cluster_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("entity_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("entity_id", sa.String(length=128), nullable=False, index=True),
            sa.Column("relationship", sa.String(length=64), nullable=False, server_default="RELATED_TO", index=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("evidence_reference", sa.String(length=128), nullable=True, index=True),
            sa.Column("provenance_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 3. security_response_impacts
    if "security_response_impacts" not in existing_tables:
        op.create_table(
            "security_response_impacts",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("response_id", sa.String(length=36), sa.ForeignKey("security_responses.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("impact_dimension", sa.String(length=64), nullable=False, index=True),
            sa.Column("impact_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("blast_radius_level", sa.String(length=32), nullable=False, server_default="DIRECT", index=True),
            sa.Column("affected_entities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evidence_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("source", sa.String(length=128), nullable=False, server_default="system", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 4. security_response_exposure
    if "security_response_exposure" not in existing_tables:
        op.create_table(
            "security_response_exposure",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("response_id", sa.String(length=36), sa.ForeignKey("security_responses.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("exposure_state", sa.String(length=32), nullable=False, server_default="EXPOSED", index=True),
            sa.Column("initial_exposure_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("current_exposure_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("remaining_exposure_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("exposure_reduction_pct", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("is_measurable", sa.Boolean(), nullable=False, server_default="1", index=True),
            sa.Column("attack_path_delta_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("affected_assets_delta_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 5. security_response_playbooks
    if "security_response_playbooks" not in existing_tables:
        op.create_table(
            "security_response_playbooks",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("playbook_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("response_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("trigger_conditions_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("stages_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("safety_level", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 6. security_response_playbook_runs
    if "security_response_playbook_runs" not in existing_tables:
        op.create_table(
            "security_response_playbook_runs",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("run_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("playbook_id", sa.String(length=36), sa.ForeignKey("security_response_playbooks.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("response_id", sa.String(length=36), sa.ForeignKey("security_responses.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("current_stage", sa.String(length=64), nullable=False, server_default="INIT", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="RUNNING", index=True),
            sa.Column("stage_results_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 7. security_response_escalations
    if "security_response_escalations" not in existing_tables:
        op.create_table(
            "security_response_escalations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("response_id", sa.String(length=36), sa.ForeignKey("security_responses.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("escalation_tier", sa.String(length=32), nullable=False, index=True),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("sla_breach_type", sa.String(length=64), nullable=True, index=True),
            sa.Column("triggered_by", sa.String(length=128), nullable=False, server_default="system", index=True),
            sa.Column("acknowledged_by", sa.String(length=128), nullable=True),
            sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="TRIGGERED", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 8. security_response_conflicts
    if "security_response_conflicts" not in existing_tables:
        op.create_table(
            "security_response_conflicts",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("response_id", sa.String(length=36), sa.ForeignKey("security_responses.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("conflict_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("external_system", sa.String(length=64), nullable=False, index=True),
            sa.Column("external_id", sa.String(length=128), nullable=False, server_default="", index=True),
            sa.Column("horizon_state", sa.String(length=64), nullable=False, server_default=""),
            sa.Column("external_state", sa.String(length=64), nullable=False, server_default=""),
            sa.Column("resolution_status", sa.String(length=32), nullable=False, server_default="UNRESOLVED", index=True),
            sa.Column("resolution_notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("resolved_by", sa.String(length=128), nullable=True),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    op.drop_table("security_response_conflicts")
    op.drop_table("security_response_escalations")
    op.drop_table("security_response_playbook_runs")
    op.drop_table("security_response_playbooks")
    op.drop_table("security_response_exposure")
    op.drop_table("security_response_impacts")
    op.drop_table("security_response_clusters")
    op.drop_table("security_responses")
