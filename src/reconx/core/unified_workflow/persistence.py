"""
ReconX Stage 49 — SQLite/SQLAlchemy Persistence Repository for the 10 `wf49_*` Tables.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

from reconx.core.unified_workflow.models import (
    AiAssessmentContract,
    EvidenceTransformationRecord,
    StepRunContract,
    UnifiedEvidenceRecord,
    UnifiedReportRecord,
    WorkflowCheckpointContract,
    WorkflowDefinitionContract,
    WorkflowRunContract,
    WorkflowTemplateContract,
    new_uid,
    utc_now,
)
from reconx.core.unified_workflow.security import sanitize_workspace_id, scrub_sensitive_text


def _iso(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


class UnifiedWorkflowRepository:
    """Transactional persistence layer for Stage 49 workflows, checkpoints, evidence, AI & reports."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def table_exists(self, table_name: str) -> bool:
        return inspect(self.engine).has_table(table_name)

    def safe_scalar(self, query: str, params: Optional[Dict[str, Any]] = None, default: int = 0) -> int:
        try:
            with self.engine.connect() as conn:
                val = conn.execute(text(query), params or {}).scalar()
                return int(val or 0)
        except Exception:
            return default

    def safe_rows(self, query: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        try:
            with self.engine.connect() as conn:
                res = conn.execute(text(query), params or {})
                return [dict(r) for r in res.mappings().all()]
        except Exception:
            return []

    def list_table(self, table: str, *, workspace_id: str, limit: int = 200, extra_where: str = "", params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        ws = sanitize_workspace_id(workspace_id)
        p = {"ws": ws, "lim": limit, **(params or {})}
        sql = f"SELECT * FROM {table} WHERE workspace_id=:ws {extra_where} LIMIT :lim"
        return self.safe_rows(sql, p)

    # ── Templates & Workflows ─────────────────────────────────────────────
    def upsert_template(self, tmpl: WorkflowTemplateContract, *, workspace_id: str = "default") -> None:
        ws = sanitize_workspace_id(workspace_id)
        now = _iso(utc_now())
        with self.engine.begin() as conn:
            conn.execute(text("DELETE FROM wf49_templates WHERE template_id=:tid"), {"tid": tmpl.template_id})
            conn.execute(
                text(
                    "INSERT INTO wf49_templates (template_id, workspace_id, name, description, category, version, cloned_from, is_builtin, steps_json, default_config_json, created_at, updated_at) "
                    "VALUES (:tid, :ws, :nm, :ds, :cat, :ver, :cf, :ib, :st, :dc, :ca, :ua)"
                ),
                {
                    "tid": tmpl.template_id, "ws": ws, "nm": tmpl.name, "ds": tmpl.description,
                    "cat": tmpl.category, "ver": tmpl.version, "cf": tmpl.cloned_from,
                    "ib": 1 if tmpl.is_builtin else 0,
                    "st": json.dumps([s.model_dump(mode="json") for s in tmpl.steps], default=str),
                    "dc": json.dumps(tmpl.default_config, default=str),
                    "ca": now, "ua": now,
                },
            )

    def save_workflow(self, wf: WorkflowDefinitionContract) -> None:
        ws = sanitize_workspace_id(wf.workspace_id)
        with self.engine.begin() as conn:
            conn.execute(text("DELETE FROM wf49_workflows WHERE workflow_id=:wid"), {"wid": wf.workflow_id})
            conn.execute(
                text(
                    "INSERT INTO wf49_workflows (workflow_id, workspace_id, name, description, version, template_id, target_scope, priority, config_json, resolved_config_json, steps_json, plan_json, status, created_at, updated_at) "
                    "VALUES (:wid, :ws, :nm, :ds, :ver, :tid, :ts, :pr, :cfg, :rcfg, :st, :pl, :status, :ca, :ua)"
                ),
                {
                    "wid": wf.workflow_id, "ws": ws, "nm": wf.name, "ds": wf.description,
                    "ver": wf.version, "tid": wf.template_id, "ts": wf.target_scope, "pr": wf.priority,
                    "cfg": json.dumps(wf.resource_budget, default=str),
                    "rcfg": json.dumps({"capabilities": wf.selected_capabilities, "tools": wf.selected_tools}, default=str),
                    "st": json.dumps([s.model_dump(mode="json") for s in wf.steps], default=str),
                    "pl": json.dumps(wf.execution_plan.model_dump(mode="json") if wf.execution_plan else {}, default=str),
                    "status": wf.status.value, "ca": _iso(wf.created_at), "ua": _iso(wf.updated_at),
                },
            )

    # ── Executions, Steps & Checkpoints ───────────────────────────────────
    def save_execution(self, run: WorkflowRunContract, *, config_snapshot: Optional[Dict[str, Any]] = None) -> None:
        ws = sanitize_workspace_id(run.workspace_id)
        now = _iso(utc_now())
        with self.engine.begin() as conn:
            conn.execute(text("DELETE FROM wf49_executions WHERE execution_id=:eid"), {"eid": run.execution_id})
            conn.execute(
                text(
                    "INSERT INTO wf49_executions (execution_id, workflow_id, workflow_name, template_id, workspace_id, target_scope, status, progress_pct, cancellation_requested, cancellation_confirmed, is_paused, resume_checkpoint_id, config_snapshot_json, resource_usage_json, result_refs_json, evidence_ids_json, report_ids_json, errors_json, warnings_json, started_at, finished_at, created_at) "
                    "VALUES (:eid, :wid, :wnm, :tid, :ws, :ts, :st, :pp, :cr, :cc, :ip, :rcp, :cs, :ru, :rr, :ev, :rp, :er, :wa, :sa, :fa, :ca)"
                ),
                {
                    "eid": run.execution_id, "wid": run.workflow_id, "wnm": run.workflow_name,
                    "tid": run.template_id, "ws": ws, "ts": run.target_scope, "st": run.status.value,
                    "pp": float(run.progress_pct), "cr": 1 if run.cancellation_requested else 0,
                    "cc": 1 if run.cancellation_confirmed else 0, "ip": 1 if run.is_paused else 0,
                    "rcp": run.resume_checkpoint_id,
                    "cs": json.dumps(config_snapshot or {}, default=str),
                    "ru": json.dumps(run.resource_usage, default=str),
                    "rr": json.dumps(run.result_refs, default=str),
                    "ev": json.dumps(run.evidence_ids, default=str),
                    "rp": json.dumps(run.report_ids, default=str),
                    "er": json.dumps([scrub_sensitive_text(e, redact_pii=False)[0] for e in run.errors], default=str),
                    "wa": json.dumps(run.warnings, default=str),
                    "sa": _iso(run.started_at), "fa": _iso(run.finished_at), "ca": now,
                },
            )
            conn.execute(text("DELETE FROM wf49_steps WHERE execution_id=:eid"), {"eid": run.execution_id})
            for sid, st in run.steps.items():
                conn.execute(
                    text(
                        "INSERT INTO wf49_steps (step_row_id, execution_id, workspace_id, step_id, capability_id, tool_id, status, freshness_state, attempts, schedule_reason, skip_or_block_reason, output_refs_json, evidence_ids_json, error_message, duration_ms, started_at, finished_at) "
                        "VALUES (:srid, :eid, :ws, :sid, :cid, :tid, :status, :fr, :att, :sr, :sbr, :orj, :ev, :err, :dur, :sa, :fa)"
                    ),
                    {
                        "srid": f"{run.execution_id}:{sid}", "eid": run.execution_id, "ws": ws,
                        "sid": st.step_id, "cid": st.capability_id, "tid": st.tool_id,
                        "status": st.status.value, "fr": st.freshness_state.value, "att": st.attempts,
                        "sr": st.schedule_reason, "sbr": st.skip_or_block_reason,
                        "orj": json.dumps(st.output_refs, default=str),
                        "ev": json.dumps(st.evidence_ids, default=str),
                        "err": scrub_sensitive_text(st.error_message or "", redact_pii=False)[0] if st.error_message else None,
                        "dur": float(st.duration_ms), "sa": _iso(st.started_at), "fa": _iso(st.finished_at),
                    },
                )

    def save_checkpoint(self, cp: WorkflowCheckpointContract) -> None:
        ws = sanitize_workspace_id(cp.workspace_id)
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO wf49_checkpoints (checkpoint_id, execution_id, workspace_id, sequence_no, workflow_status, completed_step_ids_json, pending_step_ids_json, failed_step_ids_json, accumulated_outputs_json, accumulated_evidence_ids_json, resource_usage_json, saved_at) "
                    "VALUES (:cid, :eid, :ws, :seq, :st, :cs, :ps, :fs, :ao, :ae, :ru, :sv)"
                ),
                {
                    "cid": cp.checkpoint_id, "eid": cp.execution_id, "ws": ws, "seq": cp.sequence_no,
                    "st": cp.workflow_status.value,
                    "cs": json.dumps(cp.completed_step_ids), "ps": json.dumps(cp.pending_step_ids),
                    "fs": json.dumps(cp.failed_step_ids),
                    "ao": json.dumps(cp.accumulated_outputs, default=str),
                    "ae": json.dumps(cp.accumulated_evidence_ids, default=str),
                    "ru": json.dumps(cp.resource_usage, default=str), "sv": _iso(cp.saved_at),
                },
            )

    def get_latest_checkpoint(self, execution_id: str, workspace_id: str = "default") -> Optional[Dict[str, Any]]:
        rows = self.safe_rows(
            "SELECT * FROM wf49_checkpoints WHERE execution_id=:eid AND workspace_id=:ws ORDER BY sequence_no DESC LIMIT 1",
            {"eid": execution_id, "ws": sanitize_workspace_id(workspace_id)},
        )
        return rows[0] if rows else None

    # ── Evidence Index & Transformations ──────────────────────────────────
    def upsert_evidence(self, ev: UnifiedEvidenceRecord) -> None:
        ws = sanitize_workspace_id(ev.workspace_id)
        summary_clean, _ = scrub_sensitive_text(ev.summary_text, redact_pii=True)
        with self.engine.begin() as conn:
            conn.execute(text("DELETE FROM wf49_evidence_index WHERE evidence_id=:id"), {"id": ev.evidence_id})
            conn.execute(
                text(
                    "INSERT INTO wf49_evidence_index (evidence_id, workspace_id, evidence_type, target_scope, canonical_entity_ref, observation_ref, workflow_id, execution_id, step_id, source_tool, source_version, config_snapshot_json, content_sha256, storage_location, content_type, size_bytes, provenance_json, provenance_complete, confidence, redaction_state, redactions_applied, integrity_state, retention_state, freshness_state, related_evidence_ids_json, summary_text, collected_at, processed_at) "
                    "VALUES (:id, :ws, :et, :ts, :cer, :or, :wid, :eid, :sid, :st, :sv, :cs, :sha, :loc, :ct, :sz, :pj, :pc, :cf, :rs, :ra, :is, :rt, :fs, :rel, :sum, :ca, :pa)"
                ),
                {
                    "id": ev.evidence_id, "ws": ws, "et": ev.evidence_type.value, "ts": ev.target_scope,
                    "cer": ev.canonical_entity_ref, "or": ev.observation_ref,
                    "wid": ev.workflow_id, "eid": ev.execution_id, "sid": ev.step_id,
                    "st": ev.source_tool, "sv": ev.source_version,
                    "cs": json.dumps(ev.config_snapshot, default=str),
                    "sha": ev.content_sha256, "loc": ev.storage_location, "ct": ev.content_type,
                    "sz": ev.size_bytes, "pj": json.dumps(ev.provenance, default=str),
                    "pc": 1 if ev.provenance_complete else 0, "cf": float(ev.confidence),
                    "rs": ev.redaction_state.value, "ra": ev.redactions_applied,
                    "is": ev.integrity_state.value, "rt": ev.retention_state, "fs": ev.freshness_state.value,
                    "rel": json.dumps(ev.related_evidence_ids), "sum": summary_clean[:2000],
                    "ca": _iso(ev.collected_at), "pa": _iso(ev.processed_at),
                },
            )

    def insert_transformation(self, tx: EvidenceTransformationRecord) -> None:
        ws = sanitize_workspace_id(tx.workspace_id)
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO wf49_evidence_transformations (tx_id, evidence_id, workspace_id, operation, actor, before_sha256, after_sha256, redactions_applied, detail, recorded_at) "
                    "VALUES (:id, :eid, :ws, :op, :act, :bsha, :asha, :ra, :dt, :ra_at)"
                ),
                {
                    "id": tx.tx_id, "eid": tx.evidence_id, "ws": ws, "op": tx.operation,
                    "act": tx.actor, "bsha": tx.before_sha256, "asha": tx.after_sha256,
                    "ra": tx.redactions_applied, "dt": tx.detail, "ra_at": _iso(tx.recorded_at),
                },
            )

    # ── AI Assessments, Reports & Audit Events ────────────────────────────
    def insert_ai_assessment(self, aia: AiAssessmentContract) -> None:
        ws = sanitize_workspace_id(aia.workspace_id)
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO wf49_ai_assessments (assessment_id, workspace_id, target_scope, task_type, input_entity_ids_json, input_observation_ids_json, input_evidence_ids_json, model_name, model_version, prompt_version, summary, suggested_relationships_json, suggested_classifications_json, suggested_next_steps_json, confidence, limitations, supporting_evidence_ids_json, rejected_hallucinated_refs_json, prompt_injection_detected, ai_generated, reviewed_state, generated_at) "
                    "VALUES (:id, :ws, :ts, :tt, :ie, :io, :iev, :mn, :mv, :pv, :sum, :sr, :sc, :sn, :cf, :lim, :sev, :rhr, :pid, :ag, :rs, :ga)"
                ),
                {
                    "id": aia.assessment_id, "ws": ws, "ts": aia.target_scope, "tt": aia.task_type.value,
                    "ie": json.dumps(aia.input_entity_ids), "io": json.dumps(aia.input_observation_ids),
                    "iev": json.dumps(aia.input_evidence_ids), "mn": aia.model_name, "mv": aia.model_version,
                    "pv": aia.prompt_version, "sum": scrub_sensitive_text(aia.summary, redact_pii=True)[0],
                    "sr": json.dumps(aia.suggested_relationships, default=str),
                    "sc": json.dumps(aia.suggested_classifications, default=str),
                    "sn": json.dumps(aia.suggested_next_steps, default=str),
                    "cf": float(aia.confidence), "lim": aia.limitations,
                    "sev": json.dumps(aia.supporting_evidence_ids),
                    "rhr": json.dumps(aia.rejected_hallucinated_refs),
                    "pid": 1 if aia.prompt_injection_detected else 0,
                    "ag": 1 if aia.ai_generated else 0, "rs": aia.reviewed_state, "ga": _iso(aia.generated_at),
                },
            )

    def save_report(self, rep: UnifiedReportRecord) -> None:
        ws = sanitize_workspace_id(rep.workspace_id)
        with self.engine.begin() as conn:
            conn.execute(text("DELETE FROM wf49_reports WHERE report_id=:rid"), {"rid": rep.report_id})
            conn.execute(
                text(
                    "INSERT INTO wf49_reports (report_id, workspace_id, target_scope, report_type, output_format, report_version, template_id, workflow_execution_id, file_rel_path, content_sha256, size_bytes, included_sections_json, excluded_sections_json, evidence_ids_json, evidence_coverage_pct, redacted, integrity_status, limitations_json, generated_at) "
                    "VALUES (:rid, :ws, :ts, :rt, :of, :rv, :tid, :weid, :frp, :sha, :sz, :inc, :exc, :ev, :cov, :red, :ist, :lim, :ga)"
                ),
                {
                    "rid": rep.report_id, "ws": ws, "ts": rep.target_scope,
                    "rt": rep.report_type.value, "of": rep.output_format.value, "rv": rep.report_version,
                    "tid": rep.template_id, "weid": rep.workflow_execution_id,
                    "frp": rep.file_rel_path, "sha": rep.content_sha256, "sz": rep.size_bytes,
                    "inc": json.dumps(rep.included_sections), "exc": json.dumps(rep.excluded_sections),
                    "ev": json.dumps(rep.evidence_ids), "cov": float(rep.evidence_coverage_pct),
                    "red": 1 if rep.redacted else 0, "ist": rep.integrity_status.value,
                    "lim": json.dumps(rep.limitations, default=str), "ga": _iso(rep.generated_at),
                },
            )

    def log_audit(
        self,
        *,
        workspace_id: str,
        event_type: str,
        status: str,
        actor: str = "system",
        target_ref: Optional[str] = None,
        detail: str = "",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        ws = sanitize_workspace_id(workspace_id)
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO wf49_audit_events (audit_id, workspace_id, event_type, actor, target_ref, status, detail, metadata_json, recorded_at) "
                    "VALUES (:aid, :ws, :et, :act, :tr, :st, :dt, :mj, :ra)"
                ),
                {
                    "aid": new_uid("aud49"), "ws": ws, "et": event_type, "act": actor,
                    "tr": target_ref, "st": status, "dt": scrub_sensitive_text(detail, redact_pii=False)[0],
                    "mj": json.dumps(metadata or {}, default=str), "ra": _iso(utc_now()),
                },
            )
