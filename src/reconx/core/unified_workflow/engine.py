"""
ReconX Stage 49 — Dependency-Aware Workflow Orchestration Engine, Checkpoint Recovery & Partial-Failure Runtime.

Integrates Stage 8 coordination semantics cleanly with Stages 9–48 internal capabilities,
Stage 42 tool health awareness, Stage 49 evidence indexing, synthesis, local AI & reporting.
"""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from sqlalchemy.engine import Engine

from reconx.core.unified_workflow.catalogue import resolve_workflow_config
from reconx.core.unified_workflow.evidence_manager import UnifiedEvidenceManager
from reconx.core.unified_workflow.local_ai import (
    EvidenceAwareAiEngine,
    LocalAiProviderManager,
    NaturalLanguageIntelligenceAssistant,
)
from reconx.core.unified_workflow.models import (
    AiTaskType,
    EvidenceCategory,
    EvidenceFreshnessState,
    ReportCustomizationContract,
    ReportFormat,
    ReportType,
    StepRunContract,
    UnifiedStepStatus,
    UnifiedWorkflowConfig,
    UnifiedWorkflowStatus,
    WorkflowCheckpointContract,
    WorkflowDefinitionContract,
    WorkflowPlanContract,
    WorkflowRunContract,
    WorkflowStepContract,
    utc_now,
)
from reconx.core.unified_workflow.persistence import UnifiedWorkflowRepository
from reconx.core.unified_workflow.planner import (
    DependencyAwarePlanner,
    normalize_evidence_target,
    select_reusable_evidence,
)
from reconx.core.unified_workflow.reporting import UnifiedReportingEngine
from reconx.core.unified_workflow.security import Stage49SecurityError, sanitize_workspace_id, validate_authorized_scope
from reconx.core.unified_workflow.synthesis import DeterministicIntelligenceSynthesizer
from reconx.core.unified_workflow.templates import WorkflowTemplateManager


