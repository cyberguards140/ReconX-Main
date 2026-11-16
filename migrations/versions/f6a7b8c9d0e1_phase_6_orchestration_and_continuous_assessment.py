"""phase_6_orchestration_and_continuous_assessment

Revision ID: f6a7b8c9d0e1
Revises: e5f6a7b8c9d0
Create Date: 2026-09-06 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f6a7b8c9d0e1"
down_revision: Union[str, Sequence[str], None] = "e5f6a7b8c9d0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    # 1. assessment_sessions
    if "assessment_sessions" not in tables:
        op.create_table(
            "assessment_sessions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("profile", sa.String(length=32), nullable=False, server_default="STANDARD"),
            sa.Column("trigger_type", sa.String(length=32), nullable=False, server_default="MANUAL"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="CREATED"),
            sa.Column("scope_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("configuration_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("duration_seconds", sa.Float(), nullable=True),
            sa.Column("tasks_created", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("tasks_completed", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("tasks_failed", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("findings_created", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("findings_updated", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("error", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_assessment_sessions_project_id", "assessment_sessions", ["project_id"])
        op.create_index("ix_assessment_sessions_status", "assessment_sessions", ["status"])
        op.create_index("ix_assessment_sessions_trigger_type", "assessment_sessions", ["trigger_type"])

    # 2. assessment_tasks
    if "assessment_tasks" not in tables:
        op.create_table(
            "assessment_tasks",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "assessment_id",
                sa.String(length=36),
                sa.ForeignKey("assessment_sessions.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("task_type", sa.String(length=32), nullable=False),
            sa.Column("priority", sa.Integer(), nullable=False, server_default="50"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING"),
            sa.Column("dependencies_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("resource_budget_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("input_data_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("result_data_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("error", sa.Text(), nullable=True),
            sa.Column("retries_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("max_retries", sa.Integer(), nullable=False, server_default="3"),
            sa.Column("worker_id", sa.String(length=64), nullable=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_assessment_tasks_project_id", "assessment_tasks", ["project_id"])
        op.create_index("ix_assessment_tasks_assessment_id", "assessment_tasks", ["assessment_id"])
        op.create_index("ix_assessment_tasks_task_type", "assessment_tasks", ["task_type"])
        op.create_index("ix_assessment_tasks_priority", "assessment_tasks", ["priority"])
        op.create_index("ix_assessment_tasks_status", "assessment_tasks", ["status"])

    # 3. workflow_definitions
    if "workflow_definitions" not in tables:
        op.create_table(
            "workflow_definitions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=True,
            ),
            sa.Column("name", sa.String(length=128), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("is_template", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("steps_dag_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("validation_hash", sa.String(length=64), nullable=False, server_default=""),
            sa.Column("created_by", sa.String(length=36), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_workflow_definitions_name", "workflow_definitions", ["name"])
        op.create_index("ix_workflow_definitions_project_id", "workflow_definitions", ["project_id"])

    # 4. workflow_runs
    if "workflow_runs" not in tables:
        op.create_table(
            "workflow_runs",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "workflow_id",
                sa.String(length=36),
                sa.ForeignKey("workflow_definitions.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "assessment_id",
                sa.String(length=36),
                sa.ForeignKey("assessment_sessions.id", ondelete="CASCADE"),
                nullable=True,
            ),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING"),
            sa.Column("current_step", sa.String(length=64), nullable=True),
            sa.Column("error", sa.Text(), nullable=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_workflow_runs_project_id", "workflow_runs", ["project_id"])
        op.create_index("ix_workflow_runs_workflow_id", "workflow_runs", ["workflow_id"])
        op.create_index("ix_workflow_runs_status", "workflow_runs", ["status"])

    # 5. workflow_steps
    if "workflow_steps" not in tables:
        op.create_table(
            "workflow_steps",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "workflow_run_id",
                sa.String(length=36),
                sa.ForeignKey("workflow_runs.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("step_name", sa.String(length=100), nullable=False),
            sa.Column("step_type", sa.String(length=50), nullable=False),
            sa.Column("dependencies_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING"),
            sa.Column("input_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("output_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("error", sa.Text(), nullable=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_workflow_steps_run_id", "workflow_steps", ["workflow_run_id"])
        op.create_index("ix_workflow_steps_status", "workflow_steps", ["status"])

    # 6. worker_heartbeats
    if "worker_heartbeats" not in tables:
        op.create_table(
            "worker_heartbeats",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("worker_id", sa.String(length=64), unique=True, nullable=False),
            sa.Column("hostname", sa.String(length=128), nullable=False, server_default="localhost"),
            sa.Column("current_task_id", sa.String(length=36), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE"),
            sa.Column("last_heartbeat", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_worker_heartbeats_worker_id", "worker_heartbeats", ["worker_id"])
        op.create_index("ix_worker_heartbeats_status", "worker_heartbeats", ["status"])

    # 7. security_snapshots
    if "security_snapshots" not in tables:
        op.create_table(
            "security_snapshots",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "assessment_id",
                sa.String(length=36),
                sa.ForeignKey("assessment_sessions.id", ondelete="CASCADE"),
                nullable=True,
            ),
            sa.Column("trigger", sa.String(length=64), nullable=False, server_default="MANUAL"),
            sa.Column("assets_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("endpoints_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("parameters_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("findings_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("attack_paths_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("snapshot_data_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("fingerprint", sa.String(length=64), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_security_snapshots_project_id", "security_snapshots", ["project_id"])
        op.create_index("ix_security_snapshots_fingerprint", "security_snapshots", ["fingerprint"])

    # 8. snapshot_diffs
    if "snapshot_diffs" not in tables:
        op.create_table(
            "snapshot_diffs",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "previous_snapshot_id",
                sa.String(length=36),
                sa.ForeignKey("security_snapshots.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "current_snapshot_id",
                sa.String(length=36),
                sa.ForeignKey("security_snapshots.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("added_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("removed_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("changed_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("unchanged_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("exposure_delta_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("significance", sa.String(length=32), nullable=False, server_default="LOW"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_snapshot_diffs_project_id", "snapshot_diffs", ["project_id"])

    # 9. change_events
    if "change_events" not in tables:
        op.create_table(
            "change_events",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("assessment_id", sa.String(length=36), nullable=True),
            sa.Column("entity_type", sa.String(length=32), nullable=False),
            sa.Column("entity_id", sa.String(length=64), nullable=False),
            sa.Column("change_type", sa.String(length=32), nullable=False),
            sa.Column("significance", sa.String(length=32), nullable=False, server_default="LOW"),
            sa.Column("old_val_json", sa.Text(), nullable=True),
            sa.Column("new_val_json", sa.Text(), nullable=True),
            sa.Column("processed", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_change_events_project_id", "change_events", ["project_id"])
        op.create_index("ix_change_events_entity_type", "change_events", ["entity_type"])
        op.create_index("ix_change_events_significance", "change_events", ["significance"])
        op.create_index("ix_change_events_processed", "change_events", ["processed"])

    # 10. notifications
    if "notifications" not in tables:
        op.create_table(
            "notifications",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("event_type", sa.String(length=64), nullable=False),
            sa.Column("severity", sa.String(length=20), nullable=False, server_default="INFO"),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("deduplication_key", sa.String(length=128), nullable=False),
            sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_notifications_project_id", "notifications", ["project_id"])
        op.create_index("ix_notifications_deduplication_key", "notifications", ["deduplication_key"])
        op.create_index("ix_notifications_event_type", "notifications", ["event_type"])

    # 11. notification_deliveries
    if "notification_deliveries" not in tables:
        op.create_table(
            "notification_deliveries",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "notification_id",
                sa.String(length=36),
                sa.ForeignKey("notifications.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("channel", sa.String(length=32), nullable=False),
            sa.Column("destination", sa.String(length=255), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING"),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("error", sa.Text(), nullable=True),
            sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_notification_deliveries_notification_id", "notification_deliveries", ["notification_id"])
        op.create_index("ix_notification_deliveries_status", "notification_deliveries", ["status"])

    # 12. analyst_cases
    if "analyst_cases" not in tables:
        op.create_table(
            "analyst_cases",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN"),
            sa.Column("priority", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("assigned_to", sa.String(length=36), nullable=True),
            sa.Column("report_ready", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("findings_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("attack_paths_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("report_data_json", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_analyst_cases_project_id", "analyst_cases", ["project_id"])
        op.create_index("ix_analyst_cases_status", "analyst_cases", ["status"])
        op.create_index("ix_analyst_cases_priority", "analyst_cases", ["priority"])

    # 13. analyst_notes
    if "analyst_notes" not in tables:
        op.create_table(
            "analyst_notes",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("target_entity_type", sa.String(length=32), nullable=False),
            sa.Column("target_entity_id", sa.String(length=64), nullable=False),
            sa.Column("author_id", sa.String(length=36), nullable=True),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_analyst_notes_project_id", "analyst_notes", ["project_id"])
        op.create_index("ix_analyst_notes_target", "analyst_notes", ["target_entity_type", "target_entity_id"])

    # 14. dead_letter_tasks
    if "dead_letter_tasks" not in tables:
        op.create_table(
            "dead_letter_tasks",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("task_id", sa.String(length=36), nullable=False),
            sa.Column("task_type", sa.String(length=32), nullable=False),
            sa.Column("failure_reason", sa.Text(), nullable=False),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("payload_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_dead_letter_tasks_project_id", "dead_letter_tasks", ["project_id"])
        op.create_index("ix_dead_letter_tasks_task_id", "dead_letter_tasks", ["task_id"])


def downgrade() -> None:
    op.drop_table("dead_letter_tasks")
    op.drop_table("analyst_notes")
    op.drop_table("analyst_cases")
    op.drop_table("notification_deliveries")
    op.drop_table("notifications")
    op.drop_table("change_events")
    op.drop_table("snapshot_diffs")
    op.drop_table("security_snapshots")
    op.drop_table("worker_heartbeats")
    op.drop_table("workflow_steps")
    op.drop_table("workflow_runs")
    op.drop_table("workflow_definitions")
    op.drop_table("assessment_tasks")
    op.drop_table("assessment_sessions")
