"""phase_8_bug_bounty_operations_and_security_assessment_intelligence

Revision ID: b8c9d0e1f2a3
Revises: a7b8c9d0e1f2
Create Date: 2026-09-06 18:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b8c9d0e1f2a3"
down_revision: Union[str, Sequence[str], None] = "a7b8c9d0e1f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    # 1. programs
    if "programs" not in tables:
        op.create_table(
            "programs",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("platform", sa.String(length=100), nullable=False, server_default="BUG_BOUNTY"),
            sa.Column("organization", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE"),
            sa.Column("policy_status", sa.String(length=32), nullable=False, server_default="REQUIRES_REVIEW"),
            sa.Column("scope_version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_programs_project_id", "programs", ["project_id"])
        op.create_index("ix_programs_name", "programs", ["name"])
        op.create_index("ix_programs_platform", "programs", ["platform"])
        op.create_index("ix_programs_status", "programs", ["status"])
        op.create_index("ix_programs_policy_status", "programs", ["policy_status"])

    # 2. program_scope_versions
    if "program_scope_versions" not in tables:
        op.create_table(
            "program_scope_versions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "program_id",
                sa.String(length=36),
                sa.ForeignKey("programs.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("version_number", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("change_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("changes_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_by", sa.String(length=36), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_program_scope_versions_program_id", "program_scope_versions", ["program_id"])
        op.create_index("ix_program_scope_versions_project_id", "program_scope_versions", ["project_id"])
        op.create_index("ix_program_scope_versions_version_number", "program_scope_versions", ["version_number"])

    # 3. program_scope_rules
    if "program_scope_rules" not in tables:
        op.create_table(
            "program_scope_rules",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "program_id",
                sa.String(length=36),
                sa.ForeignKey("programs.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "version_id",
                sa.String(length=36),
                sa.ForeignKey("program_scope_versions.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("target_type", sa.String(length=50), nullable=False, server_default="DOMAIN"),
            sa.Column("pattern", sa.String(length=1024), nullable=False),
            sa.Column("normalized_pattern", sa.String(length=1024), nullable=False),
            sa.Column("classification", sa.String(length=32), nullable=False, server_default="IN_SCOPE"),
            sa.Column("conditions_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_program_scope_rules_program_id", "program_scope_rules", ["program_id"])
        op.create_index("ix_program_scope_rules_project_id", "program_scope_rules", ["project_id"])
        op.create_index("ix_program_scope_rules_target_type", "program_scope_rules", ["target_type"])
        op.create_index("ix_program_scope_rules_normalized_pattern", "program_scope_rules", ["normalized_pattern"])
        op.create_index("ix_program_scope_rules_classification", "program_scope_rules", ["classification"])

    # 4. program_policies enhancements
    if "program_policies" in tables:
        cols = [c["name"] for c in inspector.get_columns("program_policies")]
        new_cols = [
            ("program_id", sa.Column("program_id", sa.String(length=36), nullable=True)),
            ("allowed_assets_json", sa.Column("allowed_assets_json", sa.Text(), nullable=False, server_default="[]")),
            ("excluded_assets_json", sa.Column("excluded_assets_json", sa.Text(), nullable=False, server_default="[]")),
            ("allowed_methods_json", sa.Column("allowed_methods_json", sa.Text(), nullable=False, server_default="[]")),
            ("restricted_methods_json", sa.Column("restricted_methods_json", sa.Text(), nullable=False, server_default="[]")),
            ("automation_allowed", sa.Column("automation_allowed", sa.Boolean(), nullable=False, server_default="0")),
            ("verification_allowed", sa.Column("verification_allowed", sa.Boolean(), nullable=False, server_default="0")),
            ("authentication_requirements_json", sa.Column("authentication_requirements_json", sa.Text(), nullable=False, server_default="{}")),
            ("research_restrictions_json", sa.Column("research_restrictions_json", sa.Text(), nullable=False, server_default="{}")),
            ("data_handling_rules_json", sa.Column("data_handling_rules_json", sa.Text(), nullable=False, server_default="{}")),
            ("reporting_requirements_json", sa.Column("reporting_requirements_json", sa.Text(), nullable=False, server_default="{}")),
            ("special_conditions_json", sa.Column("special_conditions_json", sa.Text(), nullable=False, server_default="{}")),
            ("rules_status", sa.Column("rules_status", sa.String(length=32), nullable=False, server_default="REQUIRES_REVIEW")),
        ]
        for name, col in new_cols:
            if name not in cols:
                op.add_column("program_policies", col)

    # 5. security_campaigns
    if "security_campaigns" not in tables:
        op.create_table(
            "security_campaigns",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "program_id",
                sa.String(length=36),
                sa.ForeignKey("programs.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("objective", sa.String(length=100), nullable=False, server_default="FOCUSED_INVESTIGATION"),
            sa.Column("scope_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("assessment_profile", sa.String(length=50), nullable=False, server_default="BALANCED"),
            sa.Column("priority", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PLANNED"),
            sa.Column("start_time", sa.DateTime(timezone=True), nullable=True),
            sa.Column("end_time", sa.DateTime(timezone=True), nullable=True),
            sa.Column("owner", sa.String(length=36), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_security_campaigns_program_id", "security_campaigns", ["program_id"])
        op.create_index("ix_security_campaigns_project_id", "security_campaigns", ["project_id"])
        op.create_index("ix_security_campaigns_status", "security_campaigns", ["status"])
        op.create_index("ix_security_campaigns_priority", "security_campaigns", ["priority"])

    # 6. research_tasks
    if "research_tasks" not in tables:
        op.create_table(
            "research_tasks",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "program_id",
                sa.String(length=36),
                sa.ForeignKey("programs.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "campaign_id",
                sa.String(length=36),
                sa.ForeignKey("security_campaigns.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("objective", sa.String(length=100), nullable=False, server_default="INVESTIGATION"),
            sa.Column("priority", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="TODO"),
            sa.Column("assignee", sa.String(length=36), nullable=True),
            sa.Column("related_assets_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("related_findings_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("related_hypotheses_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("estimated_effort", sa.String(length=32), nullable=False, server_default="MEDIUM"),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_research_tasks_program_id", "research_tasks", ["program_id"])
        op.create_index("ix_research_tasks_campaign_id", "research_tasks", ["campaign_id"])
        op.create_index("ix_research_tasks_project_id", "research_tasks", ["project_id"])
        op.create_index("ix_research_tasks_status", "research_tasks", ["status"])

    # 7. finding_submission_readiness
    if "finding_submission_readiness" not in tables:
        op.create_table(
            "finding_submission_readiness",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "finding_id",
                sa.String(length=36),
                sa.ForeignKey("security_findings.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("program_id", sa.String(length=36), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="REQUIRES_REVIEW"),
            sa.Column("checks_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("blocking_reasons_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("warnings_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_finding_submission_readiness_finding_id", "finding_submission_readiness", ["finding_id"])
        op.create_index("ix_finding_submission_readiness_project_id", "finding_submission_readiness", ["project_id"])
        op.create_index("ix_finding_submission_readiness_status", "finding_submission_readiness", ["status"])

    # 8. duplicate_risk_assessments
    if "duplicate_risk_assessments" not in tables:
        op.create_table(
            "duplicate_risk_assessments",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "finding_id",
                sa.String(length=36),
                sa.ForeignKey("security_findings.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("program_id", sa.String(length=36), nullable=True),
            sa.Column("risk_level", sa.String(length=20), nullable=False, server_default="UNKNOWN"),
            sa.Column("similarity_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("matched_finding_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("matched_submission_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("reasoning", sa.Text(), nullable=False, server_default=""),
            sa.Column("assessed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_duplicate_risk_assessments_finding_id", "duplicate_risk_assessments", ["finding_id"])
        op.create_index("ix_duplicate_risk_assessments_project_id", "duplicate_risk_assessments", ["project_id"])
        op.create_index("ix_duplicate_risk_assessments_risk_level", "duplicate_risk_assessments", ["risk_level"])

    # 9. submissions
    if "submissions" not in tables:
        op.create_table(
            "submissions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "finding_id",
                sa.String(length=36),
                sa.ForeignKey("security_findings.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "program_id",
                sa.String(length=36),
                sa.ForeignKey("programs.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("provider", sa.String(length=50), nullable=False, server_default="MANUAL"),
            sa.Column("external_reference", sa.String(length=255), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="DRAFT"),
            sa.Column("package_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("sanitized_report_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("response_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("assigned_analyst", sa.String(length=36), nullable=True),
            sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_submissions_finding_id", "submissions", ["finding_id"])
        op.create_index("ix_submissions_program_id", "submissions", ["program_id"])
        op.create_index("ix_submissions_project_id", "submissions", ["project_id"])
        op.create_index("ix_submissions_status", "submissions", ["status"])

    # 10. submission_events
    if "submission_events" not in tables:
        op.create_table(
            "submission_events",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "submission_id",
                sa.String(length=36),
                sa.ForeignKey("submissions.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("event_type", sa.String(length=50), nullable=False),
            sa.Column("actor_id", sa.String(length=36), nullable=True),
            sa.Column("details_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_submission_events_submission_id", "submission_events", ["submission_id"])
        op.create_index("ix_submission_events_project_id", "submission_events", ["project_id"])
        op.create_index("ix_submission_events_event_type", "submission_events", ["event_type"])

    # 11. research_notes
    if "research_notes" not in tables:
        op.create_table(
            "research_notes",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("program_id", sa.String(length=36), nullable=True),
            sa.Column("campaign_id", sa.String(length=36), nullable=True),
            sa.Column("task_id", sa.String(length=36), nullable=True),
            sa.Column("finding_id", sa.String(length=36), nullable=True),
            sa.Column("author_id", sa.String(length=36), nullable=True),
            sa.Column("title", sa.String(length=255), nullable=False, server_default="Untitled Note"),
            sa.Column("content", sa.Text(), nullable=False, server_default=""),
            sa.Column("tags_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_research_notes_project_id", "research_notes", ["project_id"])
        op.create_index("ix_research_notes_program_id", "research_notes", ["program_id"])
        op.create_index("ix_research_notes_task_id", "research_notes", ["task_id"])

    # 12. program_assignments
    if "program_assignments" not in tables:
        op.create_table(
            "program_assignments",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "program_id",
                sa.String(length=36),
                sa.ForeignKey("programs.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("user_id", sa.String(length=36), nullable=False),
            sa.Column("role", sa.String(length=32), nullable=False, server_default="ANALYST"),
            sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_program_assignments_program_id", "program_assignments", ["program_id"])
        op.create_index("ix_program_assignments_project_id", "program_assignments", ["project_id"])
        op.create_index("ix_program_assignments_user_id", "program_assignments", ["user_id"])

    # 13. review_requests
    if "review_requests" not in tables:
        op.create_table(
            "review_requests",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("program_id", sa.String(length=36), nullable=True),
            sa.Column("finding_id", sa.String(length=36), nullable=True),
            sa.Column("submission_id", sa.String(length=36), nullable=True),
            sa.Column("requester_id", sa.String(length=36), nullable=False),
            sa.Column("reviewer_id", sa.String(length=36), nullable=True),
            sa.Column("review_type", sa.String(length=32), nullable=False, server_default="PEER_REVIEW"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING"),
            sa.Column("notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_review_requests_project_id", "review_requests", ["project_id"])
        op.create_index("ix_review_requests_requester_id", "review_requests", ["requester_id"])
        op.create_index("ix_review_requests_status", "review_requests", ["status"])

    # 14. report_quality_assessments
    if "report_quality_assessments" not in tables:
        op.create_table(
            "report_quality_assessments",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "finding_id",
                sa.String(length=36),
                sa.ForeignKey("security_findings.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("completeness_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("missing_sections_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("issues_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("recommendations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("assessed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_report_quality_assessments_finding_id", "report_quality_assessments", ["finding_id"])
        op.create_index("ix_report_quality_assessments_project_id", "report_quality_assessments", ["project_id"])

    # 15. coverage_snapshots
    if "coverage_snapshots" not in tables:
        op.create_table(
            "coverage_snapshots",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "program_id",
                sa.String(length=36),
                sa.ForeignKey("programs.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("assets_discovered", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("assets_assessed", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("endpoints_analyzed", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("parameters_analyzed", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("findings_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("verified_findings_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("coverage_data_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_coverage_snapshots_program_id", "coverage_snapshots", ["program_id"])
        op.create_index("ix_coverage_snapshots_project_id", "coverage_snapshots", ["project_id"])


def downgrade() -> None:
    pass
