"""Stage 400.7 provenance, scan audit trail, and snapshot migrations

Revision ID: p400_07
Revises: 100a1b2c3d4e5
Create Date: 2026-11-15 11:15:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.engine.reflection import Inspector


# revision identifiers, used by Alembic.
revision: str = "p400_07"
down_revision: Union[str, Sequence[str], None] = "100a1b2c3d4e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = Inspector.from_engine(conn)
    existing_tables = set(inspector.get_table_names())

    # 1. Ensure details column exists in sessions and audit_logs
    if "sessions" in existing_tables:
        existing_cols = {c["name"] for c in inspector.get_columns("sessions")}
        if "details" not in existing_cols:
            op.add_column("sessions", sa.Column("details", sa.Text(), nullable=True))

    if "audit_logs" in existing_tables:
        existing_cols = {c["name"] for c in inspector.get_columns("audit_logs")}
        if "details" not in existing_cols:
            op.add_column("audit_logs", sa.Column("details", sa.Text(), nullable=True))

    # 2. scan_configuration_snapshots
    if "scan_configuration_snapshots" not in existing_tables:
        op.create_table(
            "scan_configuration_snapshots",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("scan_id", sa.String(), nullable=False),
            sa.Column("schema_version", sa.String(length=20), nullable=False, server_default="1.0.0"),
            sa.Column("fingerprint_sha256", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=255), nullable=False),
            sa.Column("target_scope_json", sa.Text(), nullable=False),
            sa.Column("tools_inventory_json", sa.Text(), nullable=False),
            sa.Column("tool_versions_json", sa.Text(), nullable=False),
            sa.Column("nuclei_metadata_json", sa.Text(), nullable=False),
            sa.Column("wordlist_metadata_json", sa.Text(), nullable=False),
            sa.Column("limits_and_concurrency_json", sa.Text(), nullable=False),
            sa.Column("validation_reporting_json", sa.Text(), nullable=False),
            sa.Column("effective_settings_json", sa.Text(), nullable=False),
            sa.Column("is_immutable", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("created_by", sa.String(length=100), nullable=False, server_default="operator"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.ForeignKeyConstraint(["scan_id"], ["scans.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_scan_config_snapshots_scan_id",
            "scan_configuration_snapshots",
            ["scan_id"],
            unique=True,
        )
        op.create_index(
            "ix_scan_config_snapshots_fp",
            "scan_configuration_snapshots",
            ["fingerprint_sha256"],
            unique=False,
        )

    # 3. job_execution_provenance
    if "job_execution_provenance" not in existing_tables:
        op.create_table(
            "job_execution_provenance",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("job_id", sa.String(), nullable=False),
            sa.Column("scan_id", sa.String(), nullable=False),
            sa.Column("tool_id", sa.String(length=100), nullable=False),
            sa.Column("tool_version", sa.String(length=50), nullable=True),
            sa.Column("execution_mode", sa.String(length=50), nullable=False, server_default="native"),
            sa.Column("config_fingerprint", sa.String(length=64), nullable=True),
            sa.Column("command_executed", sa.Text(), nullable=True),
            sa.Column("started_at", sa.DateTime(), nullable=True),
            sa.Column("completed_at", sa.DateTime(), nullable=True),
            sa.Column("duration_seconds", sa.Float(), nullable=True),
            sa.Column("exit_status", sa.String(length=50), nullable=False, server_default="COMPLETED"),
            sa.Column("exit_code", sa.Integer(), nullable=True),
            sa.Column("failure_reason", sa.Text(), nullable=True),
            sa.Column("raw_output_path", sa.Text(), nullable=True),
            sa.Column("raw_output_sha256", sa.String(length=64), nullable=True),
            sa.Column("raw_output_bytes", sa.Integer(), nullable=True),
            sa.Column("is_truncated", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["scan_id"], ["scans.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_job_exec_provenance_job_id",
            "job_execution_provenance",
            ["job_id"],
            unique=True,
        )
        op.create_index(
            "ix_job_exec_provenance_scan_id",
            "job_execution_provenance",
            ["scan_id"],
            unique=False,
        )
        op.create_index(
            "ix_job_exec_provenance_tool_id",
            "job_execution_provenance",
            ["tool_id"],
            unique=False,
        )
        op.create_index(
            "ix_job_exec_provenance_fp",
            "job_execution_provenance",
            ["config_fingerprint"],
            unique=False,
        )

    # 4. scan_audit_trail
    if "scan_audit_trail" not in existing_tables:
        op.create_table(
            "scan_audit_trail",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("scan_id", sa.String(), nullable=False),
            sa.Column("event_type", sa.String(length=100), nullable=False),
            sa.Column("actor", sa.String(length=100), nullable=False, server_default="system"),
            sa.Column("target_object_id", sa.String(length=100), nullable=False),
            sa.Column("target_object_type", sa.String(length=50), nullable=False),
            sa.Column("action_details_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("event_hash", sa.String(length=64), nullable=False),
            sa.Column("previous_event_hash", sa.String(length=64), nullable=True),
            sa.Column("is_tamper_evident", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.ForeignKeyConstraint(["scan_id"], ["scans.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_scan_audit_trail_scan_id",
            "scan_audit_trail",
            ["scan_id"],
            unique=False,
        )
        op.create_index(
            "ix_scan_audit_trail_event_type",
            "scan_audit_trail",
            ["event_type"],
            unique=False,
        )
        op.create_index(
            "ix_scan_audit_trail_hash",
            "scan_audit_trail",
            ["event_hash"],
            unique=False,
        )

    # 5. Fix SQLite FK mismatch on validation_plans.plan_id and security_decisions.decision_id (D-003)
    if "validation_plans" in existing_tables:
        existing_indexes = {ix["name"] for ix in inspector.get_indexes("validation_plans")}
        if "uq_validation_plans_plan_id" not in existing_indexes:
            op.create_index("uq_validation_plans_plan_id", "validation_plans", ["plan_id"], unique=True)

    if "security_decisions" in existing_tables:
        existing_indexes = {ix["name"] for ix in inspector.get_indexes("security_decisions")}
        if "uq_security_decisions_decision_id" not in existing_indexes:
            op.create_index("uq_security_decisions_decision_id", "security_decisions", ["decision_id"], unique=True)


def downgrade() -> None:
    conn = op.get_bind()
    inspector = Inspector.from_engine(conn)
    existing_tables = set(inspector.get_table_names())
    if "security_decisions" in existing_tables:
        existing_indexes = {ix["name"] for ix in inspector.get_indexes("security_decisions")}
        if "uq_security_decisions_decision_id" in existing_indexes:
            op.drop_index("uq_security_decisions_decision_id", table_name="security_decisions")
    if "validation_plans" in existing_tables:
        existing_indexes = {ix["name"] for ix in inspector.get_indexes("validation_plans")}
        if "uq_validation_plans_plan_id" in existing_indexes:
            op.drop_index("uq_validation_plans_plan_id", table_name="validation_plans")

    op.drop_table("scan_audit_trail")
    op.drop_table("job_execution_provenance")
    op.drop_table("scan_configuration_snapshots")
