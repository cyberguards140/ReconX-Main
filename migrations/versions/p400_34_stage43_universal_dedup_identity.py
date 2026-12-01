"""Stage 43 — Universal Deduplication Engine & Intelligence Record Identity Management Schema.

Revision ID: p400_34
Revises: p400_33
Create Date: 2026-11-29 04:08:00.000000
"""

from alembic import op
import sqlalchemy as sa

revision = "p400_34"
down_revision = "p400_33"
branch_labels = None
depends_on = None


def _has_table(name: str) -> bool:
    conn = op.get_bind()
    return sa.inspect(conn).has_table(name)


def upgrade() -> None:
    if not _has_table("dedup_normalization_rules"):
        op.create_table(
            "dedup_normalization_rules",
            sa.Column("rule_id", sa.String(128), primary_key=True),
            sa.Column("entity_type", sa.String(64), nullable=False, index=True),
            sa.Column("normalizer_version", sa.String(32), nullable=False),
            sa.Column("case_policy", sa.String(32), nullable=False, server_default="lowercase"),
            sa.Column("defaults_policy", sa.String(64), nullable=False, server_default="preserve_unknown"),
            sa.Column("distinguishing_fields_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("optional_fields_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("ambiguity_rules_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("active", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("dedup_canonical_entities"):
        op.create_table(
            "dedup_canonical_entities",
            sa.Column("canonical_id", sa.String(256), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default", index=True),
            sa.Column("entity_type", sa.String(64), nullable=False, index=True),
            sa.Column("canonical_key", sa.String(512), nullable=False, index=True),
            sa.Column("canonical_value", sa.String(2048), nullable=False),
            sa.Column("display_value", sa.String(2048), nullable=False),
            sa.Column("normalized_attributes_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("identity_confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("distinct_source_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("observation_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("evidence_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("agreement_state", sa.String(32), nullable=False, server_default="corroborated"),
            sa.Column("has_conflicts", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("normalizer_version", sa.String(32), nullable=False, server_default="43.1.0"),
            sa.Column("status", sa.String(32), nullable=False, server_default="active", index=True),
            sa.Column("survivor_of_id", sa.String(256), nullable=True, index=True),
            sa.Column("first_observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("workspace_id", "entity_type", "canonical_key", name="uq_dedup_ws_type_key"),
        )
        op.create_index("ix_dedup_ce_ws_type_val", "dedup_canonical_entities", ["workspace_id", "entity_type"])

    if not _has_table("dedup_raw_observations"):
        op.create_table(
            "dedup_raw_observations",
            sa.Column("raw_obs_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default", index=True),
            sa.Column("source_stage", sa.String(64), nullable=False, index=True),
            sa.Column("source_tool", sa.String(64), nullable=False, index=True),
            sa.Column("source_provider", sa.String(64), nullable=True, index=True),
            sa.Column("source_record_id", sa.String(256), nullable=True, index=True),
            sa.Column("entity_type", sa.String(64), nullable=False, index=True),
            sa.Column("raw_value", sa.Text(), nullable=False),
            sa.Column("raw_payload_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("evidence_ref", sa.String(512), nullable=True),
            sa.Column("evidence_sha256", sa.String(64), nullable=True, index=True),
            sa.Column("original_confidence", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("is_immutable", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_dedup_raw_ws_source", "dedup_raw_observations", ["workspace_id", "source_tool", "source_record_id"])

    if not _has_table("dedup_normalized_identities"):
        op.create_table(
            "dedup_normalized_identities",
            sa.Column("norm_id", sa.String(64), primary_key=True),
            sa.Column("raw_obs_id", sa.String(64), sa.ForeignKey("dedup_raw_observations.raw_obs_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("entity_type", sa.String(64), nullable=False, index=True),
            sa.Column("original_value", sa.Text(), nullable=False),
            sa.Column("normalized_value", sa.Text(), nullable=False),
            sa.Column("canonical_key", sa.String(512), nullable=False, index=True),
            sa.Column("comparison_key", sa.String(512), nullable=False, index=True),
            sa.Column("content_hash", sa.String(64), nullable=True, index=True),
            sa.Column("normalizer_version", sa.String(32), nullable=False),
            sa.Column("norm_status", sa.String(32), nullable=False, index=True),
            sa.Column("norm_confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("error_reason", sa.Text(), nullable=True),
            sa.Column("distinguishing_attrs_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("normalized_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("dedup_identity_aliases"):
        op.create_table(
            "dedup_identity_aliases",
            sa.Column("alias_id", sa.String(64), primary_key=True),
            sa.Column("canonical_id", sa.String(256), sa.ForeignKey("dedup_canonical_entities.canonical_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("entity_type", sa.String(64), nullable=False),
            sa.Column("alias_key", sa.String(512), nullable=False, index=True),
            sa.Column("alias_value", sa.String(2048), nullable=False),
            sa.Column("alias_kind", sa.String(64), nullable=False, server_default="variant"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("workspace_id", "canonical_id", "alias_key", name="uq_dedup_alias_key"),
        )

    if not _has_table("dedup_entity_associations"):
        op.create_table(
            "dedup_entity_associations",
            sa.Column("assoc_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("raw_obs_id", sa.String(64), sa.ForeignKey("dedup_raw_observations.raw_obs_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("canonical_id", sa.String(256), sa.ForeignKey("dedup_canonical_entities.canonical_id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("association_state", sa.String(32), nullable=False, index=True),
            sa.Column("match_category", sa.String(32), nullable=False, index=True),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("decision_id", sa.String(64), nullable=True, index=True),
            sa.Column("is_current", sa.Boolean(), nullable=False, server_default="1", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("dedup_association_history"):
        op.create_table(
            "dedup_association_history",
            sa.Column("hist_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("assoc_id", sa.String(64), nullable=False, index=True),
            sa.Column("raw_obs_id", sa.String(64), nullable=False, index=True),
            sa.Column("from_canonical_id", sa.String(256), nullable=True),
            sa.Column("to_canonical_id", sa.String(256), nullable=True),
            sa.Column("action", sa.String(64), nullable=False, index=True),
            sa.Column("actor", sa.String(64), nullable=False, server_default="system"),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("reversible_payload_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("dedup_duplicate_candidates"):
        op.create_table(
            "dedup_duplicate_candidates",
            sa.Column("cand_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("entity_type", sa.String(64), nullable=False, index=True),
            sa.Column("left_canonical_id", sa.String(256), sa.ForeignKey("dedup_canonical_entities.canonical_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("right_canonical_id", sa.String(256), sa.ForeignKey("dedup_canonical_entities.canonical_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("match_category", sa.String(32), nullable=False, index=True),
            sa.Column("confidence_score", sa.Float(), nullable=False),
            sa.Column("matching_fields_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("differing_fields_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evidence_summary_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("recommended_action", sa.String(64), nullable=False),
            sa.Column("explanation", sa.Text(), nullable=False),
            sa.Column("review_status", sa.String(32), nullable=False, server_default="pending", index=True),
            sa.Column("reviewed_by", sa.String(64), nullable=True),
            sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("dedup_match_evaluations"):
        op.create_table(
            "dedup_match_evaluations",
            sa.Column("eval_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("raw_obs_id", sa.String(64), sa.ForeignKey("dedup_raw_observations.raw_obs_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("candidate_canonical_id", sa.String(256), nullable=True, index=True),
            sa.Column("match_strategy", sa.String(32), nullable=False),
            sa.Column("match_category", sa.String(32), nullable=False, index=True),
            sa.Column("compared_fields_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("matching_fields_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("differing_fields_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("missing_fields_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("rules_applied_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("normalizer_version", sa.String(32), nullable=False),
            sa.Column("confidence_score", sa.Float(), nullable=False),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("dedup_decisions"):
        op.create_table(
            "dedup_decisions",
            sa.Column("decision_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("raw_obs_id", sa.String(64), nullable=True, index=True),
            sa.Column("canonical_id", sa.String(256), nullable=True, index=True),
            sa.Column("decision_type", sa.String(64), nullable=False, index=True),
            sa.Column("match_category", sa.String(32), nullable=False),
            sa.Column("confidence_score", sa.Float(), nullable=False),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("confirmation_required", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("confirmed_by", sa.String(64), nullable=True),
            sa.Column("reversible", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("rollback_payload_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("decided_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("dedup_identity_conflicts"):
        op.create_table(
            "dedup_identity_conflicts",
            sa.Column("conflict_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("entity_type", sa.String(64), nullable=False, index=True),
            sa.Column("canonical_id", sa.String(256), nullable=True, index=True),
            sa.Column("raw_obs_id_a", sa.String(64), nullable=False, index=True),
            sa.Column("raw_obs_id_b", sa.String(64), nullable=False, index=True),
            sa.Column("conflicting_field", sa.String(128), nullable=False),
            sa.Column("value_a", sa.Text(), nullable=False),
            sa.Column("value_b", sa.Text(), nullable=False),
            sa.Column("source_a", sa.String(64), nullable=False),
            sa.Column("source_b", sa.String(64), nullable=False),
            sa.Column("resolution_status", sa.String(32), nullable=False, server_default="open", index=True),
            sa.Column("explanation", sa.Text(), nullable=False),
            sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("dedup_reconciliation_jobs"):
        op.create_table(
            "dedup_reconciliation_jobs",
            sa.Column("job_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("profile", sa.String(64), nullable=False),
            sa.Column("status", sa.String(32), nullable=False, index=True),
            sa.Column("dry_run", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("config_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("total_scanned", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("exact_merged", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("structured_merged", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("candidates_created", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("conflicts_flagged", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("failed_normalizations", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("errors_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("before_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("after_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("cancelled", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        )

    if not _has_table("dedup_reconciliation_checkpoints"):
        op.create_table(
            "dedup_reconciliation_checkpoints",
            sa.Column("ckpt_id", sa.String(64), primary_key=True),
            sa.Column("job_id", sa.String(64), sa.ForeignKey("dedup_reconciliation_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("source_stage", sa.String(64), nullable=False),
            sa.Column("batch_index", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("last_cursor", sa.String(256), nullable=True),
            sa.Column("processed_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("dedup_reconciliation_errors"):
        op.create_table(
            "dedup_reconciliation_errors",
            sa.Column("err_id", sa.String(64), primary_key=True),
            sa.Column("job_id", sa.String(64), sa.ForeignKey("dedup_reconciliation_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("raw_obs_id", sa.String(64), nullable=True),
            sa.Column("source_stage", sa.String(64), nullable=False),
            sa.Column("error_type", sa.String(64), nullable=False),
            sa.Column("error_message", sa.Text(), nullable=False),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("dedup_graph_references"):
        op.create_table(
            "dedup_graph_references",
            sa.Column("ref_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("canonical_id", sa.String(256), sa.ForeignKey("dedup_canonical_entities.canonical_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("graph_node_id", sa.String(256), nullable=False, index=True),
            sa.Column("source_canonical_id", sa.String(256), nullable=False, index=True),
            sa.Column("target_canonical_id", sa.String(256), nullable=False, index=True),
            sa.Column("relationship_type", sa.String(64), nullable=False, index=True),
            sa.Column("direction", sa.String(32), nullable=False, server_default="DIRECTED"),
            sa.Column("context_key", sa.String(256), nullable=False, server_default="default"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("last_reconciled_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint(
                "workspace_id", "source_canonical_id", "target_canonical_id", "relationship_type", "direction", "context_key",
                name="uq_dedup_graph_edge_identity",
            ),
        )


def downgrade() -> None:
    for tbl in (
        "dedup_graph_references",
        "dedup_reconciliation_errors",
        "dedup_reconciliation_checkpoints",
        "dedup_reconciliation_jobs",
        "dedup_identity_conflicts",
        "dedup_decisions",
        "dedup_match_evaluations",
        "dedup_duplicate_candidates",
        "dedup_association_history",
        "dedup_entity_associations",
        "dedup_identity_aliases",
        "dedup_normalized_identities",
        "dedup_raw_observations",
        "dedup_canonical_entities",
        "dedup_normalization_rules",
    ):
        if _has_table(tbl):
            op.drop_table(tbl)
