"""phase_41_security_coordination

Revision ID: u8c9d0e1f2a3
Revises: t7b8c9d0e1f2
Create Date: 2026-09-12 21:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "u8c9d0e1f2a3"
down_revision: str | None = "t7b8c9d0e1f2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_coordination_sessions
    if "security_coordination_sessions" not in existing_tables:
        op.create_table(
            "security_coordination_sessions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("session_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("objective_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("objective_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("mode", sa.String(length=32), nullable=False, server_default="HYBRID", index=True),
            sa.Column("state", sa.String(length=32), nullable=False, server_default="INITIALIZING", index=True),
            sa.Column("lead_participant_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("max_participants", sa.Integer(), nullable=False, server_default="10"),
            sa.Column("resource_budget_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("timeout_minutes", sa.Integer(), nullable=False, server_default="120"),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("success_criteria_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("stop_conditions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("context_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 2. security_coordination_participants
    if "security_coordination_participants" not in existing_tables:
        op.create_table(
            "security_coordination_participants",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("participant_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("session_id", sa.String(length=64), sa.ForeignKey("security_coordination_sessions.session_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("participant_type", sa.String(length=32), nullable=False, index=True),
            sa.Column("identity", sa.String(length=128), nullable=False, index=True),
            sa.Column("role", sa.String(length=32), nullable=False, server_default="SPECIALIST_RESEARCHER", index=True),
            sa.Column("autonomy_level", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("trust_score", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="IDLE", index=True),
            sa.Column("assigned_work_items_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("completed_work_items_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("capabilities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("scope_boundary_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_heartbeat_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 3. security_coordination_work_items
    if "security_coordination_work_items" not in existing_tables:
        op.create_table(
            "security_coordination_work_items",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("work_item_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("session_id", sa.String(length=64), sa.ForeignKey("security_coordination_sessions.session_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("title", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("work_type", sa.String(length=32), nullable=False, server_default="RESEARCH", index=True),
            sa.Column("state", sa.String(length=32), nullable=False, server_default="PENDING", index=True),
            sa.Column("priority", sa.Integer(), nullable=False, server_default="50", index=True),
            sa.Column("assigned_to", sa.String(length=64), nullable=True, index=True),
            sa.Column("target_asset_id", sa.String(length=128), nullable=True, index=True),
            sa.Column("target_scope", sa.String(length=255), nullable=True, index=True),
            sa.Column("risk_level", sa.String(length=32), nullable=False, server_default="LOW", index=True),
            sa.Column("required_autonomy_level", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("required_human_oversight", sa.String(length=32), nullable=False, server_default="PERIODIC_REVIEW"),
            sa.Column("claim_expires_at", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("max_retries", sa.Integer(), nullable=False, server_default="3"),
            sa.Column("execution_payload_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("result_evidence_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("deduplication_ref_id", sa.String(length=64), nullable=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 4. security_coordination_dependencies
    if "security_coordination_dependencies" not in existing_tables:
        op.create_table(
            "security_coordination_dependencies",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("dependency_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("session_id", sa.String(length=64), sa.ForeignKey("security_coordination_sessions.session_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("source_work_item_id", sa.String(length=64), sa.ForeignKey("security_coordination_work_items.work_item_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("target_work_item_id", sa.String(length=64), sa.ForeignKey("security_coordination_work_items.work_item_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("dependency_type", sa.String(length=32), nullable=False, server_default="DEPENDS_ON", index=True),
            sa.Column("condition_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("is_satisfied", sa.Boolean(), nullable=False, server_default=sa.false(), index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 5. security_coordination_messages
    if "security_coordination_messages" not in existing_tables:
        op.create_table(
            "security_coordination_messages",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("message_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("session_id", sa.String(length=64), sa.ForeignKey("security_coordination_sessions.session_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("sender_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("recipient_id", sa.String(length=64), nullable=False, server_default="*", index=True),
            sa.Column("message_type", sa.String(length=32), nullable=False, server_default="STATUS_UPDATE", index=True),
            sa.Column("payload_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("correlation_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("guard_passed", sa.Boolean(), nullable=False, server_default=sa.true(), index=True),
            sa.Column("guard_notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 6. security_coordination_conflicts
    if "security_coordination_conflicts" not in existing_tables:
        op.create_table(
            "security_coordination_conflicts",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("conflict_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("session_id", sa.String(length=64), sa.ForeignKey("security_coordination_sessions.session_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("conflict_type", sa.String(length=32), nullable=False, index=True),
            sa.Column("severity", sa.String(length=32), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("involved_participants_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("involved_work_items_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="DETECTED", index=True),
            sa.Column("resolution_strategy", sa.String(length=64), nullable=True),
            sa.Column("resolved_by", sa.String(length=128), nullable=True),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("resolution_notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 7. security_coordination_handoffs
    if "security_coordination_handoffs" not in existing_tables:
        op.create_table(
            "security_coordination_handoffs",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("handoff_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("session_id", sa.String(length=64), sa.ForeignKey("security_coordination_sessions.session_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("source_participant_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("target_participant_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("work_item_id", sa.String(length=64), sa.ForeignKey("security_coordination_work_items.work_item_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("context_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("artifacts_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("required_action", sa.String(length=64), nullable=False, server_default="REVIEW_AND_EXECUTE"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="OFFERED", index=True),
            sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("rejection_reason", sa.Text(), nullable=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 8. security_coordination_health
    if "security_coordination_health" not in existing_tables:
        op.create_table(
            "security_coordination_health",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("health_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("session_id", sa.String(length=64), sa.ForeignKey("security_coordination_sessions.session_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("health_status", sa.String(length=32), nullable=False, server_default="HEALTHY", index=True),
            sa.Column("throughput_items_per_hour", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("active_work_items_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("blocked_work_items_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("conflict_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("deduplication_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("avg_handoff_latency_seconds", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("bottleneck_diagnosis_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    op.drop_table("security_coordination_health")
    op.drop_table("security_coordination_handoffs")
    op.drop_table("security_coordination_conflicts")
    op.drop_table("security_coordination_messages")
    op.drop_table("security_coordination_dependencies")
    op.drop_table("security_coordination_work_items")
    op.drop_table("security_coordination_participants")
    op.drop_table("security_coordination_sessions")
