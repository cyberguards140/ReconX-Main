"""phase_28_execution_control_plane

Revision ID: h5b6c7d8e9f0
Revises: g4a5b6c7d8e9
Create Date: 2026-09-12 11:15:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "h5b6c7d8e9f0"
down_revision: str | None = "g4a5b6c7d8e9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. execution_workloads
    if "execution_workloads" not in existing_tables:
        op.create_table(
            "execution_workloads",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("campaign_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("agent_session_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("workload_type", sa.String(length=64), nullable=False, server_default="SCAN", index=True),
            sa.Column("source", sa.String(length=128), nullable=False, server_default="manual"),
            sa.Column("priority", sa.String(length=32), nullable=False, server_default="NORMAL", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="CREATED", index=True),
            sa.Column("resource_class", sa.String(length=32), nullable=False, server_default="STANDARD", index=True),
            sa.Column("idempotency_key", sa.String(length=128), nullable=True, index=True),
            sa.Column("scope_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("authorization_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("policy_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("resource_budget_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("configuration_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("checkpoint_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("fencing_token", sa.Integer(), nullable=False, server_default="0", index=True),
            sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="3"),
            sa.Column("current_attempt", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=False, server_default=""),
            sa.Column("result_summary_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("assigned_worker_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 2. execution_attempts
    if "execution_attempts" not in existing_tables:
        op.create_table(
            "execution_attempts",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("workload_id", sa.String(length=36), sa.ForeignKey("execution_workloads.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("worker_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("attempt_number", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("fencing_token", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="RUNNING", index=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("failure_reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("resource_usage_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("worker_version", sa.String(length=50), nullable=False, server_default="0.1.0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 3. execution_workers
    if "execution_workers" not in existing_tables:
        op.create_table(
            "execution_workers",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("worker_id", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("hostname", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("process_id", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("version", sa.String(length=50), nullable=False, server_default="0.1.0"),
            sa.Column("worker_type", sa.String(length=64), nullable=False, server_default="STANDARD"),
            sa.Column("capabilities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="STARTING", index=True),
            sa.Column("health", sa.String(length=32), nullable=False, server_default="HEALTHY", index=True),
            sa.Column("cpu_capacity", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("memory_capacity", sa.Float(), nullable=False, server_default="1024.0"),
            sa.Column("active_workloads", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("last_heartbeat", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP"), index=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("resource_usage_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("auth_token_hash", sa.String(length=128), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 4. execution_leases
    if "execution_leases" not in existing_tables:
        op.create_table(
            "execution_leases",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("workload_id", sa.String(length=36), sa.ForeignKey("execution_workloads.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("worker_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("lease_id", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("fencing_token", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("lease_started", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("lease_expiry", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("attempt", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 5. execution_checkpoints
    if "execution_checkpoints" not in existing_tables:
        op.create_table(
            "execution_checkpoints",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("workload_id", sa.String(length=36), sa.ForeignKey("execution_workloads.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("attempt_number", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("stage", sa.String(length=64), nullable=False, server_default="EXECUTION"),
            sa.Column("step_index", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("state_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("evidence_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("resource_usage_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("checkpointed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 6. execution_dependencies
    if "execution_dependencies" not in existing_tables:
        op.create_table(
            "execution_dependencies",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("parent_workload_id", sa.String(length=36), sa.ForeignKey("execution_workloads.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("child_workload_id", sa.String(length=36), sa.ForeignKey("execution_workloads.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("dependency_type", sa.String(length=64), nullable=False, server_default="COMPLETION"),
            sa.Column("on_failure_action", sa.String(length=32), nullable=False, server_default="BLOCK", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 7. execution_schedules
    if "execution_schedules" not in existing_tables:
        op.create_table(
            "execution_schedules",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("name", sa.String(length=128), nullable=False, index=True),
            sa.Column("cron_expression", sa.String(length=64), nullable=False, server_default="0 0 * * *"),
            sa.Column("workload_type", sa.String(length=64), nullable=False, server_default="SCAN"),
            sa.Column("priority", sa.String(length=32), nullable=False, server_default="NORMAL"),
            sa.Column("resource_class", sa.String(length=32), nullable=False, server_default="STANDARD"),
            sa.Column("payload_template_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1", index=True),
            sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("next_run_at", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("consecutive_failures", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 8. execution_quotas
    if "execution_quotas" not in existing_tables:
        op.create_table(
            "execution_quotas",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("max_concurrent_workloads", sa.Integer(), nullable=False, server_default="10"),
            sa.Column("max_requests_per_minute", sa.Integer(), nullable=False, server_default="600"),
            sa.Column("max_cpu_cores", sa.Float(), nullable=False, server_default="4.0"),
            sa.Column("max_memory_mb", sa.Float(), nullable=False, server_default="4096.0"),
            sa.Column("max_runtime_minutes", sa.Integer(), nullable=False, server_default="60"),
            sa.Column("current_concurrent", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("current_requests_this_minute", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 9. execution_dead_letters
    if "execution_dead_letters" not in existing_tables:
        op.create_table(
            "execution_dead_letters",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("workload_id", sa.String(length=36), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("workload_type", sa.String(length=64), nullable=False, server_default="SCAN", index=True),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("error_type", sa.String(length=64), nullable=False, server_default="TRANSIENT", index=True),
            sa.Column("last_error", sa.Text(), nullable=False, server_default=""),
            sa.Column("payload_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("worker_id", sa.String(length=64), nullable=True),
            sa.Column("retry_history_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="DEAD", index=True),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 10. execution_state_transitions
    if "execution_state_transitions" not in existing_tables:
        op.create_table(
            "execution_state_transitions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("workload_id", sa.String(length=36), sa.ForeignKey("execution_workloads.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("previous_state", sa.String(length=32), nullable=False, index=True),
            sa.Column("new_state", sa.String(length=32), nullable=False, index=True),
            sa.Column("actor", sa.String(length=128), nullable=False, server_default="system"),
            sa.Column("reason", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("correlation_id", sa.String(length=64), nullable=False, server_default="", index=True),
            sa.Column("transitioned_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP"), index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )


def downgrade() -> None:
    op.drop_table("execution_state_transitions")
    op.drop_table("execution_dead_letters")
    op.drop_table("execution_quotas")
    op.drop_table("execution_schedules")
    op.drop_table("execution_dependencies")
    op.drop_table("execution_checkpoints")
    op.drop_table("execution_leases")
    op.drop_table("execution_workers")
    op.drop_table("execution_attempts")
    op.drop_table("execution_workloads")
