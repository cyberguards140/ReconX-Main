"""phase_13_continuous_security_validation

Revision ID: a1b2c3d4e5f6
Revises: f2a3b4c5d6e7
Create Date: 2026-09-06 23:30:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "f2a3b4c5d6e7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    # 1. Create security_controls table
    if "security_controls" not in tables:
        op.create_table(
            "security_controls",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("control_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("category", sa.String(length=64), nullable=False, server_default="CONFIGURATION", index=True),
            sa.Column("objective", sa.Text(), nullable=False, server_default=""),
            sa.Column("expected_behavior", sa.Text(), nullable=False, server_default=""),
            sa.Column("validation_level", sa.String(length=32), nullable=False, server_default="STANDARD", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("criticality", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("scope", sa.String(length=255), nullable=False, server_default="*"),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 2. Create control_expectations table
    if "control_expectations" not in tables:
        op.create_table(
            "control_expectations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("control_id", sa.String(length=36), sa.ForeignKey("security_controls.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("expectation_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("target_type", sa.String(length=50), nullable=False, server_default="ENDPOINT", index=True),
            sa.Column("target_reference", sa.String(length=1024), nullable=False, server_default="*", index=True),
            sa.Column("expected_behavior", sa.Text(), nullable=False, server_default=""),
            sa.Column("evaluation_logic", sa.String(length=64), nullable=False, server_default="EQUALS"),
            sa.Column("evidence_requirements_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence_threshold", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 3. Create validation_objectives table
    if "validation_objectives" not in tables:
        op.create_table(
            "validation_objectives",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("objective_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("category", sa.String(length=64), nullable=False, server_default="ACCESS_CONTROL", index=True),
            sa.Column("risk_level", sa.String(length=20), nullable=False, server_default="LOW", index=True),
            sa.Column("required_authorization", sa.String(length=50), nullable=False, server_default="OPERATOR"),
            sa.Column("supported_profiles_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("validation_methods_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 4. Create validation_plans table
    if "validation_plans" not in tables:
        op.create_table(
            "validation_plans",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("plan_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("objective_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("control_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("scope_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("configuration_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("authorization_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("profile", sa.String(length=32), nullable=False, server_default="OBSERVE", index=True),
            sa.Column("priority", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="DRAFT", index=True),
            sa.Column("approval_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("created_by", sa.String(length=64), nullable=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 5. Create validation_scenarios table
    if "validation_scenarios" not in tables:
        op.create_table(
            "validation_scenarios",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("scenario_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("objective", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("category", sa.String(length=64), nullable=False, server_default="AUTHENTICATION", index=True),
            sa.Column("prerequisites_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("actions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("expected_observations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evidence_requirements_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("safety_constraints_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("cleanup_requirements_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("timeout", sa.Integer(), nullable=False, server_default="30"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 6. Create validation_evidence_records table
    if "validation_evidence_records" not in tables:
        op.create_table(
            "validation_evidence_records",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("validation_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("control_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("evidence_type", sa.String(length=50), nullable=False, server_default="HTTP_RESPONSE", index=True),
            sa.Column("source", sa.String(length=255), nullable=False),
            sa.Column("observation_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("expected_result", sa.Text(), nullable=False, server_default=""),
            sa.Column("actual_result", sa.Text(), nullable=False, server_default=""),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.9"),
            sa.Column("integrity_hash", sa.String(length=64), nullable=False, index=True),
            sa.Column("limitations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 7. Create validation_results table
    if "validation_results" not in tables:
        op.create_table(
            "validation_results",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("plan_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("validation_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("control_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("objective_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("target", sa.String(length=1024), nullable=False, index=True),
            sa.Column("expected", sa.Text(), nullable=False, server_default=""),
            sa.Column("observed", sa.Text(), nullable=False, server_default=""),
            sa.Column("result", sa.String(length=32), nullable=False, server_default="INCONCLUSIVE", index=True),
            sa.Column("evaluation_type", sa.String(length=32), nullable=False, server_default="OBSERVATION", index=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("limitations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("executed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 8. Create control_gaps table
    if "control_gaps" not in tables:
        op.create_table(
            "control_gaps",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("gap_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("control_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("validation_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("issue_id", sa.String(length=36), sa.ForeignKey("security_issues.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("target", sa.String(length=1024), nullable=False, index=True),
            sa.Column("title", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("severity", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 9. Create detection_rules table
    if "detection_rules" not in tables:
        op.create_table(
            "detection_rules",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("rule_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("category", sa.String(length=64), nullable=False, server_default="NETWORK", index=True),
            sa.Column("expected_signal", sa.Text(), nullable=False, server_default=""),
            sa.Column("severity", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("source", sa.String(length=100), nullable=False, server_default="SIEM", index=True),
            sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true(), index=True),
            sa.Column("conditions_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )

    # 10. Create detection_coverage table
    if "detection_coverage" not in tables:
        op.create_table(
            "detection_coverage",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("coverage_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("control_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("detection_rule_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("target", sa.String(length=1024), nullable=False, index=True),
            sa.Column("expected_signal", sa.Text(), nullable=False, server_default=""),
            sa.Column("observed_signal", sa.Text(), nullable=False, server_default=""),
            sa.Column("coverage_status", sa.String(length=32), nullable=False, server_default="UNKNOWN", index=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("assessed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    for table in [
        "detection_coverage",
        "detection_rules",
        "control_gaps",
        "validation_results",
        "validation_evidence_records",
        "validation_scenarios",
        "validation_plans",
        "validation_objectives",
        "control_expectations",
        "security_controls",
    ]:
        if table in tables:
            op.drop_table(table)
