"""phase_32_continuous_operations

Revision ID: l9f0a1b2c3d4
Revises: k8e9f0a1b2c3
Create Date: 2026-09-12 13:15:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "l9f0a1b2c3d4"
down_revision: str | None = "k8e9f0a1b2c3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_operations
    if "security_operations" not in existing_tables:
        op.create_table(
            "security_operations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("operation_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("operation_type", sa.String(length=32), nullable=False, index=True),
            sa.Column("subject_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("subject_id", sa.String(length=128), nullable=False, index=True),
            sa.Column("priority", sa.String(length=16), nullable=False, server_default="P2", index=True),
            sa.Column("risk_reference", sa.String(length=128), nullable=True, index=True),
            sa.Column("decision_reference", sa.String(length=128), nullable=True, index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="REQUESTED", index=True),
            sa.Column("automation_level", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("objective", sa.Text(), nullable=False),
            sa.Column("scope_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("authorization_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("policy_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("requested_by", sa.String(length=128), nullable=False, server_default="system", index=True),
            sa.Column("approved_by", sa.String(length=128), nullable=True, index=True),
            sa.Column("conclusion", sa.String(length=32), nullable=False, server_default="INCONCLUSIVE", index=True),
            sa.Column("conclusion_rationale", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        )

    # 2. operation_plans
    if "operation_plans" not in existing_tables:
        op.create_table(
            "operation_plans",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("operation_id", sa.String(length=36), sa.ForeignKey("security_operations.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("plan_revision", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("workflow_template_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("plan_explanation", sa.Text(), nullable=False, server_default=""),
            sa.Column("steps_dag_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("prerequisites_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("required_approvals_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("estimated_resources_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 3. operation_actions
    if "operation_actions" not in existing_tables:
        op.create_table(
            "operation_actions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("operation_id", sa.String(length=36), sa.ForeignKey("security_operations.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("action_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("action_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("side_effect_level", sa.String(length=32), nullable=False, server_default="READ_ONLY", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING", index=True),
            sa.Column("idempotency_key", sa.String(length=128), unique=True, nullable=False, index=True),
            sa.Column("execution_attempt", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("target", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("input_payload_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("output_payload_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("evidence_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("error_details", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        )

    # 4. operation_checkpoints
    if "operation_checkpoints" not in existing_tables:
        op.create_table(
            "operation_checkpoints",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("operation_id", sa.String(length=36), sa.ForeignKey("security_operations.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("checkpoint_seq", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("operation_state", sa.String(length=32), nullable=False, index=True),
            sa.Column("completed_action_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("pending_action_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evidence_references_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("resource_usage_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("policy_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("approval_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 5. operation_blockers
    if "operation_blockers" not in existing_tables:
        op.create_table(
            "operation_blockers",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("operation_id", sa.String(length=36), sa.ForeignKey("security_operations.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("blocker_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("required_resolution", sa.Text(), nullable=False, server_default=""),
            sa.Column("is_resolved", sa.Boolean(), nullable=False, server_default=sa.text("false"), index=True),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("resolved_by", sa.String(length=128), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 6. remediation_packages
    if "remediation_packages" not in existing_tables:
        op.create_table(
            "remediation_packages",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("issue_id", sa.String(length=128), nullable=False, index=True),
            sa.Column("title", sa.String(length=255), nullable=False, index=True),
            sa.Column("root_cause_hypothesis", sa.Text(), nullable=False, server_default=""),
            sa.Column("recommended_fix", sa.Text(), nullable=False, server_default=""),
            sa.Column("affected_assets_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("validation_criteria_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("rollback_considerations", sa.Text(), nullable=False, server_default=""),
            sa.Column("developer_status", sa.String(length=32), nullable=False, server_default="OPEN", index=True),
            sa.Column("horizon_validation_status", sa.String(length=32), nullable=False, server_default="UNVERIFIED", index=True),
            sa.Column("retest_operation_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("is_regression", sa.Boolean(), nullable=False, server_default=sa.text("false"), index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 7. operation_evidence_bundles
    if "operation_evidence_bundles" not in existing_tables:
        op.create_table(
            "operation_evidence_bundles",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("operation_id", sa.String(length=36), sa.ForeignKey("security_operations.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("bundle_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("objective", sa.Text(), nullable=False, server_default=""),
            sa.Column("scope_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("authorization_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("actions_summary_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("observations_summary_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("validation_results_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("conclusion", sa.String(length=32), nullable=False, server_default="INCONCLUSIVE", index=True),
            sa.Column("limitations", sa.Text(), nullable=False, server_default=""),
            sa.Column("integrity_hash_sha256", sa.String(length=64), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    op.drop_table("operation_evidence_bundles")
    op.drop_table("remediation_packages")
    op.drop_table("operation_blockers")
    op.drop_table("operation_checkpoints")
    op.drop_table("operation_actions")
    op.drop_table("operation_plans")
    op.drop_table("security_operations")
