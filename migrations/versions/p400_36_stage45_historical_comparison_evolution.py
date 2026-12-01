"""Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Schema.

Revision ID: p400_36
Revises: p400_35
Create Date: 2026-11-29 12:46:00.000000
"""

from alembic import op
import sqlalchemy as sa

revision = "p400_36"
down_revision = "p400_35"
branch_labels = None
depends_on = None


def _has_table(name: str) -> bool:
    conn = op.get_bind()
    return sa.inspect(conn).has_table(name)


def upgrade() -> None:
    if not _has_table("hist_snapshots"):
        op.create_table(
            "hist_snapshots",
            sa.Column("snapshot_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default", index=True),
            sa.Column("collection_id", sa.String(128), nullable=True, index=True),
            sa.Column("execution_id", sa.String(128), nullable=True, index=True),
            sa.Column("collection_started_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("collection_ended_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("source_tools_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("external_providers_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("enabled_stages_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("enabled_capabilities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("collection_status", sa.String(48), nullable=False, server_default="completed"),
            sa.Column("scope_definition_ref", sa.String(256), nullable=False, server_default="default"),
            sa.Column("completeness_state", sa.String(48), nullable=False, server_default="complete", index=True),
            sa.Column("is_reconstructed", sa.Boolean(), nullable=False, server_default="0", index=True),
            sa.Column("errors_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("missing_sources_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("unavailable_tools_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("rate_limited_providers_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("disabled_stages_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("timed_out_sources_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("observation_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("entity_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("relationship_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("schema_version", sa.String(32), nullable=False, server_default="45.1.0"),
            sa.Column("provenance_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("content_digest", sa.String(64), nullable=True, index=True),
        )

    if not _has_table("hist_snapshot_entities"):
        op.create_table(
            "hist_snapshot_entities",
            sa.Column("se_id", sa.String(64), primary_key=True),
            sa.Column("snapshot_id", sa.String(64), sa.ForeignKey("hist_snapshots.snapshot_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("canonical_id", sa.String(256), nullable=False, index=True),
            sa.Column("entity_type", sa.String(64), nullable=False, index=True),
            sa.Column("canonical_value", sa.String(2048), nullable=False),
            sa.Column("presence_state", sa.String(48), nullable=False, server_default="present"),
            sa.Column("attributes_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("content_hash", sa.String(128), nullable=True, index=True),
            sa.Column("content_algorithm", sa.String(32), nullable=True),
            sa.Column("content_metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("source_tools_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.85"),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("obs_ref_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.UniqueConstraint("snapshot_id", "canonical_id", name="uq_hist_snap_ent"),
        )

    if not _has_table("hist_snapshot_relationships"):
        op.create_table(
            "hist_snapshot_relationships",
            sa.Column("sr_id", sa.String(64), primary_key=True),
            sa.Column("snapshot_id", sa.String(64), sa.ForeignKey("hist_snapshots.snapshot_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("relationship_id", sa.String(96), nullable=False, index=True),
            sa.Column("source_canonical_id", sa.String(256), nullable=False, index=True),
            sa.Column("source_value", sa.String(1024), nullable=False),
            sa.Column("target_canonical_id", sa.String(256), nullable=False, index=True),
            sa.Column("target_value", sa.String(1024), nullable=False),
            sa.Column("relationship_type", sa.String(96), nullable=False, index=True),
            sa.Column("epistemic_class", sa.String(48), nullable=False),
            sa.Column("confidence_score", sa.Float(), nullable=False),
            sa.Column("independent_source_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("state", sa.String(48), nullable=False, server_default="active"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.UniqueConstraint("snapshot_id", "relationship_id", name="uq_hist_snap_rel"),
        )

    if not _has_table("hist_snapshot_sources"):
        op.create_table(
            "hist_snapshot_sources",
            sa.Column("ss_id", sa.String(64), primary_key=True),
            sa.Column("snapshot_id", sa.String(64), sa.ForeignKey("hist_snapshots.snapshot_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("source_name", sa.String(128), nullable=False, index=True),
            sa.Column("source_kind", sa.String(32), nullable=False),
            sa.Column("source_version", sa.String(64), nullable=True),
            sa.Column("status", sa.String(48), nullable=False, index=True),
            sa.Column("records_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("hist_comparisons"):
        op.create_table(
            "hist_comparisons",
            sa.Column("comparison_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, index=True),
            sa.Column("scope_definition_ref", sa.String(256), nullable=False, server_default="default"),
            sa.Column("baseline_snapshot_id", sa.String(64), sa.ForeignKey("hist_snapshots.snapshot_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("current_snapshot_id", sa.String(64), sa.ForeignKey("hist_snapshots.snapshot_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("rule_version", sa.String(32), nullable=False, server_default="45.1.0"),
            sa.Column("compatibility_status", sa.String(48), nullable=False, index=True),
            sa.Column("completeness_warning", sa.Text(), nullable=True),
            sa.Column("missing_sources_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("total_changes", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("new_assets_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("previously_known_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("no_longer_observed_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("potentially_absent_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("confirmed_absent_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("reappeared_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("attribute_changes_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("content_changes_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("relationship_changes_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("priority_counts_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("summary_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("compared_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    if not _has_table("hist_change_events"):
        op.create_table(
            "hist_change_events",
            sa.Column("change_id", sa.String(96), primary_key=True),
            sa.Column("comparison_id", sa.String(64), sa.ForeignKey("hist_comparisons.comparison_id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, index=True),
            sa.Column("canonical_id", sa.String(256), nullable=False, index=True),
            sa.Column("entity_type", sa.String(64), nullable=False, index=True),
            sa.Column("entity_value", sa.String(2048), nullable=False),
            sa.Column("change_family", sa.String(32), nullable=False, index=True),
            sa.Column("change_type", sa.String(96), nullable=False, index=True),
            sa.Column("presence_transition", sa.String(64), nullable=True),
            sa.Column("priority_class", sa.String(48), nullable=False, server_default="informational", index=True),
            sa.Column("priority_reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("before_value", sa.Text(), nullable=True),
            sa.Column("after_value", sa.Text(), nullable=True),
            sa.Column("changed_attribute", sa.String(128), nullable=True),
            sa.Column("semantic_diff_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("confidence_label", sa.String(32), nullable=False, server_default="high"),
            sa.Column("assessment_explanation", sa.Text(), nullable=False, server_default=""),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("source_tools_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("baseline_obs_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("current_obs_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("baseline_collected_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("current_collected_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("change_interval_start", sa.DateTime(timezone=True), nullable=True),
            sa.Column("change_interval_end", sa.DateTime(timezone=True), nullable=True),
            sa.Column("assessment_reversible", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("assessment_status", sa.String(32), nullable=False, server_default="active", index=True),
            sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    if not _has_table("hist_attribute_deltas"):
        op.create_table(
            "hist_attribute_deltas",
            sa.Column("delta_id", sa.String(64), primary_key=True),
            sa.Column("change_id", sa.String(96), sa.ForeignKey("hist_change_events.change_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("comparison_id", sa.String(64), nullable=False, index=True),
            sa.Column("canonical_id", sa.String(256), nullable=False, index=True),
            sa.Column("attribute_name", sa.String(128), nullable=False, index=True),
            sa.Column("comparison_mode", sa.String(32), nullable=False),
            sa.Column("before_json", sa.Text(), nullable=False, server_default="null"),
            sa.Column("after_json", sa.Text(), nullable=False, server_default="null"),
            sa.Column("meaningful_difference", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("source_precedence_note", sa.Text(), nullable=False, server_default=""),
        )

    if not _has_table("hist_presence_records"):
        op.create_table(
            "hist_presence_records",
            sa.Column("pres_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("canonical_id", sa.String(256), nullable=False, index=True),
            sa.Column("entity_type", sa.String(64), nullable=False),
            sa.Column("canonical_value", sa.String(2048), nullable=False),
            sa.Column("snapshot_id", sa.String(64), sa.ForeignKey("hist_snapshots.snapshot_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("presence_state", sa.String(48), nullable=False, index=True),
            sa.Column("absence_evidence_notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("consecutive_missing_complete_runs", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("snapshot_id", "canonical_id", name="uq_hist_pres_snap_ent"),
        )

    if not _has_table("hist_entity_timelines"):
        op.create_table(
            "hist_entity_timelines",
            sa.Column("event_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("canonical_id", sa.String(256), nullable=False, index=True),
            sa.Column("entity_type", sa.String(64), nullable=False, index=True),
            sa.Column("canonical_value", sa.String(2048), nullable=False),
            sa.Column("event_kind", sa.String(64), nullable=False, index=True),
            sa.Column("snapshot_id", sa.String(64), nullable=True, index=True),
            sa.Column("comparison_id", sa.String(64), nullable=True, index=True),
            sa.Column("change_id", sa.String(96), nullable=True, index=True),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("assessed_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("sources_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
        )

    if not _has_table("hist_graph_deltas"):
        op.create_table(
            "hist_graph_deltas",
            sa.Column("gdelta_id", sa.String(64), primary_key=True),
            sa.Column("comparison_id", sa.String(64), sa.ForeignKey("hist_comparisons.comparison_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("baseline_snapshot_id", sa.String(64), nullable=False),
            sa.Column("current_snapshot_id", sa.String(64), nullable=False),
            sa.Column("added_nodes_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("no_longer_observed_nodes_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("reappeared_nodes_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("added_edges_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("changed_edges_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("no_longer_observed_edges_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("restored_edges_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence_deltas_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("hist_comparison_rules"):
        op.create_table(
            "hist_comparison_rules",
            sa.Column("rule_id", sa.String(128), primary_key=True),
            sa.Column("rule_name", sa.String(256), nullable=False),
            sa.Column("entity_category", sa.String(64), nullable=False, index=True),
            sa.Column("attribute_name", sa.String(128), nullable=False),
            sa.Column("comparison_type", sa.String(48), nullable=False),
            sa.Column("normalizer", sa.String(64), nullable=False),
            sa.Column("meaningful_rule", sa.Text(), nullable=False),
            sa.Column("min_confidence", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("precedence_policy", sa.String(64), nullable=False),
            sa.Column("rule_version", sa.String(32), nullable=False, server_default="45.1.0"),
            sa.Column("enabled", sa.Boolean(), nullable=False, server_default="1"),
        )

    if not _has_table("hist_comparison_reversals"):
        op.create_table(
            "hist_comparison_reversals",
            sa.Column("rev_id", sa.String(64), primary_key=True),
            sa.Column("change_id", sa.String(96), sa.ForeignKey("hist_change_events.change_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("previous_status", sa.String(32), nullable=False),
            sa.Column("new_status", sa.String(32), nullable=False),
            sa.Column("actor", sa.String(128), nullable=False),
            sa.Column("rationale", sa.Text(), nullable=False),
            sa.Column("reversed_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("hist_jobs"):
        op.create_table(
            "hist_jobs",
            sa.Column("job_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("job_kind", sa.String(48), nullable=False, index=True),
            sa.Column("profile", sa.String(64), nullable=False),
            sa.Column("status", sa.String(32), nullable=False, index=True),
            sa.Column("dry_run", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("cancelled", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("config_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("total_items", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("processed_items", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("changes_detected", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("errors_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("before_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("after_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        )

    if not _has_table("hist_checkpoints"):
        op.create_table(
            "hist_checkpoints",
            sa.Column("ckpt_id", sa.String(64), primary_key=True),
            sa.Column("job_id", sa.String(64), sa.ForeignKey("hist_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("batch_index", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("cursor_token", sa.String(256), nullable=True),
            sa.Column("processed_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("hist_errors"):
        op.create_table(
            "hist_errors",
            sa.Column("err_id", sa.String(64), primary_key=True),
            sa.Column("job_id", sa.String(64), sa.ForeignKey("hist_jobs.job_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("stage_name", sa.String(64), nullable=False),
            sa.Column("error_type", sa.String(64), nullable=False),
            sa.Column("error_message", sa.Text(), nullable=False),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    for tbl in (
        "hist_errors",
        "hist_checkpoints",
        "hist_jobs",
        "hist_comparison_reversals",
        "hist_comparison_rules",
        "hist_graph_deltas",
        "hist_entity_timelines",
        "hist_presence_records",
        "hist_attribute_deltas",
        "hist_change_events",
        "hist_comparisons",
        "hist_snapshot_sources",
        "hist_snapshot_relationships",
        "hist_snapshot_entities",
        "hist_snapshots",
    ):
        if _has_table(tbl):
            op.drop_table(tbl)
