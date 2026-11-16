"""phase_11_security_knowledge_graph_and_campaign_intelligence

Revision ID: e1f2a3b4c5d6
Revises: d0e1f2a3b4c5
Create Date: 2026-09-06 22:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e1f2a3b4c5d6"
down_revision: Union[str, Sequence[str], None] = "d0e1f2a3b4c5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    # 1. Create knowledge_objects table
    if "knowledge_objects" not in tables:
        op.create_table(
            "knowledge_objects",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("knowledge_type", sa.String(length=50), nullable=False, server_default="SECURITY", index=True),
            sa.Column("subject", sa.String(length=1024), nullable=False, index=True),
            sa.Column("predicate", sa.String(length=100), nullable=False, index=True),
            sa.Column("object", sa.Text(), nullable=False),
            sa.Column("confidence", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("source", sa.String(length=100), nullable=False, server_default="DISCOVERY", index=True),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("first_observed_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("last_observed_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("observation_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("validity_interval_sec", sa.Integer(), nullable=False, server_default="604800"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("provenance_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index("ix_knowledge_objects_proj_subj", "knowledge_objects", ["project_id", "subject"])
        op.create_index("ix_knowledge_objects_proj_type", "knowledge_objects", ["project_id", "knowledge_type"])

    # 2. Create security_patterns table
    if "security_patterns" not in tables:
        op.create_table(
            "security_patterns",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("pattern_type", sa.String(length=50), nullable=False, server_default="ENDPOINT_BEHAVIOR", index=True),
            sa.Column("indicators_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("occurrences_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("confidence", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("affected_entities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="OBSERVED", index=True),
            sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )

    # 3. Create knowledge_conflicts table
    if "knowledge_conflicts" not in tables:
        op.create_table(
            "knowledge_conflicts",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("knowledge_id_a", sa.String(length=36), sa.ForeignKey("knowledge_objects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("knowledge_id_b", sa.String(length=36), sa.ForeignKey("knowledge_objects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("conflict_type", sa.String(length=50), nullable=False, server_default="PROPERTY_MISMATCH", index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="DETECTED", index=True),
            sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )

    # 4. Create knowledge_snapshots table
    if "knowledge_snapshots" not in tables:
        op.create_table(
            "knowledge_snapshots",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("snapshot_type", sa.String(length=50), nullable=False, server_default="PERIODIC", index=True),
            sa.Column("entities_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("relationships_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("findings_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("hypotheses_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("stats_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("summary_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )

    # 5. Create campaign_plans table
    if "campaign_plans" not in tables:
        op.create_table(
            "campaign_plans",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("campaign_id", sa.String(length=36), sa.ForeignKey("security_campaigns.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("plan_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="DRAFT", index=True),
            sa.Column("recommended_workflow", sa.String(length=100), nullable=False, server_default="full_security_audit"),
            sa.Column("estimated_cost", sa.String(length=50), nullable=False, server_default="MEDIUM"),
            sa.Column("expected_value", sa.String(length=50), nullable=False, server_default="HIGH"),
            sa.Column("approval_required", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )


def downgrade() -> None:
    op.drop_table("campaign_plans")
    op.drop_table("knowledge_snapshots")
    op.drop_table("knowledge_conflicts")
    op.drop_table("security_patterns")
    op.drop_table("knowledge_objects")