class UnifiedWorkflowOrchestrator:
    """
    Top-level Stage 49 orchestrator coordinating workflows across ReconX without duplicating
    underlying collection modules. Supports dry-run planning, checkpointing, restart resume,
    pause/cancel confirmation, partial failures, local AI & unified reporting.
    """

    def __init__(
        self,
        engine: Optional[Engine] = None,
        *,
        evidence_dir: Optional[Path] = None,
        report_dir: Optional[Path] = None,
        step_handlers: Optional[Dict[str, Callable[[WorkflowStepContract, str, UnifiedWorkflowConfig, Dict[str, Any]], Dict[str, Any]]]] = None,
        ai_runner: Optional[Callable[[Dict[str, Any], int], Dict[str, Any]]] = None,
    ) -> None:
        if engine is None:
            from reconx.core.database.session import sync_engine
            engine = sync_engine
        self.engine = engine
        self.repo = UnifiedWorkflowRepository(engine)
        self.templates = WorkflowTemplateManager()
        self.evidence = UnifiedEvidenceManager(self.repo, storage_dir=evidence_dir)
        self.synthesizer = DeterministicIntelligenceSynthesizer(self.repo)
        self.ai_engine = EvidenceAwareAiEngine(self.repo, local_runner=ai_runner)
        self.ai_providers = LocalAiProviderManager(self.repo)
        self.nl_assistant = NaturalLanguageIntelligenceAssistant(self.repo, self.synthesizer)
        self.reporting = UnifiedReportingEngine(self.repo, self.synthesizer, output_dir=report_dir)
        self.custom_handlers = dict(step_handlers or {})

    # ── Template & Workflow Definition Helpers ────────────────────────────
    def build_workflow_from_template(
        self,
        *,
        template_id: str,
        target_scope: str,
        workspace_id: str = "default",
        workflow_name: Optional[str] = None,
        disabled_steps: Optional[List[str]] = None,
        step_overrides: Optional[Dict[str, Dict[str, Any]]] = None,
        config_overrides: Optional[Dict[str, Any]] = None,
        profile: Optional[str] = None,
    ) -> tuple[WorkflowDefinitionContract, WorkflowPlanContract, UnifiedWorkflowConfig, List[str]]:
        ws = sanitize_workspace_id(workspace_id)
        tmpl = self.templates.get_template(template_id)
        cfg, resolved, warnings = resolve_workflow_config(
            profile=profile,
            template_defaults=tmpl.default_config,
            workflow_config=config_overrides,
        )
        validate_authorized_scope(target_scope, allow_local_harness=cfg.allow_local_harness)

        disabled_set = set(disabled_steps or [])
        steps: List[WorkflowStepContract] = []
        for st in tmpl.steps:
            sc = st.model_copy(deep=True)
            if sc.step_id in disabled_set:
                sc.enabled = False
            if step_overrides and sc.step_id in step_overrides:
                sc.config.update(step_overrides[sc.step_id])
            steps.append(sc)

        wf_id = f"wf49_{tmpl.template_id[:16]}_{utc_now().strftime('%H%M%S')}_{uuid.uuid4().hex[:6]}"
        raw_ev = self.repo.list_table(
            "wf49_evidence_index",
            workspace_id=ws,
            limit=500,
            extra_where="ORDER BY collected_at DESC",
        )
        expected_target = normalize_evidence_target(target_scope)
        existing_ev = [
            ev for ev in raw_ev
            if expected_target is not None and normalize_evidence_target(ev.get("target_scope")) == expected_target
        ]
        plan = DependencyAwarePlanner.build_plan(
            workflow_id=wf_id,
            template_id=tmpl.template_id,
            target_scope=target_scope,
            steps=steps,
            config=cfg,
            existing_evidence=existing_ev,
        )

        wf = WorkflowDefinitionContract(
            workflow_id=wf_id,
            name=workflow_name or tmpl.name,
            description=tmpl.description,
            template_id=tmpl.template_id,
            workspace_id=ws,
            target_scope=target_scope,
            steps=steps,
            execution_plan=plan,
            dependency_graph=plan.dependency_graph,
            selected_capabilities=sorted({s.capability_id for s in steps if s.enabled}),
            selected_tools=sorted({s.tool_id for s in steps if s.enabled}),
            status=UnifiedWorkflowStatus.READY if plan.valid else UnifiedWorkflowStatus.BLOCKED,
        )
        if not cfg.dry_run:
            self.templates.list_templates()
            self.repo.upsert_template(tmpl, workspace_id=ws)
            self.repo.save_workflow(wf)
            if cfg.audit_all_operations:
                self.repo.log_audit(workspace_id=ws, event_type="workflow_planned", status=wf.status.value, target_ref=wf.workflow_id, detail=f"template={template_id}, target={target_scope}")
        return wf, plan, cfg, warnings

    # ── Built-In Capability Dispatcher Across Stages 9–48 ─────────────────
    def _default_step_dispatch(
        self,
        step: WorkflowStepContract,
        target_scope: str,
        cfg: UnifiedWorkflowConfig,
        accumulated: Dict[str, Any],
        workspace_id: str,
        execution_id: str,
    ) -> Dict[str, Any]:
        cap = step.capability_id
        tool = step.tool_id

        if cap == "domain_intel":
            return {"domain": target_scope, "validated": True, "stage": "Stage 9"}
        if cap == "tool_health_preflight":
            from reconx.core.tools.registry import tool_registry
            inv = tool_registry.export_inventory()
            return {"installed_tools": inv.get("installed_tools", 0), "total_tools": inv.get("total_tools", 0), "stage": "Stage 42"}
        if cap in ("subdomain_enum", "dns_intel", "ip_asn_intel", "certificate_intel", "port_discovery", "service_detection", "tls_inspection", "http_probing", "crawling", "content_discovery", "js_analysis", "api_discovery", "parameter_intel", "tech_fingerprinting", "waf_cdn_hosting", "tech_lifecycle", "deduplication", "correlation", "historical_comparison"):
            # Summarize target-scoped persisted workspace intelligence without cross-target contamination
            norm_t = normalize_evidence_target(target_scope)
            host_pat = ""
            if norm_t:
                if norm_t[0] == "url":
                    from urllib.parse import urlsplit
                    host_pat = (urlsplit(norm_t[1]).hostname or "").lower()
                elif norm_t[0] == "host_port":
                    host_pat = norm_t[1].split(":", 1)[0].lower()
                else:
                    host_pat = norm_t[1].lower()
            if host_pat:
                cnt_assets = self.repo.safe_scalar(
                    "SELECT COUNT(*) FROM assets WHERE lower(value) = :h OR lower(value) LIKE :sub OR lower(COALESCE(normalized_value,'')) = :h OR lower(COALESCE(normalized_value,'')) LIKE :sub",
                    {"h": host_pat, "sub": f"%.{host_pat}"},
                )
                cnt_web = self.repo.safe_scalar(
                    "SELECT COUNT(*) FROM web_endpoints WHERE lower(COALESCE(normalized_url,'')) LIKE :uh OR lower(COALESCE(normalized_url,'')) LIKE :usub",
                    {"uh": f"%://{host_pat}%", "usub": f"%://%.{host_pat}%"},
                )
            else:
                cnt_assets = 0
                cnt_web = 0
            return {
                "capability": cap,
                "tool_id": tool,
                "target_scope": target_scope,
                "mode": "safe_adapter_or_db_synthesis",
                "assets_observed": cnt_assets,
                "web_endpoints_observed": cnt_web,
            }
        if cap == "graph_projection":
            from reconx.core.graph_explorer.models import GraphProjectionType
            from reconx.core.graph_explorer.persistence import GraphVisualizationRepository
            from reconx.core.graph_explorer.service import GraphExplorerService
            gsvc = GraphExplorerService(GraphVisualizationRepository(self.engine))
            gres = gsvc.query_graph(workspace_id=workspace_id, explicit_overrides={"projection": GraphProjectionType.FULL.value})
            return {"graph_nodes": len(gres.get("nodes", [])), "graph_edges": len(gres.get("edges", [])), "stage": "Stage 46"}
        if cap == "repo_intel":
            from reconx.core.repo_intel.service import RepoIntelService
            rsvc = RepoIntelService(self.engine)
            ov = rsvc.get_overview(workspace_id=workspace_id)
            return {"repo_overview": ov, "stage": "Stage 47"}
        if cap == "visual_intel":
            from reconx.core.visual_intel.service import VisualIntelService
            vsvc = VisualIntelService(self.engine)
            ov = vsvc.get_overview(workspace_id=workspace_id)
            return {"visual_overview": ov, "stage": "Stage 48"}
        if cap == "intelligence_synthesis":
            syn = self.synthesizer.synthesize(workspace_id=workspace_id, target_scope=target_scope, workflow_outputs=accumulated)
            accumulated["synthesis"] = syn.model_dump(mode="json")
            return accumulated["synthesis"]
        if cap == "evidence_indexing":
            idx_cnt = self.evidence.sync_cross_stage_evidence(workspace_id=workspace_id, target_scope=target_scope)
            ver = self.evidence.verify_workspace(workspace_id=workspace_id)
            return {"cross_stage_indexed": idx_cnt, "integrity_counts": ver["counts"], "stage": "Stage 49"}
        if cap == "local_ai":
            syn = self.synthesizer.synthesize(workspace_id=workspace_id, target_scope=target_scope, workflow_outputs=accumulated)
            aia = self.ai_engine.assess(workspace_id=workspace_id, target_scope=target_scope, task_type=AiTaskType.INTELLIGENCE_SUMMARIZATION, synthesis=syn, config=cfg)
            return {"assessment_id": aia.assessment_id, "ai_generated": aia.ai_generated, "model_name": aia.model_name, "reviewed_state": aia.reviewed_state}
        if cap == "reporting":
            fmt = ReportFormat(cfg.default_report_format)
            rtype = ReportType(cfg.default_report_type)
            rec, _txt = self.reporting.generate_and_persist(
                ReportCustomizationContract(
                    report_type=rtype,
                    output_format=fmt,
                    workspace_id=workspace_id,
                    target_scope=target_scope,
                    workflow_execution_id=execution_id,
                )
            )
            return {"report_id": rec.report_id, "format": rec.output_format.value, "sha256": rec.content_sha256}
        return {"capability": cap, "tool_id": tool, "status": "completed"}

    # ── Execution, Checkpointing, Resume, Cancel & Partial Failure ────────
    def execute_workflow(
        self,
        *,
        template_id: str,
        target_scope: str,
        workspace_id: str = "default",
        workflow_name: Optional[str] = None,
        disabled_steps: Optional[List[str]] = None,
        step_overrides: Optional[Dict[str, Dict[str, Any]]] = None,
        config_overrides: Optional[Dict[str, Any]] = None,
        profile: Optional[str] = None,
        cancel_after_wave: Optional[int] = None,
        interrupt_after_wave: Optional[int] = None,
        actor: str = "system",
    ) -> WorkflowRunContract:
        wf, plan, cfg, warnings = self.build_workflow_from_template(
            template_id=template_id,
            target_scope=target_scope,
            workspace_id=workspace_id,
            workflow_name=workflow_name,
            disabled_steps=disabled_steps,
            step_overrides=step_overrides,
            config_overrides=config_overrides,
            profile=profile,
        )
        run = WorkflowRunContract(
            workflow_id=wf.workflow_id,
            workflow_name=wf.name,
            template_id=wf.template_id,
            workspace_id=wf.workspace_id,
            target_scope=wf.target_scope,
            status=UnifiedWorkflowStatus.RUNNING if plan.valid else UnifiedWorkflowStatus.BLOCKED,
            started_at=utc_now(),
            warnings=warnings,
            errors=list(plan.validation_errors),
        )
        if not plan.valid:
            run.finished_at = utc_now()
            if not cfg.dry_run:
                self.repo.save_execution(run)
            return run

        step_map = {s.step_id: s for s in wf.steps}
        dec_map = {d.step_id: d for d in plan.step_decisions}
        for sid, st in step_map.items():
            dec = dec_map[sid]
            run.steps[sid] = StepRunContract(
                step_id=sid,
                capability_id=st.capability_id,
                tool_id=st.tool_id,
                status=UnifiedStepStatus.PENDING if dec.scheduled else UnifiedStepStatus.SKIPPED,
                freshness_state=dec.freshness_state,
                schedule_reason=dec.reason,
                skip_or_block_reason="" if dec.scheduled else dec.reason,
            )

        if cfg.dry_run:
            run.status = UnifiedWorkflowStatus.READY
            run.finished_at = utc_now()
            return run

        return self._run_waves(
            wf=wf,
            plan=plan,
            cfg=cfg,
            run=run,
            accumulated={},
            cancel_after_wave=cancel_after_wave,
            interrupt_after_wave=interrupt_after_wave,
            actor=actor,
        )

    def resume_execution(
        self,
        execution_id: str,
        *,
        workspace_id: str = "default",
        config_overrides: Optional[Dict[str, Any]] = None,
        actor: str = "system",
    ) -> WorkflowRunContract:
        """Restore execution & latest checkpoint from SQLite after interruption and execute remaining eligible steps."""
        ws = sanitize_workspace_id(workspace_id)
        ex_rows = self.repo.safe_rows("SELECT * FROM wf49_executions WHERE execution_id=:eid AND workspace_id=:ws", {"eid": execution_id, "ws": ws})
        if not ex_rows:
            raise KeyError(f"Execution '{execution_id}' not found in workspace '{ws}'.")
        ex_row = ex_rows[0]
        cp = self.repo.get_latest_checkpoint(execution_id, workspace_id=ws)
        wf_rows = self.repo.safe_rows("SELECT * FROM wf49_workflows WHERE workflow_id=:wid", {"wid": ex_row["workflow_id"]})
        if not wf_rows:
            raise KeyError(f"Workflow '{ex_row['workflow_id']}' not found for resume.")
        wf_row = wf_rows[0]
        steps = [WorkflowStepContract.model_validate(s) for s in json.loads(wf_row["steps_json"])]
        tmpl = self.templates.get_template(ex_row["template_id"]) if ex_row.get("template_id") else None
        saved_cfg = {}
        try:
            raw_snap = json.loads(ex_row.get("config_snapshot_json") or "{}")
            if isinstance(raw_snap, dict):
                saved_cfg = raw_snap
        except (ValueError, TypeError):
            saved_cfg = {}
        merged_cfg = {**saved_cfg, **(config_overrides or {})}
        cfg, _, warnings = resolve_workflow_config(
            template_defaults=tmpl.default_config if tmpl else None,
            workflow_config=merged_cfg or None,
        )
        # Re-validate target scope before resuming
        validate_authorized_scope(ex_row["target_scope"], allow_local_harness=cfg.allow_local_harness)
        raw_ev = self.repo.list_table(
            "wf49_evidence_index",
            workspace_id=ws,
            limit=500,
            extra_where="ORDER BY collected_at DESC",
        )
        expected_target = normalize_evidence_target(ex_row["target_scope"])
        existing_ev = [
            ev for ev in raw_ev
            if expected_target is not None and normalize_evidence_target(ev.get("target_scope")) == expected_target
        ]
        plan = DependencyAwarePlanner.build_plan(
            workflow_id=wf_row["workflow_id"],
            template_id=ex_row.get("template_id"),
            target_scope=ex_row["target_scope"],
            steps=steps,
            config=cfg,
            existing_evidence=existing_ev,
        )
        wf = WorkflowDefinitionContract(
            workflow_id=wf_row["workflow_id"],
            name=ex_row["workflow_name"],
            template_id=ex_row.get("template_id"),
            workspace_id=ws,
            target_scope=ex_row["target_scope"],
            steps=steps,
            execution_plan=plan,
            dependency_graph=plan.dependency_graph,
            status=UnifiedWorkflowStatus.RUNNING,
        )
        step_rows = {r["step_id"]: r for r in self.repo.list_table("wf49_steps", workspace_id=ws, limit=500, extra_where="AND execution_id=:eid", params={"eid": execution_id})}
        restored_steps: Dict[str, StepRunContract] = {}
        for st in steps:
            prev = step_rows.get(st.step_id)
            if prev:
                restored_steps[st.step_id] = StepRunContract(
                    step_id=st.step_id,
                    capability_id=st.capability_id,
                    tool_id=st.tool_id,
                    status=UnifiedStepStatus(prev["status"]),
                    freshness_state=EvidenceFreshnessState(prev["freshness_state"]),
                    attempts=int(prev["attempts"]),
                    schedule_reason=prev["schedule_reason"],
                    skip_or_block_reason=prev["skip_or_block_reason"],
                    output_refs=json.loads(prev.get("output_refs_json") or "{}"),
                    evidence_ids=json.loads(prev.get("evidence_ids_json") or "[]"),
                    error_message=prev.get("error_message"),
                    duration_ms=float(prev.get("duration_ms") or 0.0),
                )
            else:
                restored_steps[st.step_id] = StepRunContract(step_id=st.step_id, capability_id=st.capability_id, tool_id=st.tool_id)

        accumulated = json.loads(cp["accumulated_outputs_json"]) if cp else json.loads(ex_row.get("result_refs_json") or "{}")
        ev_ids = json.loads(cp["accumulated_evidence_ids_json"]) if cp else json.loads(ex_row.get("evidence_ids_json") or "[]")
        run = WorkflowRunContract(
            execution_id=execution_id,
            workflow_id=wf.workflow_id,
            workflow_name=wf.name,
            template_id=wf.template_id,
            workspace_id=ws,
            target_scope=wf.target_scope,
            status=UnifiedWorkflowStatus.RUNNING,
            resume_checkpoint_id=cp["checkpoint_id"] if cp else None,
            steps=restored_steps,
            result_refs=accumulated,
            evidence_ids=ev_ids,
            warnings=warnings,
            audit_history=[{"event": "resumed_from_checkpoint", "checkpoint_id": cp["checkpoint_id"] if cp else None, "at": utc_now().isoformat()}],
        )
        if cfg.audit_all_operations:
            self.repo.log_audit(workspace_id=ws, event_type="workflow_resumed", status="running", actor=actor, target_ref=execution_id, detail=f"checkpoint={run.resume_checkpoint_id}")
        return self._run_waves(wf=wf, plan=plan, cfg=cfg, run=run, accumulated=accumulated, actor=actor)

    def _run_waves(
        self,
        *,
        wf: WorkflowDefinitionContract,
        plan: WorkflowPlanContract,
        cfg: UnifiedWorkflowConfig,
        run: WorkflowRunContract,
        accumulated: Dict[str, Any],
        cancel_after_wave: Optional[int] = None,
        interrupt_after_wave: Optional[int] = None,
        actor: str = "system",
    ) -> WorkflowRunContract:
        step_map = {s.step_id: s for s in wf.steps}
        dec_map = {d.step_id: d for d in plan.step_decisions}
        expected_target = normalize_evidence_target(wf.target_scope)
        mandatory_failed = False
        halted_early = False
        seq_no = 0
        self.repo.save_execution(run, config_snapshot=cfg.model_dump(exclude={"resolved_entries"}))

        for wave in plan.waves:
            # Wave-level cancellation / interruption checks
            if cancel_after_wave is not None and wave.wave_index >= cancel_after_wave:
                run.cancellation_requested = True
                run.status = UnifiedWorkflowStatus.CANCELLING
                run.cancellation_confirmed = True
                run.status = UnifiedWorkflowStatus.CANCELLED
                for sid, srec in run.steps.items():
                    if srec.status == UnifiedStepStatus.PENDING:
                        srec.status = UnifiedStepStatus.CANCELLED
                        srec.skip_or_block_reason = "Workflow cancelled by operator."
                break
            if interrupt_after_wave is not None and wave.wave_index >= interrupt_after_wave:
                run.status = UnifiedWorkflowStatus.PAUSED
                halted_early = True
                break

            for sid in wave.step_ids:
                st = step_map[sid]
                srec = run.steps[sid]

                # Already completed / reused / skipped prior to resume? Preserve!
                if srec.status in (UnifiedStepStatus.COMPLETED, UnifiedStepStatus.REUSED, UnifiedStepStatus.SKIPPED, UnifiedStepStatus.COMPLETED_WITH_WARNINGS):
                    continue

                # Scope revalidation before every active step
                if cfg.strict_scope_isolation:
                    try:
                        validate_authorized_scope(wf.target_scope, allow_local_harness=cfg.allow_local_harness)
                    except Stage49SecurityError as exc:
                        srec.status = UnifiedStepStatus.FAILED
                        srec.error_message = str(exc)
                        run.errors.append(str(exc))
                        if st.mandatory:
                            mandatory_failed = True
                        continue

                # Dependency failure propagation
                blocked_deps = [
                    d for d in st.depends_on
                    if run.steps[d].status in (UnifiedStepStatus.FAILED, UnifiedStepStatus.TIMED_OUT, UnifiedStepStatus.BLOCKED_DEPENDENCY)
                ]
                if blocked_deps:
                    srec.status = UnifiedStepStatus.BLOCKED_DEPENDENCY
                    srec.skip_or_block_reason = f"Blocked due to failed upstream dependency: {', '.join(blocked_deps)}"
                    continue

                # Reuse fresh verified target-matched evidence safely without duplicate execution
                if srec.freshness_state == EvidenceFreshnessState.REUSED_EXISTING and cfg.allow_step_reuse:
                    dec = dec_map.get(sid)
                    cand_ids = list(dec.reused_evidence_ids) if dec else []
                    verified_ids: List[str] = []
                    for cid in cand_ids:
                        ev_rows = self.repo.safe_rows(
                            "SELECT evidence_id, target_scope, source_tool, step_id, integrity_state FROM wf49_evidence_index WHERE evidence_id=:eid AND workspace_id=:ws",
                            {"eid": cid, "ws": wf.workspace_id},
                        )
                        if not ev_rows:
                            continue
                        erow = ev_rows[0]
                        if (
                            expected_target is not None
                            and normalize_evidence_target(erow.get("target_scope")) == expected_target
                            and erow.get("source_tool") == st.tool_id
                            and erow.get("step_id") == st.step_id
                            and erow.get("integrity_state") == "verified"
                        ):
                            verified_ids.append(cid)
                    if verified_ids:
                        srec.status = UnifiedStepStatus.REUSED
                        srec.evidence_ids = list(dict.fromkeys(verified_ids))
                        for vid in srec.evidence_ids:
                            if vid not in run.evidence_ids:
                                run.evidence_ids.append(vid)
                        srec.started_at = utc_now()
                        srec.finished_at = utc_now()
                        continue
                    # Never mark a step REUSED without verified target-matching evidence IDs; re-collect instead
                    srec.freshness_state = EvidenceFreshnessState.NEWLY_COLLECTED
                    srec.schedule_reason = "Reusable evidence verification failed; executing fresh collection."

                # Bounded retry loop honoring external-billable prohibition
                max_att = 1
                if cfg.allow_retry_transient and not (st.retry_policy.externally_billable and not cfg.allow_retry_billable_external):
                    max_att = 1 + max(0, min(cfg.max_retries, st.retry_policy.max_retries))

                srec.started_at = utc_now()
                t0 = time.perf_counter()
                out_data: Optional[Dict[str, Any]] = None
                last_err: Optional[str] = None
                used_method = "default_dispatch"
                for att in range(1, max_att + 1):
                    srec.attempts = att
                    try:
                        handler = self.custom_handlers.get(sid) or self.custom_handlers.get(st.tool_id) or self.custom_handlers.get(st.capability_id)
                        if handler is not None:
                            used_method = "custom_handler"
                            out_data = handler(st, wf.target_scope, cfg, accumulated)
                        else:
                            used_method = "default_dispatch"
                            out_data = self._default_step_dispatch(st, wf.target_scope, cfg, accumulated, wf.workspace_id, run.execution_id)
                        last_err = None
                        break
                    except Exception as exc:
                        last_err = str(exc)
                        if att < max_att:
                            time.sleep(min(0.05, cfg.retry_backoff_seconds))

                srec.duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                srec.finished_at = utc_now()
                if last_err is None and out_data is not None:
                    srec.status = UnifiedStepStatus.COMPLETED
                    srec.freshness_state = EvidenceFreshnessState.NEWLY_COLLECTED
                    srec.output_refs = out_data
                    accumulated[sid] = out_data
                    if "report_id" in out_data:
                        run.report_ids.append(str(out_data["report_id"]))
                    if cfg.enable_evidence_indexing:
                        ev = self.evidence.store_and_index_evidence(
                            workspace_id=wf.workspace_id,
                            target_scope=wf.target_scope,
                            evidence_type=EvidenceCategory.NORMALIZED_OBSERVATION,
                            source_tool=st.tool_id,
                            workflow_id=wf.workflow_id,
                            execution_id=run.execution_id,
                            step_id=sid,
                            payload=out_data,
                            config_snapshot=st.config,
                            provenance={
                                "source_tool": st.tool_id,
                                "execution_id": run.execution_id,
                                "step_id": sid,
                                "capability_id": st.capability_id,
                                "collection_method": used_method,
                                "target_type": expected_target[0] if expected_target else "unknown",
                                "target_identity": expected_target[1] if expected_target else wf.target_scope,
                            },
                            summary_text=f"Step {sid} ({st.capability_id}) output for {wf.target_scope}",
                            redact=cfg.redact_secrets_and_pii,
                            actor=actor,
                        )
                        ev_id_clean = str(getattr(ev, "evidence_id", "") or "").strip()
                        if ev_id_clean:
                            srec.evidence_ids.append(ev_id_clean)
                            if ev_id_clean not in run.evidence_ids:
                                run.evidence_ids.append(ev_id_clean)
                else:
                    srec.status = UnifiedStepStatus.FAILED
                    srec.error_message = last_err or "Unknown step error"
                    run.errors.append(f"[{sid}] {srec.error_message}")
                    if st.mandatory or st.failure_policy == "stop":
                        mandatory_failed = True
                        if st.failure_policy == "stop":
                            halted_early = True
                            break

            if cfg.enable_checkpointing:
                seq_no += 1
                completed_ids = [k for k, v in run.steps.items() if v.status in (UnifiedStepStatus.COMPLETED, UnifiedStepStatus.REUSED)]
                pending_ids = [k for k, v in run.steps.items() if v.status == UnifiedStepStatus.PENDING]
                failed_ids = [k for k, v in run.steps.items() if v.status == UnifiedStepStatus.FAILED]
                self.repo.save_checkpoint(
                    WorkflowCheckpointContract(
                        execution_id=run.execution_id,
                        workspace_id=wf.workspace_id,
                        sequence_no=seq_no,
                        workflow_status=run.status,
                        completed_step_ids=completed_ids,
                        pending_step_ids=pending_ids,
                        failed_step_ids=failed_ids,
                        accumulated_outputs=accumulated,
                        accumulated_evidence_ids=run.evidence_ids,
                    )
                )
            if halted_early and mandatory_failed:
                break

        # Final accurate workflow status evaluation (NEVER report completed if mandatory steps failed or required evidence is missing!)
        missing_ev_steps: List[str] = []
        if cfg.enable_evidence_indexing and run.status not in (UnifiedWorkflowStatus.CANCELLED, UnifiedWorkflowStatus.PAUSED):
            for sid, srec in run.steps.items():
                st_def = step_map.get(sid)
                if (
                    st_def
                    and st_def.evidence_requirements
                    and srec.status in (UnifiedStepStatus.COMPLETED, UnifiedStepStatus.REUSED, UnifiedStepStatus.COMPLETED_WITH_WARNINGS)
                    and not any(str(e or "").strip() for e in srec.evidence_ids)
                ):
                    missing_ev_steps.append(sid)
                    srec.status = UnifiedStepStatus.FAILED
                    srec.error_message = "Required evidence missing for completed/reused step."
                    run.errors.append(f"[{sid}] {srec.error_message}")
                    if st_def.mandatory:
                        mandatory_failed = True

        total_n = max(1, len(run.steps))
        done_n = sum(1 for s in run.steps.values() if s.status in (UnifiedStepStatus.COMPLETED, UnifiedStepStatus.REUSED, UnifiedStepStatus.SKIPPED, UnifiedStepStatus.COMPLETED_WITH_WARNINGS))
        run.progress_pct = round((done_n / float(total_n)) * 100.0, 1)
        run.result_refs = accumulated

        if run.status not in (UnifiedWorkflowStatus.CANCELLED, UnifiedWorkflowStatus.PAUSED):
            has_failures = bool(missing_ev_steps) or any(s.status in (UnifiedStepStatus.FAILED, UnifiedStepStatus.TIMED_OUT, UnifiedStepStatus.BLOCKED_DEPENDENCY) for s in run.steps.values())
            if mandatory_failed:
                run.status = UnifiedWorkflowStatus.FAILED
            elif has_failures:
                run.status = UnifiedWorkflowStatus.PARTIALLY_COMPLETED if (cfg.allow_partial_completion and done_n > 0) else UnifiedWorkflowStatus.FAILED
            elif run.warnings or any(s.status == UnifiedStepStatus.COMPLETED_WITH_WARNINGS for s in run.steps.values()):
                run.status = UnifiedWorkflowStatus.COMPLETED_WITH_WARNINGS
            else:
                run.status = UnifiedWorkflowStatus.COMPLETED
            run.finished_at = utc_now()

        self.repo.save_execution(run, config_snapshot=cfg.model_dump(exclude={"resolved_entries"}))
        if cfg.audit_all_operations:
            self.repo.log_audit(workspace_id=wf.workspace_id, event_type="workflow_finished", status=run.status.value, actor=actor, target_ref=run.execution_id, detail=f"steps={len(run.steps)}, evidence={len(run.evidence_ids)}")
        return run
