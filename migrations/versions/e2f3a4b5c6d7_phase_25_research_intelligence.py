"""phase_25_research_intelligence

Revision ID: e2f3a4b5c6d7
Revises: d1e2f3a4b5c6
Create Date: 2026-09-08 21:15:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e2f3a4b5c6d7"
down_revision: str | None = "d1e2f3a4b5c6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_research_insights
    if "security_research_insights" not in existing_tables:
        op.create_table(
            "security_research_insights",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("session_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("type", sa.String(length=64), nullable=False, server_default="NOVEL_BEHAVIOR", index=True),
            sa.Column("title", sa.String(length=512), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("subject_entities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("related_entities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("observation_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("hypothesis_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("novelty_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("research_value_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("chain_potential_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("reproducibility_score", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="DISCOVERED", index=True),
            sa.Column("last_observed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 2. security_invariants
    if "security_invariants" not in existing_tables:
        op.create_table(
            "security_invariants",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("subject", sa.String(length=255), nullable=False, index=True),
            sa.Column("predicate", sa.String(length=128), nullable=False, index=True),
            sa.Column("expected_relation", sa.Text(), nullable=False),
            sa.Column("observed_relation", sa.Text(), nullable=False, server_default=""),
            sa.Column("scope", sa.String(length=255), nullable=False, server_default="GLOBAL", index=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("observation_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PROPOSED", index=True),
            sa.Column("first_observed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("last_observed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 3. research_parameter_interactions
    if "research_parameter_interactions" not in existing_tables:
        op.create_table(
            "research_parameter_interactions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("endpoint", sa.String(length=1024), nullable=False, index=True),
            sa.Column("method", sa.String(length=16), nullable=False, server_default="GET", index=True),
            sa.Column("parameters_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("baseline_behavior", sa.Text(), nullable=False, server_default=""),
            sa.Column("variant_behavior", sa.Text(), nullable=False, server_default=""),
            sa.Column("interaction_type", sa.String(length=64), nullable=False, server_default="PRECEDENCE", index=True),
            sa.Column("novelty_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 4. research_anomaly_clusters
    if "research_anomaly_clusters" not in existing_tables:
        op.create_table(
            "research_anomaly_clusters",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("title", sa.String(length=255), nullable=False, index=True),
            sa.Column("representative_observation_id", sa.String(length=36), nullable=True),
            sa.Column("observation_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("behavioral_signature", sa.String(length=128), nullable=False, index=True),
            sa.Column("cluster_confidence", sa.Float(), nullable=False, server_default="0.7"),
            sa.Column("novelty_score", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("research_value", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("member_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 5. research_gaps
    if "research_gaps" not in existing_tables:
        op.create_table(
            "research_gaps",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("target", sa.String(length=1024), nullable=False, index=True),
            sa.Column("gap_type", sa.String(length=64), nullable=False, server_default="UNTESTED_SECURITY_BOUNDARY", index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("priority", sa.String(length=20), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 6. research_experiments
    if "research_experiments" not in existing_tables:
        op.create_table(
            "research_experiments",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("session_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("objective", sa.Text(), nullable=False),
            sa.Column("hypothesis_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("target", sa.String(length=1024), nullable=False, index=True),
            sa.Column("endpoint", sa.String(length=1024), nullable=False, index=True),
            sa.Column("variables_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("mutations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("expected_outcomes_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("stop_conditions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("request_budget", sa.Integer(), nullable=False, server_default="10"),
            sa.Column("requests_sent", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="DESIGNED", index=True),
            sa.Column("result_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("reproducibility_data_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 7. research_chains
    if "research_chains" not in existing_tables:
        op.create_table(
            "research_chains",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("title", sa.String(length=512), nullable=False, index=True),
            sa.Column("target", sa.String(length=1024), nullable=False, index=True),
            sa.Column("steps_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("chain_potential_score", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("exploitability_assessment", sa.String(length=32), nullable=False, server_default="MODERATE", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="HYPOTHETICAL", index=True),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 8. research_strategy_metrics
    if "research_strategy_metrics" not in existing_tables:
        op.create_table(
            "research_strategy_metrics",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("strategy_name", sa.String(length=128), nullable=False, index=True),
            sa.Column("target_type", sa.String(length=64), nullable=False, server_default="REST_API", index=True),
            sa.Column("experiments_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("useful_observations_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("validated_findings_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("false_positives_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_requests", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("strategy_value", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 9. research_corpus_items
    if "research_corpus_items" not in existing_tables:
        op.create_table(
            "research_corpus_items",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("pattern_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("technology_stack", sa.String(length=128), nullable=False, server_default="GENERIC", index=True),
            sa.Column("behavior_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("anonymized_payload_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("provenance", sa.String(length=255), nullable=False, server_default="INTERNAL_RESEARCH"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.7"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )


def downgrade() -> None:
    op.drop_table("research_corpus_items")
    op.drop_table("research_strategy_metrics")
    op.drop_table("research_chains")
    op.drop_table("research_experiments")
    op.drop_table("research_gaps")
    op.drop_table("research_anomaly_clusters")
    op.drop_table("research_parameter_interactions")
    op.drop_table("security_invariants")
    op.drop_table("security_research_insights")
