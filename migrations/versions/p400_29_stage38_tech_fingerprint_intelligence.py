"""Stage 38: Technology Fingerprinting & Web Application Technology Intelligence tables

Revision ID: p400_29
Revises: p400_28
Create Date: 2026-11-28 14:42:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "p400_29"
down_revision = "p400_28"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tech_intel_sessions",
        sa.Column("session_id", sa.String(length=64), primary_key=True),
        sa.Column("target", sa.String(length=512), nullable=False),
        sa.Column("profile", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("rule_catalogue_version", sa.String(length=32), nullable=False, server_default="3.8.0"),
        sa.Column("total_technologies", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_evidence", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_versions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("conflicting_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("false_positive_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("unknown_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("config_json", sa.Text(), nullable=True),
        sa.Column("metrics_json", sa.Text(), nullable=True),
    )
    op.create_index("ix_tech_intel_sessions_target", "tech_intel_sessions", ["target"])

    op.create_table(
        "tech_intel_catalogue",
        sa.Column("tech_id", sa.String(length=128), primary_key=True),
        sa.Column("canonical_name", sa.String(length=256), nullable=False),
        sa.Column("vendor", sa.String(length=256), nullable=True),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("aliases_json", sa.Text(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("website", sa.String(length=512), nullable=True),
        sa.Column("is_builtin", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tech_intel_catalogue_category", "tech_intel_catalogue", ["category"])

    op.create_table(
        "tech_intel_rules",
        sa.Column("rule_id", sa.String(length=128), primary_key=True),
        sa.Column("rule_name", sa.String(length=256), nullable=False),
        sa.Column("tech_id", sa.String(length=128), nullable=False),
        sa.Column("technology_name", sa.String(length=256), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("vendor", sa.String(length=256), nullable=True),
        sa.Column("evidence_source", sa.String(length=64), nullable=False),
        sa.Column("matching_method", sa.String(length=64), nullable=False),
        sa.Column("pattern", sa.Text(), nullable=False),
        sa.Column("version_pattern", sa.Text(), nullable=True),
        sa.Column("confidence_weight", sa.Float(), nullable=False, server_default="0.75"),
        sa.Column("priority", sa.Integer(), nullable=False, server_default="50"),
        sa.Column("rule_version", sa.String(length=32), nullable=False, server_default="1.0.0"),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("is_builtin", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("false_positive_notes", sa.Text(), nullable=True),
        sa.Column("documentation", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tech_intel_rules_tech", "tech_intel_rules", ["tech_id"])
    op.create_index("ix_tech_intel_rules_source", "tech_intel_rules", ["evidence_source"])

    op.create_table(
        "tech_intel_detections",
        sa.Column("detection_id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=64), sa.ForeignKey("tech_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
        sa.Column("tech_id", sa.String(length=128), nullable=False),
        sa.Column("canonical_name", sa.String(length=256), nullable=False),
        sa.Column("vendor", sa.String(length=256), nullable=True),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("application", sa.String(length=512), nullable=False),
        sa.Column("app_id", sa.String(length=64), nullable=True),
        sa.Column("scope_level", sa.String(length=64), nullable=False),
        sa.Column("detection_state", sa.String(length=64), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("confidence_explanation", sa.Text(), nullable=True),
        sa.Column("version_summary", sa.String(length=256), nullable=True),
        sa.Column("has_conflict", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_false_positive", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_third_party", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("rule_version", sa.String(length=32), nullable=False, server_default="3.8.0"),
        sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tech_intel_det_session", "tech_intel_detections", ["session_id"])
    op.create_index("ix_tech_intel_det_cat", "tech_intel_detections", ["category"])
    op.create_index("ix_tech_intel_det_tech", "tech_intel_detections", ["tech_id"])

    op.create_table(
        "tech_intel_evidence",
        sa.Column("evidence_id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=64), sa.ForeignKey("tech_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
        sa.Column("detection_id", sa.String(length=64), sa.ForeignKey("tech_intel_detections.detection_id", ondelete="CASCADE"), nullable=False),
        sa.Column("rule_id", sa.String(length=128), nullable=False),
        sa.Column("rule_version", sa.String(length=32), nullable=False),
        sa.Column("source_stage", sa.String(length=64), nullable=False),
        sa.Column("evidence_source", sa.String(length=64), nullable=False),
        sa.Column("matching_method", sa.String(length=64), nullable=False),
        sa.Column("source_location", sa.Text(), nullable=False),
        sa.Column("matched_pattern", sa.Text(), nullable=False),
        sa.Column("raw_excerpt_redacted", sa.Text(), nullable=True),
        sa.Column("confidence_contribution", sa.Float(), nullable=False),
        sa.Column("is_rejected", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tech_intel_ev_det", "tech_intel_evidence", ["detection_id"])
    op.create_index("ix_tech_intel_ev_session", "tech_intel_evidence", ["session_id"])

    op.create_table(
        "tech_intel_versions",
        sa.Column("version_rec_id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=64), sa.ForeignKey("tech_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
        sa.Column("detection_id", sa.String(length=64), sa.ForeignKey("tech_intel_detections.detection_id", ondelete="CASCADE"), nullable=False),
        sa.Column("tech_id", sa.String(length=128), nullable=False),
        sa.Column("original_version", sa.String(length=128), nullable=True),
        sa.Column("normalized_version", sa.String(length=128), nullable=True),
        sa.Column("extraction_method", sa.String(length=64), nullable=False),
        sa.Column("version_precision", sa.String(length=64), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("source_stage", sa.String(length=64), nullable=False),
        sa.Column("source_location", sa.Text(), nullable=True),
        sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tech_intel_ver_det", "tech_intel_versions", ["detection_id"])

    op.create_table(
        "tech_intel_associations",
        sa.Column("assoc_id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=64), sa.ForeignKey("tech_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
        sa.Column("detection_id", sa.String(length=64), sa.ForeignKey("tech_intel_detections.detection_id", ondelete="CASCADE"), nullable=False),
        sa.Column("scope_level", sa.String(length=64), nullable=False),
        sa.Column("entity_id", sa.String(length=128), nullable=False),
        sa.Column("entity_label", sa.String(length=512), nullable=False),
        sa.Column("app_origin", sa.String(length=512), nullable=True),
        sa.Column("page_url", sa.Text(), nullable=True),
        sa.Column("asset_url", sa.Text(), nullable=True),
        sa.Column("endpoint_path", sa.Text(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False),
    )
    op.create_index("ix_tech_intel_assoc_det", "tech_intel_associations", ["detection_id"])
    op.create_index("ix_tech_intel_assoc_session", "tech_intel_associations", ["session_id"])

    op.create_table(
        "tech_intel_false_positives",
        sa.Column("override_id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=64), sa.ForeignKey("tech_intel_sessions.session_id", ondelete="CASCADE"), nullable=True),
        sa.Column("detection_id", sa.String(length=64), nullable=True),
        sa.Column("rule_id", sa.String(length=128), nullable=True),
        sa.Column("tech_id", sa.String(length=128), nullable=True),
        sa.Column("override_action", sa.String(length=64), nullable=False),
        sa.Column("corrected_tech_name", sa.String(length=256), nullable=True),
        sa.Column("corrected_category", sa.String(length=64), nullable=True),
        sa.Column("adjusted_confidence", sa.Float(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("reviewer_note", sa.Text(), nullable=True),
        sa.Column("created_by", sa.String(length=128), nullable=False, server_default="researcher"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tech_intel_fp_session", "tech_intel_false_positives", ["session_id"])

    op.create_table(
        "tech_intel_conflicts",
        sa.Column("conflict_id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=64), sa.ForeignKey("tech_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
        sa.Column("detection_id", sa.String(length=64), sa.ForeignKey("tech_intel_detections.detection_id", ondelete="CASCADE"), nullable=False),
        sa.Column("tech_id", sa.String(length=128), nullable=False),
        sa.Column("conflict_kind", sa.String(length=64), nullable=False),
        sa.Column("detail_a", sa.Text(), nullable=False),
        sa.Column("detail_b", sa.Text(), nullable=False),
        sa.Column("resolution_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tech_intel_conf_session", "tech_intel_conflicts", ["session_id"])

    op.create_table(
        "tech_intel_snapshots",
        sa.Column("snapshot_id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=64), sa.ForeignKey("tech_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
        sa.Column("target", sa.String(length=512), nullable=False),
        sa.Column("canonical_key", sa.String(length=128), nullable=False),
        sa.Column("rule_catalogue_version", sa.String(length=32), nullable=False),
        sa.Column("content_sha256", sa.String(length=64), nullable=False),
        sa.Column("total_technologies", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("digest_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tech_intel_snap_session", "tech_intel_snapshots", ["session_id"])

    op.create_table(
        "tech_intel_changes",
        sa.Column("change_id", sa.String(length=64), primary_key=True),
        sa.Column("baseline_snapshot_id", sa.String(length=64), nullable=False),
        sa.Column("current_snapshot_id", sa.String(length=64), nullable=False),
        sa.Column("target", sa.String(length=512), nullable=False),
        sa.Column("subject_identity", sa.String(length=512), nullable=False),
        sa.Column("change_type", sa.String(length=64), nullable=False),
        sa.Column("field_changed", sa.String(length=128), nullable=False),
        sa.Column("before_summary", sa.Text(), nullable=True),
        sa.Column("after_summary", sa.Text(), nullable=True),
        sa.Column("rule_version_changed", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tech_intel_chg_snaps", "tech_intel_changes", ["baseline_snapshot_id", "current_snapshot_id"])


def downgrade() -> None:
    op.drop_table("tech_intel_changes")
    op.drop_table("tech_intel_snapshots")
    op.drop_table("tech_intel_conflicts")
    op.drop_table("tech_intel_false_positives")
    op.drop_table("tech_intel_associations")
    op.drop_table("tech_intel_versions")
    op.drop_table("tech_intel_evidence")
    op.drop_table("tech_intel_detections")
    op.drop_table("tech_intel_rules")
    op.drop_table("tech_intel_catalogue")
    op.drop_table("tech_intel_sessions")
