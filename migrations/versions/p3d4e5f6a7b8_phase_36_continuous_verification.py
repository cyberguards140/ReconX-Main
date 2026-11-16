"""phase_36_continuous_verification

Revision ID: p3d4e5f6a7b8
Revises: o2c3d4e5f6a7
Create Date: 2026-09-12 16:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "p3d4e5f6a7b8"
down_revision: str | None = "o2c3d4e5f6a7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_assertions
    if "security_assertions" not in existing_tables:
        op.create_table(
            "security_assertions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("assertion_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("subject_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("subject_id", sa.String(length=255), nullable=False, index=True),
            sa.Column("assertion_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("statement", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="UNVERIFIED", index=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("valid_from", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("valid_until", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("next_verification_at", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("verification_method", sa.String(length=64), nullable=False, server_default="PASSIVE_OBSERVATION"),
            sa.Column("supporting_evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("contradicting_evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("dependencies_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 2. security_verification_requirements
    if "security_verification_requirements" not in existing_tables:
        op.create_table(
            "security_verification_requirements",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("requirement_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("assertion_id", sa.String(length=36), sa.ForeignKey("security_assertions.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("subject_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("subject_id", sa.String(length=255), nullable=False, index=True),
            sa.Column("objective", sa.String(length=64), nullable=False, index=True),
            sa.Column("verification_method", sa.String(length=64), nullable=False, server_default="PASSIVE_OBSERVATION"),
            sa.Column("scope", sa.String(length=255), nullable=False, server_default="*"),
            sa.Column("frequency", sa.String(length=32), nullable=False, server_default="ADAPTIVE"),
            sa.Column("frequency_seconds", sa.Float(), nullable=False, server_default="86400.0"),
            sa.Column("trigger", sa.String(length=32), nullable=False, server_default="SCHEDULED"),
            sa.Column("priority", sa.String(length=10), nullable=False, server_default="NORMAL", index=True),
            sa.Column("evidence_required_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 3. security_verification_plans
    if "security_verification_plans" not in existing_tables:
        op.create_table(
            "security_verification_plans",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("plan_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("scope", sa.String(length=255), nullable=False, server_default="*"),
            sa.Column("objectives_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("requirements_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("verification_methods_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("schedule_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("triggers_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("approval_policy_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("safety_policy_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 4. security_verification_requests
    if "security_verification_requests" not in existing_tables:
        op.create_table(
            "security_verification_requests",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("request_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("assertion_id", sa.String(length=36), sa.ForeignKey("security_assertions.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("requirement_id", sa.String(length=36), sa.ForeignKey("security_verification_requirements.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("plan_id", sa.String(length=36), sa.ForeignKey("security_verification_plans.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("subject_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("subject_id", sa.String(length=255), nullable=False, index=True),
            sa.Column("objective", sa.String(length=64), nullable=False, index=True),
            sa.Column("verification_method", sa.String(length=64), nullable=False, server_default="PASSIVE_OBSERVATION"),
            sa.Column("scope", sa.String(length=255), nullable=False, server_default="*"),
            sa.Column("priority", sa.String(length=10), nullable=False, server_default="NORMAL", index=True),
            sa.Column("trigger", sa.String(length=32), nullable=False, server_default="SCHEDULED"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="REQUESTED", index=True),
            sa.Column("approval_required", sa.Boolean(), nullable=False, server_default="0", index=True),
            sa.Column("approved_by", sa.String(length=64), nullable=True),
            sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("requested_by", sa.String(length=64), nullable=False, server_default="system"),
            sa.Column("parameters_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 5. security_verification_results
    if "security_verification_results" not in existing_tables:
        op.create_table(
            "security_verification_results",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("result_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("request_id", sa.String(length=36), sa.ForeignKey("security_verification_requests.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("assertion_id", sa.String(length=36), sa.ForeignKey("security_assertions.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("subject_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("subject_id", sa.String(length=255), nullable=False, index=True),
            sa.Column("objective", sa.String(length=64), nullable=False, index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="CONFIRMED", index=True),
            sa.Column("observed_state_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("expected_state_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("deviations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("has_conflicts", sa.Boolean(), nullable=False, server_default="0", index=True),
            sa.Column("explanation", sa.Text(), nullable=False, server_default=""),
            sa.Column("verified_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 6. security_verification_evidence
    if "security_verification_evidence" not in existing_tables:
        op.create_table(
            "security_verification_evidence",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("evidence_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("result_id", sa.String(length=36), sa.ForeignKey("security_verification_results.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("assertion_id", sa.String(length=36), sa.ForeignKey("security_assertions.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("evidence_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("source", sa.String(length=255), nullable=False),
            sa.Column("collector", sa.String(length=64), nullable=False, server_default="system"),
            sa.Column("integrity_hash", sa.String(length=64), nullable=False, index=True),
            sa.Column("raw_data_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("freshness_status", sa.String(length=32), nullable=False, server_default="FRESH", index=True),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 7. security_verification_reviews
    if "security_verification_reviews" not in existing_tables:
        op.create_table(
            "security_verification_reviews",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("review_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("assertion_id", sa.String(length=36), sa.ForeignKey("security_assertions.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("result_id", sa.String(length=36), sa.ForeignKey("security_verification_results.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("reviewer_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("review_status", sa.String(length=32), nullable=False, server_default="APPROVED", index=True),
            sa.Column("rationale", sa.Text(), nullable=False, server_default=""),
            sa.Column("challenge_details_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )


def downgrade() -> None:
    op.drop_table("security_verification_reviews")
    op.drop_table("security_verification_evidence")
    op.drop_table("security_verification_results")
    op.drop_table("security_verification_requests")
    op.drop_table("security_verification_plans")
    op.drop_table("security_verification_requirements")
    op.drop_table("security_assertions")
