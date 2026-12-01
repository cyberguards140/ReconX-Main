"""Stage 44 — Cross-Source Intelligence Correlation & Unified Relationship Analysis Schema.

Revision ID: p400_35
Revises: p400_34
Create Date: 2026-11-29 04:40:00.000000
"""

from alembic import op
import sqlalchemy as sa

revision = "p400_35"
down_revision = "p400_34"
branch_labels = None
depends_on = None


def _has_table(name: str) -> bool:
    conn = op.get_bind()
    return sa.inspect(conn).has_table(name)


def upgrade() -> None:
    if not _has_table("corr_rules"):
        op.create_table(
            "corr_rules",
            sa.Column("rule_id", sa.String(128), primary_key=True),
            sa.Column("name", sa.String(256), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("category", sa.String(64), nullable=False, index=True),
            sa.Column("relationship_type", sa.String(96), nullable=False, index=True),
            sa.Column("source_types_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("target_types_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("required_fields_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("optional_fields_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("rule_version", sa.String(32), nullable=False, server_default="44.1.0"),
            sa.Column("enabled", sa.Boolean(), nullable=False, server_default="1", index=True),
            sa.Column("execution_cost", sa.String(32), nullable=False, server_default="low"),
            sa.Column("base_confidence", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("time_window_days", sa.Integer(), nullable=False, server_default="90"),
            sa.Column("supported_sources_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("corr_rule_versions"):
        op.create_table(
            "corr_rule_versions",
            sa.Column("version_rec_id", sa.String(64), primary_key=True),
            sa.Column("rule_id", sa.String(128), sa.ForeignKey("corr_rules.rule_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("rule_version", sa.String(32), nullable=False),
            sa.Column("definition_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("fixture_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("rule_id", "rule_version", name="uq_corr_rule_ver"),
        )

    if not _has_table("corr_source_independence"):
        op.create_table(
            "corr_source_independence",
            sa.Column("source_id", sa.String(128), primary_key=True),
            sa.Column("source_type", sa.String(64), nullable=False, index=True),
            sa.Column("upstream_origin", sa.String(128), nullable=False, index=True),
            sa.Column("lineage_chain_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("reliability_weight", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("is_aggregator", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("corr_relationships"):
        op.create_table(
            "corr_relationships",
            sa.Column("relationship_id", sa.String(96), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default", index=True),
            sa.Column("source_canonical_id", sa.String(256), nullable=False, index=True),
            sa.Column("source_entity_type", sa.String(64), nullable=False, index=True),
            sa.Column("source_value", sa.String(2048), nullable=False),
            sa.Column("target_canonical_id", sa.String(256), nullable=False, index=True),
            sa.Column("target_entity_type", sa.String(64), nullable=False, index=True),
            sa.Column("target_value", sa.String(2048), nullable=False),
            sa.Column("relationship_type", sa.String(96), nullable=False, index=True),
            sa.Column("direction", sa.String(32), nullable=False, server_default="DIRECTED"),
            sa.Column("context_key", sa.String(256), nullable=False, server_default="default"),
            sa.Column("epistemic_class", sa.String(48), nullable=False, index=True),
            sa.Column("confidence_score", sa.Float(), nullable=False, index=True),
            sa.Column("confidence_label", sa.String(48), nullable=False, index=True),
            sa.Column("relationship_state", sa.String(48), nullable=False, server_default="active", index=True),
            sa.Column("historical_status", sa.String(48), nullable=False, server_default="newly_discovered", index=True),
            sa.Column("independent_source_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("observation_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("evidence_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("has_conflicts", sa.Boolean(), nullable=False, server_default="0", index=True),
            sa.Column("ownership_implied", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("is_tool_ecosystem", sa.Boolean(), nullable=False, server_default="0", index=True),
            sa.Column("rule_id", sa.String(128), nullable=False, index=True),
            sa.Column("rule_version", sa.String(32), nullable=False, server_default="44.1.0"),
            sa.Column("source_tools_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("explanation", sa.Text(), nullable=False, server_default=""),
            sa.Column("confidence_breakdown_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("attributes_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("contradictions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("first_observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("assessed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
            sa.UniqueConstraint(
                "workspace_id",
                "source_canonical_id",
                "target_canonical_id",
                "relationship_type",
                "direction",
                "context_key",
                name="uq_corr_relationship_identity",
            ),
        )
        op.create_index("ix_corr_rel_ws_src_tgt", "corr_relationships", ["workspace_id", "source_canonical_id", "target_canonical_id"])

    if not _has_table("corr_relationship_evidence"):
        op.create_table(
            "corr_relationship_evidence",
            sa.Column("rel_ev_id", sa.String(64), primary_key=True),
            sa.Column("relationship_id", sa.String(96), sa.ForeignKey("corr_relationships.relationship_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("obs_id", sa.String(128), nullable=False, index=True),
            sa.Column("source_stage", sa.String(64), nullable=False),
            sa.Column("source_tool", sa.String(64), nullable=False, index=True),
            sa.Column("source_provider", sa.String(64), nullable=True),
            sa.Column("upstream_origin", sa.String(128), nullable=False, index=True),
            sa.Column("directness", sa.String(48), nullable=False),
            sa.Column("reliability", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("evidence_ref", sa.String(512), nullable=True),
            sa.Column("evidence_sha256", sa.String(64), nullable=True),
            sa.Column("summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("payload_redacted_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("relationship_id", "obs_id", name="uq_corr_rel_ev_obs"),
        )

    if not _has_table("corr_relationship_assessments"):
        op.create_table(
            "corr_relationship_assessments",
            sa.Column("assessment_id", sa.String(64), primary_key=True),
            sa.Column("relationship_id", sa.String(96), sa.ForeignKey("corr_relationships.relationship_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("rule_id", sa.String(128), nullable=False),
            sa.Column("rule_version", sa.String(32), nullable=False),
            sa.Column("epistemic_class", sa.String(48), nullable=False),
            sa.Column("confidence_score", sa.Float(), nullable=False),
            sa.Column("confidence_label", sa.String(48), nullable=False),
            sa.Column("independent_source_count", sa.Integer(), nullable=False),
            sa.Column("breakdown_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("explanation", sa.Text(), nullable=False),
            sa.Column("assessed_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("corr_conflicts"):
        op.create_table(
            "corr_conflicts",
            sa.Column("conflict_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default", index=True),
            sa.Column("relationship_id", sa.String(96), sa.ForeignKey("corr_relationships.relationship_id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("conflict_kind", sa.String(96), nullable=False, index=True),
            sa.Column("conflicting_field", sa.String(128), nullable=False),
            sa.Column("affected_entities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("observations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("sources_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("timestamps_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("potential_explanations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence_impact", sa.Float(), nullable=False, server_default="-0.2"),
            sa.Column("severity_class", sa.String(48), nullable=False, server_default="medium_divergence", index=True),
            sa.Column("resolution_state", sa.String(48), nullable=False, server_default="open", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("corr_conflict_evidence"):
        op.create_table(
            "corr_conflict_evidence",
            sa.Column("ce_id", sa.String(64), primary_key=True),
            sa.Column("conflict_id", sa.String(64), sa.ForeignKey("corr_conflicts.conflict_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("obs_id", sa.String(128), nullable=False),
            sa.Column("source_name", sa.String(128), nullable=False),
            sa.Column("observed_value", sa.Text(), nullable=False),
            sa.Column("reliability", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("corr_conflict_resolutions"):
        op.create_table(
            "corr_conflict_resolutions",
            sa.Column("resolution_id", sa.String(64), primary_key=True),
            sa.Column("conflict_id", sa.String(64), sa.ForeignKey("corr_conflicts.conflict_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("previous_state", sa.String(48), nullable=False),
            sa.Column("new_state", sa.String(48), nullable=False),
            sa.Column("actor", sa.String(128), nullable=False),
            sa.Column("rationale", sa.Text(), nullable=False),
            sa.Column("reversible", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("rollback_payload_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("corr_historical_states"):
        op.create_table(
            "corr_historical_states",
            sa.Column("history_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("relationship_id", sa.String(96), sa.ForeignKey("corr_relationships.relationship_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("event_type", sa.String(48), nullable=False, index=True),
            sa.Column("previous_state", sa.String(48), nullable=True),
            sa.Column("new_state", sa.String(48), nullable=False),
            sa.Column("previous_confidence", sa.Float(), nullable=True),
            sa.Column("new_confidence", sa.Float(), nullable=False),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("job_id", sa.String(64), nullable=True, index=True),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    if not _has_table("corr_graph_snapshots"):
        op.create_table(
            "corr_graph_snapshots",
            sa.Column("snapshot_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default", index=True),
            sa.Column("node_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("edge_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("relationship_counts_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("edge_digest_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    if not _has_table("corr_jobs"):
        op.create_table(
            "corr_jobs",
            sa.Column("job_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("profile", sa.String(64), nullable=False),
            sa.Column("trigger_mode", sa.String(48), nullable=False, server_default="manual"),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("status", sa.String(32), nullable=False, index=True),
            sa.Column("dry_run", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("cancelled", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("config_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("total_inputs", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("evaluated_rules", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("relationships_created", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("relationships_updated", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("conflicts_detected", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("errors_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("before_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("after_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        )

    if not _has_table("corr_checkpoints"):
        op.create_table(
            "corr_checkpoints",
            sa.Column("ckpt_id", sa.String(64), primary_key=True),
            sa.Column("job_id", sa.String(64), sa.ForeignKey("corr_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("rule_id", sa.String(128), nullable=False),
            sa.Column("batch_index", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("cursor_token", sa.String(256), nullable=True),
            sa.Column("processed_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("corr_errors"):
        op.create_table(
            "corr_errors",
            sa.Column("err_id", sa.String(64), primary_key=True),
            sa.Column("job_id", sa.String(64), sa.ForeignKey("corr_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("rule_id", sa.String(128), nullable=False),
            sa.Column("stage_name", sa.String(64), nullable=False, server_default="correlation"),
            sa.Column("error_type", sa.String(64), nullable=False),
            sa.Column("error_message", sa.Text(), nullable=False),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    for tbl in (
        "corr_errors",
        "corr_checkpoints",
        "corr_jobs",
        "corr_graph_snapshots",
        "corr_historical_states",
        "corr_conflict_resolutions",
        "corr_conflict_evidence",
        "corr_conflicts",
        "corr_relationship_assessments",
        "corr_relationship_evidence",
        "corr_relationships",
        "corr_source_independence",
        "corr_rule_versions",
        "corr_rules",
    ):
        if _has_table(tbl):
            op.drop_table(tbl)
