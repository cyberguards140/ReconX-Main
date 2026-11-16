"""phase_24_security_research_engine

Revision ID: d1e2f3a4b5c6
Revises: c0d1e2f3a4b5
Create Date: 2026-09-08 21:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d1e2f3a4b5c6"
down_revision: str | None = "c0d1e2f3a4b5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. research_observations
    if "research_observations" not in existing_tables:
        op.create_table(
            "research_observations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("session_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("target", sa.String(length=1024), nullable=False, index=True),
            sa.Column("endpoint", sa.String(length=1024), nullable=False, index=True),
            sa.Column("method", sa.String(length=16), nullable=False, server_default="GET", index=True),
            sa.Column("status_code", sa.Integer(), nullable=False, server_default="200", index=True),
            sa.Column("request_headers_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("request_body_snippet", sa.Text(), nullable=False, server_default=""),
            sa.Column("response_headers_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("response_body_snippet", sa.Text(), nullable=False, server_default=""),
            sa.Column("response_body_hash", sa.String(length=64), nullable=False, server_default="", index=True),
            sa.Column("response_length", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("content_type", sa.String(length=128), nullable=False, server_default="text/html", index=True),
            sa.Column("response_time_ms", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("auth_state", sa.String(length=32), nullable=False, server_default="UNAUTHENTICATED", index=True),
            sa.Column("principal_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("role", sa.String(length=64), nullable=True, index=True),
            sa.Column("tenant_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("tags_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 2. research_baselines
    if "research_baselines" not in existing_tables:
        op.create_table(
            "research_baselines",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("endpoint", sa.String(length=1024), nullable=False, index=True),
            sa.Column("method", sa.String(length=16), nullable=False, server_default="GET", index=True),
            sa.Column("auth_state", sa.String(length=32), nullable=False, server_default="UNAUTHENTICATED", index=True),
            sa.Column("expected_status", sa.Integer(), nullable=False, server_default="200"),
            sa.Column("expected_headers_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("structural_hash", sa.String(length=64), nullable=False, server_default=""),
            sa.Column("median_body_length", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("median_response_time_ms", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("sample_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 3. research_comparisons
    if "research_comparisons" not in existing_tables:
        op.create_table(
            "research_comparisons",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("baseline_id", sa.String(length=36), sa.ForeignKey("research_baselines.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("observation_id", sa.String(length=36), sa.ForeignKey("research_observations.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("comparison_type", sa.String(length=50), nullable=False, server_default="PARAMETER_MUTATION", index=True),
            sa.Column("status_changed", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("body_length_ratio", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("content_type_changed", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("reflection_detected", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("error_signature_detected", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("auth_divergence", sa.String(length=32), nullable=False, server_default="NONE", index=True),
            sa.Column("diff_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("structural_diff_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("divergence_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 4. research_parameters
    if "research_parameters" not in existing_tables:
        op.create_table(
            "research_parameters",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("endpoint", sa.String(length=1024), nullable=False, index=True),
            sa.Column("method", sa.String(length=16), nullable=False, server_default="GET", index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("location", sa.String(length=32), nullable=False, server_default="QUERY", index=True),
            sa.Column("param_type", sa.String(length=32), nullable=False, server_default="STRING"),
            sa.Column("classification", sa.String(length=64), nullable=False, server_default="GENERAL", index=True),
            sa.Column("observed_values_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("influences_response", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("influences_authz", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("influences_resource", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("influences_state", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("influences_redirect", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("influence_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 5. research_authorization_states
    if "research_authorization_states" not in existing_tables:
        op.create_table(
            "research_authorization_states",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("principal_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("role", sa.String(length=64), nullable=False, server_default="MEMBER", index=True),
            sa.Column("tenant_id", sa.String(length=64), nullable=False, server_default="DEFAULT", index=True),
            sa.Column("resource_id", sa.String(length=1024), nullable=False, index=True),
            sa.Column("resource_owner_principal_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("resource_owner_tenant_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("endpoint", sa.String(length=1024), nullable=False, index=True),
            sa.Column("action", sa.String(length=64), nullable=False, server_default="READ", index=True),
            sa.Column("access_result", sa.String(length=32), nullable=False, server_default="UNKNOWN", index=True),
            sa.Column("is_cross_principal", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("is_cross_tenant", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("is_privilege_escalation", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("evidence_notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 6. research_state_transitions
    if "research_state_transitions" not in existing_tables:
        op.create_table(
            "research_state_transitions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workflow_name", sa.String(length=255), nullable=False, index=True),
            sa.Column("from_state", sa.String(length=64), nullable=False, index=True),
            sa.Column("action", sa.String(length=128), nullable=False, index=True),
            sa.Column("to_state", sa.String(length=64), nullable=False, index=True),
            sa.Column("endpoint", sa.String(length=1024), nullable=False, server_default=""),
            sa.Column("is_allowed", sa.Boolean(), nullable=False, server_default=sa.text("1")),
            sa.Column("is_expected", sa.Boolean(), nullable=False, server_default=sa.text("1")),
            sa.Column("is_replayable", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("skipped_prerequisites_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 7. research_validation_runs
    if "research_validation_runs" not in existing_tables:
        op.create_table(
            "research_validation_runs",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("hypothesis_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("finding_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("payload_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("target", sa.String(length=1024), nullable=False, index=True),
            sa.Column("endpoint", sa.String(length=1024), nullable=False, index=True),
            sa.Column("safety_checks_passed", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("execution_status", sa.String(length=32), nullable=False, server_default="COMPLETED", index=True),
            sa.Column("confidence", sa.String(length=20), nullable=False, server_default="LOW", index=True),
            sa.Column("is_false_positive", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("false_positive_reasons_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evidence_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("executed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )


def downgrade() -> None:
    op.drop_table("research_validation_runs")
    op.drop_table("research_state_transitions")
    op.drop_table("research_authorization_states")
    op.drop_table("research_parameters")
    op.drop_table("research_comparisons")
    op.drop_table("research_baselines")
    op.drop_table("research_observations")
