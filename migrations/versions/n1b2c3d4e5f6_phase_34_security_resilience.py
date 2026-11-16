"""phase_34_security_resilience

Revision ID: n1b2c3d4e5f6
Revises: m0a1b2c3d4e5
Create Date: 2026-09-12 14:05:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "n1b2c3d4e5f6"
down_revision: str | None = "m0a1b2c3d4e5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_resilience_profiles
    if "security_resilience_profiles" not in existing_tables:
        op.create_table(
            "security_resilience_profiles",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("resilience_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("scope", sa.String(length=255), nullable=False, server_default="*"),
            sa.Column("criticality", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("resilience_level", sa.String(length=32), nullable=False, server_default="UNKNOWN", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("owner_id", sa.String(length=128), nullable=True),
            sa.Column("domain_scores_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("configuration_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 2. security_resilience_scenarios
    if "security_resilience_scenarios" not in existing_tables:
        op.create_table(
            "security_resilience_scenarios",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("scenario_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("profile_id", sa.String(length=36), sa.ForeignKey("security_resilience_profiles.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("scenario_type", sa.String(length=64), nullable=False, server_default="SECURITY_CONTROL_FAILURE", index=True),
            sa.Column("mode", sa.String(length=32), nullable=False, server_default="SIMULATION", index=True),
            sa.Column("risk_level", sa.String(length=20), nullable=False, server_default="LOW", index=True),
            sa.Column("scope", sa.String(length=255), nullable=False, server_default="*"),
            sa.Column("authorization_status", sa.String(length=32), nullable=False, server_default="AUTHORIZED", index=True),
            sa.Column("policy_rules_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("expected_side_effects", sa.Text(), nullable=False, server_default=""),
            sa.Column("preconditions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("actions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("stop_conditions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("recovery_steps_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("validation_requirements_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("cleanup_plan_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="READY", index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 3. security_resilience_assessments
    if "security_resilience_assessments" not in existing_tables:
        op.create_table(
            "security_resilience_assessments",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("assessment_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("profile_id", sa.String(length=36), sa.ForeignKey("security_resilience_profiles.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("scenario_id", sa.String(length=36), sa.ForeignKey("security_resilience_scenarios.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("scope", sa.String(length=255), nullable=False, server_default="*"),
            sa.Column("objective", sa.String(length=64), nullable=False, server_default="VALIDATE_RECOVERY", index=True),
            sa.Column("mode", sa.String(length=32), nullable=False, server_default="SIMULATION", index=True),
            sa.Column("baseline_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("failure_observations_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("recovery_observations_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("impact_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("recovery_time_seconds", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("recovery_state", sa.String(length=32), nullable=False, server_default="NOT_STARTED", index=True),
            sa.Column("integrity_status", sa.String(length=32), nullable=False, server_default="INTACT", index=True),
            sa.Column("validation_results_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("scorecard_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("resilience_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("maturity_level", sa.String(length=32), nullable=False, server_default="UNKNOWN", index=True),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("limitations", sa.Text(), nullable=False, server_default=""),
            sa.Column("conclusion", sa.String(length=32), nullable=False, server_default="INCONCLUSIVE", index=True),
            sa.Column("assessed_by", sa.String(length=128), nullable=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 4. security_recovery_objectives
    if "security_recovery_objectives" not in existing_tables:
        op.create_table(
            "security_recovery_objectives",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("objective_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("profile_id", sa.String(length=36), sa.ForeignKey("security_resilience_profiles.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("rto_seconds", sa.Float(), nullable=False, server_default="1800.0"),
            sa.Column("rpo_seconds", sa.Float(), nullable=False, server_default="900.0"),
            sa.Column("mttd_seconds", sa.Float(), nullable=False, server_default="300.0"),
            sa.Column("mtta_seconds", sa.Float(), nullable=False, server_default="600.0"),
            sa.Column("mttr_seconds", sa.Float(), nullable=False, server_default="1800.0"),
            sa.Column("mtrv_seconds", sa.Float(), nullable=False, server_default="900.0"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1", index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 5. security_recovery_targets
    if "security_recovery_targets" not in existing_tables:
        op.create_table(
            "security_recovery_targets",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("target_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("profile_id", sa.String(length=36), sa.ForeignKey("security_resilience_profiles.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("asset_id", sa.String(length=128), nullable=True, index=True),
            sa.Column("service_name", sa.String(length=128), nullable=False, index=True),
            sa.Column("control_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("target_state", sa.String(length=64), nullable=False, server_default="RESTORED_SECURE", index=True),
            sa.Column("target_time_seconds", sa.Float(), nullable=False, server_default="1800.0"),
            sa.Column("validation_requirements_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("owner_id", sa.String(length=128), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 6. security_resilience_gaps
    if "security_resilience_gaps" not in existing_tables:
        op.create_table(
            "security_resilience_gaps",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("gap_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("profile_id", sa.String(length=36), sa.ForeignKey("security_resilience_profiles.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("title", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("gap_type", sa.String(length=64), nullable=False, server_default="NO_RECOVERY_PATH", index=True),
            sa.Column("severity", sa.String(length=20), nullable=False, server_default="HIGH", index=True),
            sa.Column("affected_entities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("recommended_action", sa.String(length=64), nullable=False, server_default="ADD_REDUNDANCY", index=True),
            sa.Column("portfolio_priority", sa.String(length=16), nullable=False, server_default="NEXT", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN", index=True),
            sa.Column("response_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 7. security_single_points_of_failure
    if "security_single_points_of_failure" not in existing_tables:
        op.create_table(
            "security_single_points_of_failure",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("spof_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("profile_id", sa.String(length=36), sa.ForeignKey("security_resilience_profiles.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("entity_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("entity_id", sa.String(length=128), nullable=False, index=True),
            sa.Column("dependency_name", sa.String(length=255), nullable=False, index=True),
            sa.Column("criticality", sa.String(length=20), nullable=False, server_default="HIGH", index=True),
            sa.Column("failure_impact", sa.Text(), nullable=False, server_default=""),
            sa.Column("recovery_path", sa.Text(), nullable=False, server_default=""),
            sa.Column("redundancy_status", sa.String(length=32), nullable=False, server_default="NONE", index=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("evidence_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 8. security_control_resilience
    if "security_control_resilience" not in existing_tables:
        op.create_table(
            "security_control_resilience",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("control_resilience_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("control_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("profile_id", sa.String(length=36), sa.ForeignKey("security_resilience_profiles.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("normal_state", sa.String(length=64), nullable=False, server_default="ENFORCING"),
            sa.Column("failure_mode", sa.String(length=64), nullable=False, server_default="FAIL_OPEN"),
            sa.Column("detection_mechanism", sa.String(length=255), nullable=False, server_default="HEALTH_CHECK"),
            sa.Column("fallback_mechanism", sa.String(length=255), nullable=False, server_default="NONE"),
            sa.Column("recovery_mechanism", sa.String(length=255), nullable=False, server_default="RESTART"),
            sa.Column("survivability_classification", sa.String(length=32), nullable=False, server_default="UNKNOWN", index=True),
            sa.Column("defense_in_depth_depth", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("is_single_line_of_defense", sa.Boolean(), nullable=False, server_default="1", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )


def downgrade() -> None:
    op.drop_table("security_control_resilience")
    op.drop_table("security_single_points_of_failure")
    op.drop_table("security_resilience_gaps")
    op.drop_table("security_recovery_targets")
    op.drop_table("security_recovery_objectives")
    op.drop_table("security_resilience_assessments")
    op.drop_table("security_resilience_scenarios")
    op.drop_table("security_resilience_profiles")
