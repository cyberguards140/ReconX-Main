"""Stage 49 — Unified Workflow Orchestration, Local AI, Evidence Index & Reporting Schema.

Revision ID: p400_40
Revises: p400_39
Create Date: 2026-12-01 13:33:00.000000
"""

from alembic import op
import sqlalchemy as sa

revision = "p400_40"
down_revision = "p400_39"
branch_labels = None
depends_on = None


def _has_table(name: str) -> bool:
    conn = op.get_bind()
    return sa.inspect(conn).has_table(name)


def upgrade() -> None:
    if not _has_table("wf49_templates"):
        op.create_table(
            "wf49_templates",
            sa.Column("template_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, server_default="default", index=True),
            sa.Column("name", sa.String(128), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("category", sa.String(64), nullable=False, index=True),
            sa.Column("version", sa.String(32), nullable=False, server_default="49.1.0"),
            sa.Column("cloned_from", sa.String(64), nullable=True),
            sa.Column("is_builtin", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("steps_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("default_config_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("wf49_workflows"):
        op.create_table(
            "wf49_workflows",
            sa.Column("workflow_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("name", sa.String(128), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("version", sa.String(32), nullable=False, server_default="49.1.0"),
            sa.Column("template_id", sa.String(64), nullable=True, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, index=True),
            sa.Column("priority", sa.Integer(), nullable=False, server_default="5"),
            sa.Column("config_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("resolved_config_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("steps_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("plan_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("status", sa.String(32), nullable=False, server_default="draft", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("wf49_executions"):
        op.create_table(
            "wf49_executions",
            sa.Column("execution_id", sa.String(64), primary_key=True),
            sa.Column("workflow_id", sa.String(64), sa.ForeignKey("wf49_workflows.workflow_id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("workflow_name", sa.String(128), nullable=False, server_default=""),
            sa.Column("template_id", sa.String(64), nullable=True, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, index=True),
            sa.Column("status", sa.String(32), nullable=False, index=True),
            sa.Column("progress_pct", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("cancellation_requested", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("cancellation_confirmed", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("is_paused", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("resume_checkpoint_id", sa.String(64), nullable=True),
            sa.Column("config_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("resource_usage_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("result_refs_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("evidence_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("report_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("errors_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("warnings_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("wf49_steps"):
        op.create_table(
            "wf49_steps",
            sa.Column("step_row_id", sa.String(96), primary_key=True),
            sa.Column("execution_id", sa.String(64), sa.ForeignKey("wf49_executions.execution_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("step_id", sa.String(64), nullable=False, index=True),
            sa.Column("capability_id", sa.String(64), nullable=False),
            sa.Column("tool_id", sa.String(64), nullable=False),
            sa.Column("status", sa.String(32), nullable=False, index=True),
            sa.Column("freshness_state", sa.String(32), nullable=False, server_default="not_refreshed"),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("schedule_reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("skip_or_block_reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("output_refs_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("evidence_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("duration_ms", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        )

    if not _has_table("wf49_checkpoints"):
        op.create_table(
            "wf49_checkpoints",
            sa.Column("checkpoint_id", sa.String(64), primary_key=True),
            sa.Column("execution_id", sa.String(64), sa.ForeignKey("wf49_executions.execution_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("sequence_no", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("workflow_status", sa.String(32), nullable=False),
            sa.Column("completed_step_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("pending_step_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("failed_step_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("accumulated_outputs_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("accumulated_evidence_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("resource_usage_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("saved_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("wf49_evidence_index"):
        op.create_table(
            "wf49_evidence_index",
            sa.Column("evidence_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("evidence_type", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, index=True),
            sa.Column("canonical_entity_ref", sa.String(256), nullable=True, index=True),
            sa.Column("observation_ref", sa.String(128), nullable=True, index=True),
            sa.Column("workflow_id", sa.String(64), nullable=True, index=True),
            sa.Column("execution_id", sa.String(64), nullable=True, index=True),
            sa.Column("step_id", sa.String(64), nullable=True),
            sa.Column("source_tool", sa.String(64), nullable=False, index=True),
            sa.Column("source_version", sa.String(64), nullable=True),
            sa.Column("config_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("content_sha256", sa.String(128), nullable=False, index=True),
            sa.Column("storage_location", sa.String(1024), nullable=True),
            sa.Column("content_type", sa.String(64), nullable=False, server_default="application/json"),
            sa.Column("size_bytes", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("provenance_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("provenance_complete", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.8"),
            sa.Column("redaction_state", sa.String(32), nullable=False, server_default="redacted"),
            sa.Column("redactions_applied", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("integrity_state", sa.String(32), nullable=False, server_default="verified", index=True),
            sa.Column("retention_state", sa.String(32), nullable=False, server_default="active"),
            sa.Column("freshness_state", sa.String(32), nullable=False, server_default="newly_collected"),
            sa.Column("related_evidence_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("summary_text", sa.Text(), nullable=False, server_default=""),
            sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("processed_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("wf49_evidence_transformations"):
        op.create_table(
            "wf49_evidence_transformations",
            sa.Column("tx_id", sa.String(64), primary_key=True),
            sa.Column("evidence_id", sa.String(64), sa.ForeignKey("wf49_evidence_index.evidence_id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("operation", sa.String(64), nullable=False, index=True),
            sa.Column("actor", sa.String(128), nullable=False, server_default="system"),
            sa.Column("before_sha256", sa.String(128), nullable=True),
            sa.Column("after_sha256", sa.String(128), nullable=True),
            sa.Column("redactions_applied", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("detail", sa.Text(), nullable=False, server_default=""),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("wf49_ai_assessments"):
        op.create_table(
            "wf49_ai_assessments",
            sa.Column("assessment_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, index=True),
            sa.Column("task_type", sa.String(64), nullable=False, index=True),
            sa.Column("input_entity_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("input_observation_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("input_evidence_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("model_name", sa.String(128), nullable=False),
            sa.Column("model_version", sa.String(64), nullable=False, server_default="unknown"),
            sa.Column("prompt_version", sa.String(32), nullable=False, server_default="49.1.0"),
            sa.Column("summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("suggested_relationships_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("suggested_classifications_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("suggested_next_steps_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("limitations", sa.Text(), nullable=False, server_default=""),
            sa.Column("supporting_evidence_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("rejected_hallucinated_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("prompt_injection_detected", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("ai_generated", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("reviewed_state", sa.String(32), nullable=False, server_default="unreviewed", index=True),
            sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("wf49_reports"):
        op.create_table(
            "wf49_reports",
            sa.Column("report_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("target_scope", sa.String(256), nullable=False, index=True),
            sa.Column("report_type", sa.String(64), nullable=False, index=True),
            sa.Column("output_format", sa.String(32), nullable=False),
            sa.Column("report_version", sa.String(32), nullable=False, server_default="49.1.0"),
            sa.Column("template_id", sa.String(64), nullable=True),
            sa.Column("workflow_execution_id", sa.String(64), nullable=True, index=True),
            sa.Column("file_rel_path", sa.String(512), nullable=False),
            sa.Column("content_sha256", sa.String(128), nullable=False),
            sa.Column("size_bytes", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("included_sections_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("excluded_sections_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evidence_ids_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evidence_coverage_pct", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("redacted", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("integrity_status", sa.String(32), nullable=False, server_default="verified"),
            sa.Column("limitations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_table("wf49_audit_events"):
        op.create_table(
            "wf49_audit_events",
            sa.Column("audit_id", sa.String(64), primary_key=True),
            sa.Column("workspace_id", sa.String(64), nullable=False, index=True),
            sa.Column("event_type", sa.String(64), nullable=False, index=True),
            sa.Column("actor", sa.String(128), nullable=False, server_default="system"),
            sa.Column("target_ref", sa.String(256), nullable=True),
            sa.Column("status", sa.String(32), nullable=False),
            sa.Column("detail", sa.Text(), nullable=False, server_default=""),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    for tbl in (
        "wf49_audit_events",
        "wf49_reports",
        "wf49_ai_assessments",
        "wf49_evidence_transformations",
        "wf49_evidence_index",
        "wf49_checkpoints",
        "wf49_steps",
        "wf49_executions",
        "wf49_workflows",
        "wf49_templates",
    ):
        if _has_table(tbl):
            op.drop_table(tbl)
