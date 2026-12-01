"""Stage 48 — Visual Intelligence, Screenshot Analysis, Brand & Content Classification Schema.

Revision ID: p400_39
Revises: p400_38
Create Date: 2026-11-29 14:45:00.000000
"""

from alembic import op
import sqlalchemy as sa

revision = "p400_39"
down_revision = "p400_38"
branch_labels = None
depends_on = None


def _has_table(name: str) -> bool:
    conn = op.get_bind()
    return sa.inspect(conn).has_table(name)


def upgrade() -> None:
    if not _has_table("vis_artifacts"):
        op.create_table(
            "vis_artifacts",
            sa.Column("artifact_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("content_sha256", sa.String(128), nullable=False, index=True),
            sa.Column("storage_rel_path", sa.String(512), nullable=False),
            sa.Column("thumb_rel_path", sa.String(512), nullable=True),
            sa.Column("image_format", sa.String(16), nullable=False),
            sa.Column("width", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("height", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("file_size_bytes", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("is_valid", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("integrity_status", sa.String(32), nullable=False, server_default="verified"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("workspace_id", "content_sha256", name="uq_vis_artifact_ws_sha"),
        )

    if not _has_table("vis_captures"):
        op.create_table(
            "vis_captures",
            sa.Column("capture_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default", index=True),
            sa.Column("canonical_page_id", sa.String(256), nullable=True, index=True),
            sa.Column("application_id", sa.String(128), nullable=True, index=True),
            sa.Column("snapshot_id", sa.String(64), nullable=True, index=True),
            sa.Column("execution_id", sa.String(64), nullable=True, index=True),
            sa.Column("url", sa.String(2048), nullable=False),
            sa.Column("final_url", sa.String(2048), nullable=True),
            sa.Column("artifact_id", sa.String(64), sa.ForeignKey("vis_artifacts.artifact_id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("capture_status", sa.String(32), nullable=False, index=True),
            sa.Column("capture_mode", sa.String(32), nullable=False, server_default="viewport"),
            sa.Column("rendering_engine", sa.String(64), nullable=False, server_default="chromium_headless"),
            sa.Column("engine_version", sa.String(128), nullable=True),
            sa.Column("viewport_width", sa.Integer(), nullable=False, server_default="1280"),
            sa.Column("viewport_height", sa.Integer(), nullable=False, server_default="720"),
            sa.Column("device_scale_factor", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("full_page", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("http_status", sa.Integer(), nullable=True),
            sa.Column("page_title", sa.String(512), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("evidence_ref", sa.String(256), nullable=True),
            sa.Column("provenance_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_vis_captures_ws_scope", "vis_captures", ["workspace_id", "target_scope"])

    if not _has_table("vis_fingerprints"):
        op.create_table(
            "vis_fingerprints",
            sa.Column("fp_id", sa.String(64), primary_key=True),
            sa.Column("capture_id", sa.String(64), sa.ForeignKey("vis_captures.capture_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("artifact_id", sa.String(64), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("algorithm_name", sa.String(64), nullable=False),
            sa.Column("algorithm_version", sa.String(32), nullable=False),
            sa.Column("phash_hex", sa.String(64), nullable=False, index=True),
            sa.Column("dhash_hex", sa.String(64), nullable=False, index=True),
            sa.Column("ahash_hex", sa.String(64), nullable=False),
            sa.Column("histogram_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("dominant_colors_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("layout_signature_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("params_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("generation_ms", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("vis_classifications"):
        op.create_table(
            "vis_classifications",
            sa.Column("cls_id", sa.String(64), primary_key=True),
            sa.Column("capture_id", sa.String(64), sa.ForeignKey("vis_captures.capture_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("primary_category", sa.String(64), nullable=False, index=True),
            sa.Column("interface_subtype", sa.String(64), nullable=True, index=True),
            sa.Column("alternatives_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("supporting_signals_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("contradictory_signals_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("rules_matched_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("rule_version", sa.String(32), nullable=False, server_default="48.1.0"),
            sa.Column("review_state", sa.String(32), nullable=False, server_default="unreviewed"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("classified_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("vis_ocr_results"):
        op.create_table(
            "vis_ocr_results",
            sa.Column("ocr_id", sa.String(64), primary_key=True),
            sa.Column("capture_id", sa.String(64), sa.ForeignKey("vis_captures.capture_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("engine_name", sa.String(64), nullable=False),
            sa.Column("engine_version", sa.String(64), nullable=True),
            sa.Column("source_mode", sa.String(32), nullable=False, server_default="unavailable"),
            sa.Column("extracted_text_redacted", sa.Text(), nullable=False, server_default=""),
            sa.Column("boxes_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("detected_language", sa.String(32), nullable=True),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("truncated", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("redactions_applied", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("extracted_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("vis_brand_indicators"):
        op.create_table(
            "vis_brand_indicators",
            sa.Column("brand_id", sa.String(64), primary_key=True),
            sa.Column("capture_id", sa.String(64), sa.ForeignKey("vis_captures.capture_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("brand_name", sa.String(128), nullable=False, index=True),
            sa.Column("product_family", sa.String(128), nullable=True),
            sa.Column("indicator_kind", sa.String(64), nullable=False),
            sa.Column("evidence_signals_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("competing_candidates_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.6"),
            sa.Column("verification_status", sa.String(64), nullable=False, server_default="unverified_indicator"),
            sa.Column("ownership_claimed", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("rule_version", sa.String(32), nullable=False, server_default="48.1.0"),
            sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("vis_similarity_clusters"):
        op.create_table(
            "vis_similarity_clusters",
            sa.Column("cluster_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("cluster_label", sa.String(256), nullable=False),
            sa.Column("similarity_level", sa.String(64), nullable=False),
            sa.Column("threshold_used", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("member_capture_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("member_hosts_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("feature_explanation", sa.Text(), nullable=False, server_default=""),
            sa.Column("review_state", sa.String(32), nullable=False, server_default="unreviewed"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("vis_comparisons"):
        op.create_table(
            "vis_comparisons",
            sa.Column("cmp_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("baseline_capture_id", sa.String(64), nullable=False, index=True),
            sa.Column("current_capture_id", sa.String(64), nullable=False, index=True),
            sa.Column("snapshot_baseline_id", sa.String(64), nullable=True),
            sa.Column("snapshot_current_id", sa.String(64), nullable=True),
            sa.Column("similarity_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("phash_distance", sa.Integer(), nullable=False, server_default="64"),
            sa.Column("dhash_distance", sa.Integer(), nullable=False, server_default="64"),
            sa.Column("histogram_similarity", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("pixel_diff_ratio", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("change_classification", sa.String(64), nullable=False, index=True),
            sa.Column("diff_rel_path", sa.String(512), nullable=True),
            sa.Column("changed_regions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("environment_diff_notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("comparable", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("evidence_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("compared_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("vis_correlations_ai"):
        op.create_table(
            "vis_correlations_ai",
            sa.Column("vc_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("capture_id", sa.String(64), nullable=False, index=True),
            sa.Column("record_kind", sa.String(32), nullable=False, index=True),
            sa.Column("entity_canonical_id", sa.String(256), nullable=False, index=True),
            sa.Column("entity_type", sa.String(64), nullable=False),
            sa.Column("relationship_type", sa.String(128), nullable=False, index=True),
            sa.Column("evidence_kind", sa.String(64), nullable=False),
            sa.Column("model_name", sa.String(128), nullable=True),
            sa.Column("model_version", sa.String(64), nullable=True),
            sa.Column("prompt_version", sa.String(32), nullable=True),
            sa.Column("ai_generated", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.7"),
            sa.Column("explanation", sa.Text(), nullable=False, server_default=""),
            sa.Column("reviewed_state", sa.String(32), nullable=False, server_default="unreviewed"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("vis_audit_jobs"):
        op.create_table(
            "vis_audit_jobs",
            sa.Column("vaud_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, server_default="default"),
            sa.Column("record_kind", sa.String(32), nullable=False, index=True),
            sa.Column("job_id", sa.String(64), nullable=True, index=True),
            sa.Column("profile", sa.String(64), nullable=True),
            sa.Column("status", sa.String(32), nullable=False),
            sa.Column("actor", sa.String(128), nullable=False, server_default="system"),
            sa.Column("target_ref", sa.String(256), nullable=True),
            sa.Column("detail", sa.Text(), nullable=False, server_default=""),
            sa.Column("counts_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    for tbl in (
        "vis_audit_jobs",
        "vis_correlations_ai",
        "vis_comparisons",
        "vis_similarity_clusters",
        "vis_brand_indicators",
        "vis_ocr_results",
        "vis_classifications",
        "vis_fingerprints",
        "vis_captures",
        "vis_artifacts",
    ):
        if _has_table(tbl):
            op.drop_table(tbl)
