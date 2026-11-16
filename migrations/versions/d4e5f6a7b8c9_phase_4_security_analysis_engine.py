"""phase_4_security_analysis_engine

Revision ID: d4e5f6a7b8c9
Revises: c3d4e5f6a8b9
Create Date: 2026-09-05 16:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, Sequence[str], None] = "c3d4e5f6a8b9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    # 1. analysis_sessions
    if "analysis_sessions" not in tables:
        op.create_table(
            "analysis_sessions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("profile", sa.String(length=32), nullable=False, server_default="PASSIVE"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="CREATED"),
            sa.Column("rules_enabled_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("summary_json", sa.Text(), nullable=True),
            sa.Column("error", sa.Text(), nullable=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_analysis_sessions_project_id", "analysis_sessions", ["project_id"], unique=False)
        op.create_index("ix_analysis_sessions_status", "analysis_sessions", ["status"], unique=False)
        op.create_index("ix_analysis_sessions_profile", "analysis_sessions", ["profile"], unique=False)

    # 2. security_findings
    if "security_findings" not in tables:
        op.create_table(
            "security_findings",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "analysis_id",
                sa.String(length=36),
                sa.ForeignKey("analysis_sessions.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("rule_id", sa.String(length=100), nullable=False),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("summary", sa.Text(), nullable=False),
            sa.Column("category", sa.String(length=50), nullable=False),
            sa.Column("severity", sa.String(length=20), nullable=False, server_default="INFO"),
            sa.Column("confidence", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("status", sa.String(length=30), nullable=False, server_default="DISCOVERED"),
            sa.Column("affected_origin", sa.String(length=2048), nullable=False),
            sa.Column("affected_endpoint", sa.String(length=2048), nullable=False),
            sa.Column("http_method", sa.String(length=16), nullable=False, server_default="GET"),
            sa.Column("parameter", sa.String(length=255), nullable=True),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("impact", sa.Text(), nullable=False, server_default=""),
            sa.Column("manual_verification", sa.Text(), nullable=False, server_default=""),
            sa.Column("remediation_guidance", sa.Text(), nullable=False, server_default=""),
            sa.Column("fingerprint", sa.String(length=64), nullable=False),
            sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("suppressed", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("resolved", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("project_id", "fingerprint", name="uq_security_findings_project_fingerprint"),
        )
        op.create_index("ix_security_findings_project_id", "security_findings", ["project_id"], unique=False)
        op.create_index("ix_security_findings_analysis_id", "security_findings", ["analysis_id"], unique=False)
        op.create_index("ix_security_findings_rule_id", "security_findings", ["rule_id"], unique=False)
        op.create_index("ix_security_findings_category", "security_findings", ["category"], unique=False)
        op.create_index("ix_security_findings_severity", "security_findings", ["severity"], unique=False)
        op.create_index("ix_security_findings_confidence", "security_findings", ["confidence"], unique=False)
        op.create_index("ix_security_findings_status", "security_findings", ["status"], unique=False)
        op.create_index("ix_security_findings_fingerprint", "security_findings", ["fingerprint"], unique=False)

    # 3. security_indicators
    if "security_indicators" not in tables:
        op.create_table(
            "security_indicators",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "analysis_id",
                sa.String(length=36),
                sa.ForeignKey("analysis_sessions.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("rule_id", sa.String(length=100), nullable=False),
            sa.Column(
                "endpoint_id",
                sa.String(length=36),
                sa.ForeignKey("web_endpoints.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column(
                "parameter_id",
                sa.String(length=36),
                sa.ForeignKey("web_parameters.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("indicator_type", sa.String(length=50), nullable=False),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("evidence_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("confidence", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_security_indicators_project_id", "security_indicators", ["project_id"], unique=False)
        op.create_index("ix_security_indicators_analysis_id", "security_indicators", ["analysis_id"], unique=False)
        op.create_index("ix_security_indicators_rule_id", "security_indicators", ["rule_id"], unique=False)
        op.create_index("ix_security_indicators_endpoint_id", "security_indicators", ["endpoint_id"], unique=False)
        op.create_index("ix_security_indicators_indicator_type", "security_indicators", ["indicator_type"], unique=False)

    # 4. security_candidates
    if "security_candidates" not in tables:
        op.create_table(
            "security_candidates",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "analysis_id",
                sa.String(length=36),
                sa.ForeignKey("analysis_sessions.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("rule_id", sa.String(length=100), nullable=False),
            sa.Column(
                "finding_id",
                sa.String(length=36),
                sa.ForeignKey("security_findings.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("status", sa.String(length=30), nullable=False, server_default="PENDING"),
            sa.Column("hypothesis", sa.Text(), nullable=False),
            sa.Column("verification_strategy", sa.Text(), nullable=False),
            sa.Column("confidence", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_security_candidates_project_id", "security_candidates", ["project_id"], unique=False)
        op.create_index("ix_security_candidates_analysis_id", "security_candidates", ["analysis_id"], unique=False)
        op.create_index("ix_security_candidates_finding_id", "security_candidates", ["finding_id"], unique=False)
        op.create_index("ix_security_candidates_status", "security_candidates", ["status"], unique=False)

    # 5. security_verifications
    if "security_verifications" not in tables:
        op.create_table(
            "security_verifications",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "analysis_id",
                sa.String(length=36),
                sa.ForeignKey("analysis_sessions.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "candidate_id",
                sa.String(length=36),
                sa.ForeignKey("security_candidates.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("request_url", sa.String(length=2048), nullable=False),
            sa.Column("method", sa.String(length=16), nullable=False, server_default="GET"),
            sa.Column("verification_type", sa.String(length=50), nullable=False),
            sa.Column("outcome", sa.String(length=30), nullable=False, server_default="INCONCLUSIVE"),
            sa.Column("evidence_summary", sa.Text(), nullable=False),
            sa.Column("response_status", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_security_verifications_analysis_id", "security_verifications", ["analysis_id"], unique=False)
        op.create_index("ix_security_verifications_candidate_id", "security_verifications", ["candidate_id"], unique=False)
        op.create_index("ix_security_verifications_outcome", "security_verifications", ["outcome"], unique=False)

    # 6. security_evidence
    if "security_evidence" not in tables:
        op.create_table(
            "security_evidence",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "finding_id",
                sa.String(length=36),
                sa.ForeignKey("security_findings.id", ondelete="CASCADE"),
                nullable=True,
            ),
            sa.Column(
                "candidate_id",
                sa.String(length=36),
                sa.ForeignKey("security_candidates.id", ondelete="CASCADE"),
                nullable=True,
            ),
            sa.Column("evidence_type", sa.String(length=50), nullable=False),
            sa.Column("source", sa.String(length=255), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("sanitized_content", sa.Text(), nullable=False),
            sa.Column("confidence", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_security_evidence_finding_id", "security_evidence", ["finding_id"], unique=False)
        op.create_index("ix_security_evidence_candidate_id", "security_evidence", ["candidate_id"], unique=False)
        op.create_index("ix_security_evidence_evidence_type", "security_evidence", ["evidence_type"], unique=False)


def downgrade() -> None:
    op.drop_table("security_evidence")
    op.drop_table("security_verifications")
    op.drop_table("security_candidates")
    op.drop_table("security_indicators")
    op.drop_table("security_findings")
    op.drop_table("analysis_sessions")
