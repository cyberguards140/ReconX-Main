"""phase_26_security_agents

Revision ID: f3a4b5c6d7e8
Revises: e2f3a4b5c6d7
Create Date: 2026-09-08 21:35:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f3a4b5c6d7e8"
down_revision: str | None = "e2f3a4b5c6d7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_agents
    if "security_agents" not in existing_tables:
        op.create_table(
            "security_agents",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("agent_type", sa.String(length=64), nullable=False, server_default="RESEARCH_AGENT", index=True),
            sa.Column("objective", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="IDLE", index=True),
            sa.Column("autonomy_level", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("scope_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("authorization_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("policy_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("resource_budget_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("request_budget", sa.Integer(), nullable=False, server_default="100"),
            sa.Column("time_budget_minutes", sa.Integer(), nullable=False, server_default="30"),
            sa.Column("created_by", sa.String(length=64), nullable=False, server_default="system"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 2. security_agent_sessions
    if "security_agent_sessions" not in existing_tables:
        op.create_table(
            "security_agent_sessions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("agent_id", sa.String(length=36), sa.ForeignKey("security_agents.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("objective", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="CREATED", index=True),
            sa.Column("initial_plan_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("current_plan_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("plan_revision", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("scope_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("authorization_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("policy_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("state_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("memory_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("action_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("observation_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("finding_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("budget_usage_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 3. security_agent_objectives
    if "security_agent_objectives" not in existing_tables:
        op.create_table(
            "security_agent_objectives",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("session_id", sa.String(length=36), sa.ForeignKey("security_agent_sessions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("objective_type", sa.String(length=64), nullable=False, server_default="INVESTIGATE", index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("success_criteria_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("scope_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("constraints_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("priority", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("risk_tolerance", sa.String(length=20), nullable=False, server_default="LOW"),
            sa.Column("max_steps", sa.Integer(), nullable=False, server_default="50"),
            sa.Column("max_requests", sa.Integer(), nullable=False, server_default="100"),
            sa.Column("max_runtime_minutes", sa.Integer(), nullable=False, server_default="30"),
            sa.Column("required_evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("stop_conditions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 4. security_agent_actions
    if "security_agent_actions" not in existing_tables:
        op.create_table(
            "security_agent_actions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("session_id", sa.String(length=36), sa.ForeignKey("security_agent_sessions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("action_type", sa.String(length=64), nullable=False, server_default="OBSERVE", index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("target", sa.String(length=1024), nullable=False, server_default="", index=True),
            sa.Column("endpoint", sa.String(length=1024), nullable=False, server_default="", index=True),
            sa.Column("method", sa.String(length=16), nullable=False, server_default="GET", index=True),
            sa.Column("input_reference", sa.Text(), nullable=False, server_default=""),
            sa.Column("mutation_reference", sa.Text(), nullable=False, server_default=""),
            sa.Column("required_capabilities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("risk_level", sa.String(length=32), nullable=False, server_default="LOW", index=True),
            sa.Column("scope_status", sa.String(length=32), nullable=False, server_default="VERIFIED"),
            sa.Column("authorization_status", sa.String(length=32), nullable=False, server_default="VERIFIED"),
            sa.Column("policy_status", sa.String(length=32), nullable=False, server_default="VERIFIED"),
            sa.Column("approval_status", sa.String(length=32), nullable=False, server_default="NOT_REQUIRED"),
            sa.Column("estimated_cost", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING", index=True),
            sa.Column("result_reference", sa.Text(), nullable=False, server_default=""),
            sa.Column("execution_error", sa.Text(), nullable=True),
            sa.Column("executed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 5. security_agent_memories
    if "security_agent_memories" not in existing_tables:
        op.create_table(
            "security_agent_memories",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("session_id", sa.String(length=36), sa.ForeignKey("security_agent_sessions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("memory_tier", sa.String(length=32), nullable=False, server_default="WORKING", index=True),
            sa.Column("concept_type", sa.String(length=64), nullable=False, server_default="OBSERVATION", index=True),
            sa.Column("content_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("source", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("scope", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("validation_state", sa.String(length=32), nullable=False, server_default="UNVERIFIED", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 6. security_agent_checkpoints
    if "security_agent_checkpoints" not in existing_tables:
        op.create_table(
            "security_agent_checkpoints",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("session_id", sa.String(length=36), sa.ForeignKey("security_agent_sessions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("step_number", sa.Integer(), nullable=False, server_default="0", index=True),
            sa.Column("trigger_event", sa.String(length=128), nullable=False, server_default="STEP_COMPLETED", index=True),
            sa.Column("state_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("plan_revision", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("budget_state_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("pending_actions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("completed_actions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 7. security_agent_scorecards
    if "security_agent_scorecards" not in existing_tables:
        op.create_table(
            "security_agent_scorecards",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("session_id", sa.String(length=36), sa.ForeignKey("security_agent_sessions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("objective_progress", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("useful_observations", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("research_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("requests_used", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("time_used_seconds", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("budget_used_percent", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("hypotheses_generated", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("hypotheses_disproven", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("hypotheses_validated", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("false_positives_avoided", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("findings_produced", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("evidence_quality_score", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("reproducibility_score", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("coverage_improvement", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("scorecard_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 8. security_agent_templates
    if "security_agent_templates" not in existing_tables:
        op.create_table(
            "security_agent_templates",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("template_name", sa.String(length=128), nullable=False, unique=True, index=True),
            sa.Column("agent_type", sa.String(length=64), nullable=False, server_default="RESEARCH_AGENT", index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("objective_template", sa.Text(), nullable=False, server_default=""),
            sa.Column("default_autonomy_level", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("default_budget_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("suggested_plan_dag_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("required_capabilities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("constraints_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("is_builtin", sa.Boolean(), nullable=False, server_default=sa.text("1"), index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )


def downgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    for tbl in [
        "security_agent_templates",
        "security_agent_scorecards",
        "security_agent_checkpoints",
        "security_agent_memories",
        "security_agent_actions",
        "security_agent_objectives",
        "security_agent_sessions",
        "security_agents",
    ]:
        if tbl in existing_tables:
            op.drop_table(tbl)
