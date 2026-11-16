"""phase_37_security_knowledge_learning

Revision ID: q4e5f6a7b8c9
Revises: p3d4e5f6a7b8
Create Date: 2026-09-12 17:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "q4e5f6a7b8c9"
down_revision: str | None = "p3d4e5f6a7b8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_knowledge
    if "security_knowledge" not in existing_tables:
        op.create_table(
            "security_knowledge",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("knowledge_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("knowledge_type", sa.String(length=50), nullable=False, server_default="PATTERN", index=True),
            sa.Column("subject_type", sa.String(length=50), nullable=False, index=True),
            sa.Column("subject_id", sa.String(length=255), nullable=False, index=True),
            sa.Column("statement", sa.String(length=1024), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("reasoning_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("source_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("support_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("contradiction_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("source_diversity_score", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("quality_score", sa.Float(), nullable=False, server_default="0.7"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("supporting_observations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("contradicting_observations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("first_observed_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("last_observed_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("valid_from", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("valid_until", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("freshness_status", sa.String(length=32), nullable=False, server_default="CURRENT", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACCEPTED", index=True),
            sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("accepted_by", sa.String(length=64), nullable=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 2. security_knowledge_candidates
    if "security_knowledge_candidates" not in existing_tables:
        op.create_table(
            "security_knowledge_candidates",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("candidate_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("candidate_type", sa.String(length=50), nullable=False, server_default="PATTERN", index=True),
            sa.Column("subject_type", sa.String(length=50), nullable=False, index=True),
            sa.Column("subject_id", sa.String(length=255), nullable=False, index=True),
            sa.Column("proposed_statement", sa.String(length=1024), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("reasoning_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("support_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("contradiction_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("source_diversity_score", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("supporting_observations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("contradicting_observations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="DETECTED", index=True),
            sa.Column("reviewed_by", sa.String(length=64), nullable=True),
            sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("review_notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("accepted_knowledge_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 3. security_knowledge_relationships
    if "security_knowledge_relationships" not in existing_tables:
        op.create_table(
            "security_knowledge_relationships",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("relationship_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("source_knowledge_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("target_knowledge_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("relationship_type", sa.String(length=50), nullable=False, server_default="CORRELATES_WITH", index=True),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("support_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("contradiction_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("sample_size", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("temporal_interval_seconds", sa.Float(), nullable=True),
            sa.Column("first_observed_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("last_observed_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("causal_statement", sa.String(length=1024), nullable=False, server_default="Observed correlation without proven causality"),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 4. security_knowledge_versions
    if "security_knowledge_versions" not in existing_tables:
        op.create_table(
            "security_knowledge_versions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("version_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("knowledge_id", sa.String(length=36), sa.ForeignKey("security_knowledge.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("version_number", sa.Integer(), nullable=False, index=True),
            sa.Column("statement", sa.String(length=1024), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="MEDIUM"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACCEPTED"),
            sa.Column("diff_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_by", sa.String(length=64), nullable=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 5. security_pattern_observations
    if "security_pattern_observations" not in existing_tables:
        op.create_table(
            "security_pattern_observations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("observation_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("pattern_id", sa.String(length=36), sa.ForeignKey("security_patterns.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("source_event_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("source_event_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("affected_entity_id", sa.String(length=255), nullable=False, index=True),
            sa.Column("observation_data_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("is_contradiction", sa.Boolean(), nullable=False, server_default=sa.text("0"), index=True),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 6. security_learning_runs
    if "security_learning_runs" not in existing_tables:
        op.create_table(
            "security_learning_runs",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("run_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("run_type", sa.String(length=50), nullable=False, server_default="FULL_CYCLE", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="COMPLETED", index=True),
            sa.Column("events_processed", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("candidates_generated", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("patterns_detected", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("knowledge_updated", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("contradictions_detected", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("duration_ms", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("checkpoint_event_id", sa.String(length=64), nullable=True),
            sa.Column("metrics_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 7. security_learning_checkpoints
    if "security_learning_checkpoints" not in existing_tables:
        op.create_table(
            "security_learning_checkpoints",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("checkpoint_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("checkpoint_type", sa.String(length=50), nullable=False, server_default="EVENT_STREAM", index=True),
            sa.Column("last_processed_event_id", sa.String(length=64), nullable=True),
            sa.Column("last_processed_timestamp", sa.DateTime(timezone=True), nullable=True),
            sa.Column("knowledge_version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("pattern_version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 8. Extend security_patterns columns if missing
    if "security_patterns" in existing_tables:
        cols = {c["name"] for c in insp.get_columns("security_patterns")}
        with op.batch_alter_table("security_patterns") as batch_op:
            if "organization_id" not in cols:
                batch_op.add_column(sa.Column("organization_id", sa.String(length=36), nullable=True, index=True))
            if "conditions_json" not in cols:
                batch_op.add_column(sa.Column("conditions_json", sa.Text(), nullable=False, server_default="[]"))
            if "contradiction_count" not in cols:
                batch_op.add_column(sa.Column("contradiction_count", sa.Integer(), nullable=False, server_default="0"))
            if "support_count" not in cols:
                batch_op.add_column(sa.Column("support_count", sa.Integer(), nullable=False, server_default="1"))
            if "verification_method" not in cols:
                batch_op.add_column(sa.Column("verification_method", sa.String(length=64), nullable=True))
            if "version" not in cols:
                batch_op.add_column(sa.Column("version", sa.Integer(), nullable=False, server_default="1"))
            if "metadata_json" not in cols:
                batch_op.add_column(sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"))


def downgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    for t in [
        "security_learning_checkpoints",
        "security_learning_runs",
        "security_pattern_observations",
        "security_knowledge_versions",
        "security_knowledge_relationships",
        "security_knowledge_candidates",
        "security_knowledge",
    ]:
        if t in existing_tables:
            op.drop_table(t)
