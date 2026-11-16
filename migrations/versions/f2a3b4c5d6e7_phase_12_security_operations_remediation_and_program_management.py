"""phase_12_security_operations_remediation_and_program_management

Revision ID: f2a3b4c5d6e7
Revises: e1f2a3b4c5d6
Create Date: 2026-09-06 23:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f2a3b4c5d6e7"
down_revision: Union[str, Sequence[str], None] = "e1f2a3b4c5d6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    # 1. Create security_issues table
    if "security_issues" not in tables:
        op.create_table(
            "security_issues",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("finding_id", sa.String(length=36), sa.ForeignKey("security_findings.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("case_id", sa.String(length=36), sa.ForeignKey("security_cases.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("asset_id", sa.String(length=36), sa.ForeignKey("assets.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("title", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="DISCOVERED", index=True),
            sa.Column("priority", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("severity", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("priority_score", sa.Float(), nullable=False, server_default="50.0", index=True),
            sa.Column("owner_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("owner_type", sa.String(length=32), nullable=False, server_default="UNASSIGNED", index=True),
            sa.Column("team_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("service_name", sa.String(length=100), nullable=False, server_default="", index=True),
            sa.Column("environment", sa.String(length=32), nullable=False, server_default="PRODUCTION", index=True),
            sa.Column("business_criticality", sa.String(length=20), nullable=False, server_default="HIGH", index=True),
            sa.Column("data_sensitivity", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("remediation_guidance", sa.Text(), nullable=False, server_default=""),
            sa.Column("affected_endpoints_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("tags_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("priority_factors_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("root_cause_cluster_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("sla_deadline", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("sla_status", sa.String(length=32), nullable=False, server_default="RUNNING", index=True),
            sa.Column("reopened_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("reopened_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("source", sa.String(length=64), nullable=False, server_default="SCANNER", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index("ix_security_issues_proj_status", "security_issues", ["project_id", "status"])
        op.create_index("ix_security_issues_proj_priority", "security_issues", ["project_id", "priority"])

    # 2. Create issue_assignment_history table
    if "issue_assignment_history" not in tables:
        op.create_table(
            "issue_assignment_history",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("issue_id", sa.String(length=36), sa.ForeignKey("security_issues.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("previous_owner", sa.String(length=64), nullable=True),
            sa.Column("new_owner", sa.String(length=64), nullable=False, index=True),
            sa.Column("owner_type", sa.String(length=32), nullable=False, server_default="USER"),
            sa.Column("actor_id", sa.String(length=64), nullable=False),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )

    # 3. Create asset_ownership table
    if "asset_ownership" not in tables:
        op.create_table(
            "asset_ownership",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("asset_id", sa.String(length=36), sa.ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, unique=True, index=True),
            sa.Column("owner_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("owner_team", sa.String(length=64), nullable=True, index=True),
            sa.Column("service_name", sa.String(length=100), nullable=False, server_default="", index=True),
            sa.Column("business_criticality", sa.String(length=20), nullable=False, server_default="HIGH", index=True),
            sa.Column("environment", sa.String(length=32), nullable=False, server_default="PRODUCTION", index=True),
            sa.Column("data_sensitivity", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("contact_email", sa.String(length=255), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )

    # 4. Create sla_policies table
    if "sla_policies" not in tables:
        op.create_table(
            "sla_policies",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("name", sa.String(length=100), nullable=False, index=True),
            sa.Column("critical_hours", sa.Integer(), nullable=False, server_default="168"),
            sa.Column("high_hours", sa.Integer(), nullable=False, server_default="336"),
            sa.Column("medium_hours", sa.Integer(), nullable=False, server_default="720"),
            sa.Column("low_hours", sa.Integer(), nullable=False, server_default="2160"),
            sa.Column("reminder_pct", sa.Float(), nullable=False, server_default="75.0"),
            sa.Column("escalation_pct", sa.Float(), nullable=False, server_default="90.0"),
            sa.Column("is_default", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )

    # 5. Create sla_instances table
    if "sla_instances" not in tables:
        op.create_table(
            "sla_instances",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("issue_id", sa.String(length=36), sa.ForeignKey("security_issues.id", ondelete="CASCADE"), nullable=False, unique=True, index=True),
            sa.Column("policy_id", sa.String(length=36), sa.ForeignKey("sla_policies.id", ondelete="SET NULL"), nullable=True),
            sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
            sa.Column("deadline", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("total_paused_seconds", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("is_paused", sa.Boolean(), nullable=False, server_default="0", index=True),
            sa.Column("is_breached", sa.Boolean(), nullable=False, server_default="0", index=True),
            sa.Column("breached_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("resolved_within_sla", sa.Boolean(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )

    # 6. Create sla_pause_records table
    if "sla_pause_records" not in tables:
        op.create_table(
            "sla_pause_records",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("sla_instance_id", sa.String(length=36), sa.ForeignKey("sla_instances.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("actor_id", sa.String(length=64), nullable=False),
            sa.Column("reason", sa.String(length=50), nullable=False),
            sa.Column("notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )

    # 7. Create remediation_tasks table
    if "remediation_tasks" not in tables:
        op.create_table(
            "remediation_tasks",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("issue_id", sa.String(length=36), sa.ForeignKey("security_issues.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("title", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("owner", sa.String(length=64), nullable=True, index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="TODO", index=True),
            sa.Column("priority", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("due_date", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )

    # 8. Create remediation_task_dependencies table
    if "remediation_task_dependencies" not in tables:
        op.create_table(
            "remediation_task_dependencies",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("task_id", sa.String(length=36), sa.ForeignKey("remediation_tasks.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("depends_on_task_id", sa.String(length=36), sa.ForeignKey("remediation_tasks.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("dependency_type", sa.String(length=32), nullable=False, server_default="BLOCKS"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )

    # 9. Create security_exceptions table
    if "security_exceptions" not in tables:
        op.create_table(
            "security_exceptions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("issue_id", sa.String(length=36), sa.ForeignKey("security_issues.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("exception_type", sa.String(length=50), nullable=False, server_default="ACCEPTED_RISK", index=True),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("business_justification", sa.Text(), nullable=False, server_default=""),
            sa.Column("compensating_controls", sa.Text(), nullable=False, server_default=""),
            sa.Column("requester_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("approver_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING", index=True),
            sa.Column("expiration_date", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("review_date", sa.DateTime(timezone=True), nullable=True),
            sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("rejected_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("rejection_reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )

    # 10. Create issue_comments table
    if "issue_comments" not in tables:
        op.create_table(
            "issue_comments",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("issue_id", sa.String(length=36), sa.ForeignKey("security_issues.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("author_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("comment_type", sa.String(length=32), nullable=False, server_default="USER_COMMENT"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )

    # 11. Create root_cause_clusters table
    if "root_cause_clusters" not in tables:
        op.create_table(
            "root_cause_clusters",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("title", sa.String(length=255), nullable=False, index=True),
            sa.Column("cluster_type", sa.String(length=50), nullable=False, server_default="SHARED_ENDPOINT", index=True),
            sa.Column("summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="LIKELY", index=True),
            sa.Column("issue_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("recommendation", sa.Text(), nullable=False, server_default=""),
            sa.Column("affected_service", sa.String(length=100), nullable=True, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )


def downgrade() -> None:
    op.drop_table("root_cause_clusters")
    op.drop_table("issue_comments")
    op.drop_table("security_exceptions")
    op.drop_table("remediation_task_dependencies")
    op.drop_table("remediation_tasks")
    op.drop_table("sla_pause_records")
    op.drop_table("sla_instances")
    op.drop_table("sla_policies")
    op.drop_table("asset_ownership")
    op.drop_table("issue_assignment_history")
    op.drop_table("security_issues")
