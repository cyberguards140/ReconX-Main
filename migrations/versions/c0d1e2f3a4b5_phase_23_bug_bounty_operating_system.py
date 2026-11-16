"""phase_23_bug_bounty_operating_system

Revision ID: c0d1e2f3a4b5
Revises: b9c0d1e2f3a4
Create Date: 2026-09-08 20:30:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c0d1e2f3a4b5"
down_revision: str | None = "b9c0d1e2f3a4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. Add Phase 23 columns to programs if missing
    if "programs" in existing_tables:
        existing_cols = {c["name"] for c in insp.get_columns("programs")}
        new_cols = [
            ("program_type", sa.Column("program_type", sa.String(length=50), nullable=False, server_default="PUBLIC_BOUNTY")),
            ("reward_currency", sa.Column("reward_currency", sa.String(length=10), nullable=False, server_default="USD")),
            ("minimum_reward", sa.Column("minimum_reward", sa.Float(), nullable=False, server_default="0.0")),
            ("maximum_reward", sa.Column("maximum_reward", sa.Float(), nullable=False, server_default="0.0")),
            ("response_expectation", sa.Column("response_expectation", sa.String(length=255), nullable=False, server_default="")),
            ("scope_policy_text", sa.Column("scope_policy_text", sa.Text(), nullable=False, server_default="")),
            ("testing_policy_text", sa.Column("testing_policy_text", sa.Text(), nullable=False, server_default="")),
            ("reporting_policy_text", sa.Column("reporting_policy_text", sa.Text(), nullable=False, server_default="")),
            ("safe_harbor", sa.Column("safe_harbor", sa.Boolean(), nullable=False, server_default=sa.text("1"))),
            ("authorization_notes", sa.Column("authorization_notes", sa.Text(), nullable=False, server_default="")),
            ("program_url", sa.Column("program_url", sa.String(length=1024), nullable=False, server_default="")),
            ("policy_url", sa.Column("policy_url", sa.String(length=1024), nullable=False, server_default="")),
        ]
        for col_name, col_obj in new_cols:
            if col_name not in existing_cols:
                op.add_column("programs", col_obj)

    # 2. bug_bounty_targets
    if "bug_bounty_targets" not in existing_tables:
        op.create_table(
            "bug_bounty_targets",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("asset_id", sa.String(length=36), sa.ForeignKey("assets.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("target_type", sa.String(length=50), nullable=False, server_default="DOMAIN", index=True),
            sa.Column("target_value", sa.String(length=1024), nullable=False, index=True),
            sa.Column("classification", sa.String(length=32), nullable=False, server_default="IN_SCOPE", index=True),
            sa.Column("opportunity_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("priority", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("last_tested_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 3. bug_bounty_opportunities
    if "bug_bounty_opportunities" not in existing_tables:
        op.create_table(
            "bug_bounty_opportunities",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("target_id", sa.String(length=36), sa.ForeignKey("bug_bounty_targets.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("target_value", sa.String(length=1024), nullable=False, index=True),
            sa.Column("title", sa.String(length=255), nullable=False, index=True),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("opportunity_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("related_intelligence_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("potential_vulnerability_classes_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("estimated_effort", sa.String(length=32), nullable=False, server_default="MEDIUM"),
            sa.Column("risk_level", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN", index=True),
            sa.Column("last_investigated_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 4. bug_bounty_research_sessions
    if "bug_bounty_research_sessions" not in existing_tables:
        op.create_table(
            "bug_bounty_research_sessions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("researcher_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("target", sa.String(length=1024), nullable=False, index=True),
            sa.Column("objective", sa.String(length=255), nullable=False, server_default="EXPLORE_ATTACK_SURFACE"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PLANNED", index=True),
            sa.Column("start_time", sa.DateTime(timezone=True), nullable=True),
            sa.Column("end_time", sa.DateTime(timezone=True), nullable=True),
            sa.Column("notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("actions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("findings_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("hypotheses_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 5. bug_bounty_report_drafts
    if "bug_bounty_report_drafts" not in existing_tables:
        op.create_table(
            "bug_bounty_report_drafts",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("finding_id", sa.String(length=36), sa.ForeignKey("security_findings.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("session_id", sa.String(length=36), sa.ForeignKey("bug_bounty_research_sessions.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("title", sa.String(length=255), nullable=False, index=True),
            sa.Column("summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("affected_asset", sa.String(length=1024), nullable=False, server_default=""),
            sa.Column("affected_endpoint", sa.String(length=1024), nullable=False, server_default=""),
            sa.Column("impact", sa.Text(), nullable=False, server_default=""),
            sa.Column("steps_to_reproduce", sa.Text(), nullable=False, server_default=""),
            sa.Column("observed_result", sa.Text(), nullable=False, server_default=""),
            sa.Column("expected_result", sa.Text(), nullable=False, server_default=""),
            sa.Column("evidence_text", sa.Text(), nullable=False, server_default=""),
            sa.Column("security_impact", sa.Text(), nullable=False, server_default=""),
            sa.Column("suggested_remediation", sa.Text(), nullable=False, server_default=""),
            sa.Column("additional_context", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="DRAFT", index=True),
            sa.Column("platform", sa.String(length=50), nullable=False, server_default="CUSTOM", index=True),
            sa.Column("duplicate_risk_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("quality_gate_passed", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("quality_gate_details_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 6. bug_bounty_triage_events
    if "bug_bounty_triage_events" not in existing_tables:
        op.create_table(
            "bug_bounty_triage_events",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("report_id", sa.String(length=36), sa.ForeignKey("bug_bounty_report_drafts.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("previous_status", sa.String(length=32), nullable=False, server_default="SUBMITTED"),
            sa.Column("new_status", sa.String(length=32), nullable=False, index=True),
            sa.Column("reward_amount", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("reward_currency", sa.String(length=10), nullable=False, server_default="USD"),
            sa.Column("comment", sa.Text(), nullable=False, server_default=""),
            sa.Column("actor", sa.String(length=100), nullable=False, server_default="ANALYST"),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 7. bug_bounty_watchlists
    if "bug_bounty_watchlists" not in existing_tables:
        op.create_table(
            "bug_bounty_watchlists",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("user_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("notification_preferences_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("last_alert_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 8. bug_bounty_program_snapshots
    if "bug_bounty_program_snapshots" not in existing_tables:
        op.create_table(
            "bug_bounty_program_snapshots",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("snapshot_type", sa.String(length=50), nullable=False, server_default="SCOPE_CHANGE", index=True),
            sa.Column("summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("diff_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("snapshot_data_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )


def downgrade() -> None:
    op.drop_table("bug_bounty_program_snapshots")
    op.drop_table("bug_bounty_watchlists")
    op.drop_table("bug_bounty_triage_events")
    op.drop_table("bug_bounty_report_drafts")
    op.drop_table("bug_bounty_research_sessions")
    op.drop_table("bug_bounty_opportunities")
    op.drop_table("bug_bounty_targets")
