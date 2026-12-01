"""
ReconX Stage 49 — Unified Workflow Orchestration, Local AI, Evidence & Reporting REST API.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy import text

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import User
from reconx.core.parameters.registry import parameter_registry
from reconx.core.unified_workflow import (
    AiTaskType,
    MANDATORY_STAGE49_GUARDS,
    ReportCustomizationContract,
    ReportFormat,
    ReportType,
    STAGE49_VERSION,
    Stage49SecurityError,
    UNIFIED_WORKFLOW_PROFILES,
    UnifiedWorkflowConfig,
    UnifiedWorkflowOrchestrator,
    get_stage49_parameter_schema,
    resolve_safe_storage_file,
    sanitize_workspace_id,
)

router = APIRouter(tags=["stage49-unified-workflow"])


def _orch() -> UnifiedWorkflowOrchestrator:
    return UnifiedWorkflowOrchestrator()


class CloneTemplateRequest(BaseModel):
    new_template_id: str = Field(..., min_length=2, max_length=64)
    new_name: str = Field(..., min_length=2, max_length=128)
    disabled_steps: List[str] = Field(default_factory=list)
    default_config: Dict[str, Any] = Field(default_factory=dict)


class PlanOrRunRequest(BaseModel):
    template_id: str = Field(default="comprehensive_intelligence_workflow")
    target_scope: str = Field(..., min_length=1, max_length=256)
    workspace_id: str = Field(default="default", max_length=64)
    workflow_name: Optional[str] = None
    profile: Optional[str] = None
    disabled_steps: List[str] = Field(default_factory=list)
    config_overrides: Dict[str, Any] = Field(default_factory=dict)
    step_overrides: Dict[str, Dict[str, Any]] = Field(default_factory=dict)


class AiAssessRequest(BaseModel):
    workspace_id: str = Field(default="default", max_length=64)
    target_scope: str = Field(default="*", max_length=256)
    task_type: str = Field(default="intelligence_summarization")
    enable_local_ai: bool = False
    model: str = "auto"


class AiQueryRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=2000)
    workspace_id: str = Field(default="default", max_length=64)
    target_scope: str = Field(default="*", max_length=256)
    limit: int = Field(default=20, ge=1, le=200)


class AiReviewRequest(BaseModel):
    workspace_id: str = Field(default="default", max_length=64)
    review_state: str = Field(..., pattern="^(confirmed|rejected|unreviewed)$")


class ReportGenerateRequest(BaseModel):
    workspace_id: str = Field(default="default", max_length=64)
    target_scope: str = Field(default="*", max_length=256)
    report_type: str = Field(default="executive_intelligence")
    output_format: str = Field(default="json")
    workflow_execution_id: Optional[str] = None
    include_sections: List[str] = Field(default_factory=list)
    exclude_sections: List[str] = Field(default_factory=list)
    include_screenshots: bool = True
    include_ai_summaries: bool = True


# ── Workflows & Parameter Audit ─────────────────────────────────────────────
@router.get("/overview")
def get_stage49_overview(
    workspace_id: str = Query(default="default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    orch = _orch()
    ws = sanitize_workspace_id(workspace_id)
    sch = get_stage49_parameter_schema()
    return {
        "version": STAGE49_VERSION,
        "workspace_id": ws,
        "templates_count": len(orch.templates.list_templates()),
        "executions_count": len(orch.repo.list_table("wf49_executions", workspace_id=ws, limit=500)),
        "evidence_count": len(orch.repo.list_table("wf49_evidence_index", workspace_id=ws, limit=500)),
        "ai_assessments_count": len(orch.repo.list_table("wf49_ai_assessments", workspace_id=ws, limit=500)),
        "reports_count": len(orch.repo.list_table("wf49_reports", workspace_id=ws, limit=500)),
        "parameter_schema": {"total": sch.total_parameters, "booleans": sch.boolean_count, "mandatory_guards": sorted(MANDATORY_STAGE49_GUARDS)},
    }


@router.get("/templates")
def list_templates(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    tmpls = [t.model_dump(mode="json") for t in _orch().templates.list_templates()]
    return {"templates": tmpls, "profiles": UNIFIED_WORKFLOW_PROFILES}


@router.post("/templates/{template_id}/clone")
def clone_template(
    template_id: str,
    req: CloneTemplateRequest,
    workspace_id: str = Query(default="default"),
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    orch = _orch()
    try:
        cloned = orch.templates.clone_template(
            template_id,
            new_template_id=req.new_template_id,
            new_name=req.new_name,
            disabled_steps=req.disabled_steps,
            default_config=req.default_config,
        )
        orch.repo.upsert_template(cloned, workspace_id=workspace_id)
        return cloned.model_dump(mode="json")
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/workflows/plan")
def plan_workflow(req: PlanOrRunRequest, current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    orch = _orch()
    try:
        overrides = dict(req.config_overrides)
        overrides["dry_run"] = True
        wf, plan, cfg, warnings = orch.build_workflow_from_template(
            template_id=req.template_id,
            target_scope=req.target_scope,
            workspace_id=req.workspace_id,
            workflow_name=req.workflow_name,
            disabled_steps=req.disabled_steps,
            step_overrides=req.step_overrides,
            config_overrides=overrides,
            profile=req.profile,
        )
        return {"workflow": wf.model_dump(mode="json"), "plan": plan.model_dump(mode="json"), "warnings": warnings}
    except (KeyError, ValueError, Stage49SecurityError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/workflows/run")
def run_workflow(req: PlanOrRunRequest, current_user: User = Depends(require_operator)) -> Dict[str, Any]:
    orch = _orch()
    try:
        run = orch.execute_workflow(
            template_id=req.template_id,
            target_scope=req.target_scope,
            workspace_id=req.workspace_id,
            workflow_name=req.workflow_name,
            disabled_steps=req.disabled_steps,
            step_overrides=req.step_overrides,
            config_overrides=req.config_overrides,
            profile=req.profile,
            actor=str(getattr(current_user, "username", "operator")),
        )
        return run.model_dump(mode="json")
    except (KeyError, ValueError, Stage49SecurityError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/executions")
def list_executions(workspace_id: str = Query(default="default"), current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    rows = _orch().repo.list_table("wf49_executions", workspace_id=workspace_id, limit=200)
    return {"executions": rows, "total": len(rows)}


@router.get("/executions/{execution_id}")
def get_execution_detail(execution_id: str, workspace_id: str = Query(default="default"), current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    orch = _orch()
    ws = sanitize_workspace_id(workspace_id)
    ex = orch.repo.safe_rows("SELECT * FROM wf49_executions WHERE execution_id=:eid AND workspace_id=:ws", {"eid": execution_id, "ws": ws})
    if not ex:
        raise HTTPException(status_code=404, detail="Execution not found.")
    steps = orch.repo.list_table("wf49_steps", workspace_id=ws, limit=200, extra_where="AND execution_id=:eid", params={"eid": execution_id})
    cps = orch.repo.list_table("wf49_checkpoints", workspace_id=ws, limit=50, extra_where="AND execution_id=:eid", params={"eid": execution_id})
    return {"execution": ex[0], "steps": steps, "checkpoints": cps}


@router.post("/executions/{execution_id}/resume")
def resume_execution(execution_id: str, workspace_id: str = Query(default="default"), current_user: User = Depends(require_operator)) -> Dict[str, Any]:
    try:
        res = _orch().resume_execution(execution_id, workspace_id=workspace_id, actor=str(getattr(current_user, "username", "operator")))
        return res.model_dump(mode="json")
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (ValueError, Stage49SecurityError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/parameter-audit")
def get_parameter_audit(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    return parameter_registry.get_coverage_audit()


# ── Local AI Workspace ──────────────────────────────────────────────────────
@router.get("/ai/status")
def get_ai_status(endpoint: str = Query(default="http://127.0.0.1:11434"), current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    try:
        cfg = UnifiedWorkflowConfig(local_ai_endpoint=endpoint)
        return _orch().ai_providers.detect_status(cfg).model_dump(mode="json")
    except Stage49SecurityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/ai/assess")
def run_ai_assess(req: AiAssessRequest, current_user: User = Depends(require_operator)) -> Dict[str, Any]:
    orch = _orch()
    try:
        syn = orch.synthesizer.synthesize(workspace_id=req.workspace_id, target_scope=req.target_scope)
        cfg = UnifiedWorkflowConfig(enable_local_ai=req.enable_local_ai, local_ai_model=req.model)
        aia = orch.ai_engine.assess(
            workspace_id=req.workspace_id,
            target_scope=req.target_scope,
            task_type=AiTaskType(req.task_type),
            synthesis=syn,
            config=cfg,
        )
        return aia.model_dump(mode="json")
    except (ValueError, Stage49SecurityError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/ai/query")
def query_nl(req: AiQueryRequest, current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    return _orch().nl_assistant.query(question=req.question, workspace_id=req.workspace_id, target_scope=req.target_scope, limit=req.limit)


@router.get("/ai/assessments")
def list_ai_assessments(workspace_id: str = Query(default="default"), current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    rows = _orch().repo.list_table("wf49_ai_assessments", workspace_id=workspace_id, limit=200)
    return {"assessments": rows, "total": len(rows)}


@router.post("/ai/assessments/{assessment_id}/review")
def review_ai(assessment_id: str, req: AiReviewRequest, current_user: User = Depends(require_operator)) -> Dict[str, Any]:
    orch = _orch()
    with orch.repo.engine.begin() as conn:
        res = conn.execute(
            text("UPDATE wf49_ai_assessments SET reviewed_state=:st WHERE assessment_id=:id AND workspace_id=:ws"),
            {"st": req.review_state, "id": assessment_id, "ws": sanitize_workspace_id(req.workspace_id)},
        )
        if res.rowcount == 0:
            raise HTTPException(status_code=404, detail="AI assessment not found.")
    return {"updated": True, "assessment_id": assessment_id, "reviewed_state": req.review_state}


# ── Unified Evidence Workspace ──────────────────────────────────────────────
@router.post("/evidence/sync")
def sync_evidence(workspace_id: str = Query(default="default"), current_user: User = Depends(require_operator)) -> Dict[str, Any]:
    cnt = _orch().evidence.sync_cross_stage_evidence(workspace_id=workspace_id)
    return {"indexed": cnt, "workspace_id": sanitize_workspace_id(workspace_id)}


@router.get("/evidence")
def list_evidence(workspace_id: str = Query(default="default"), current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    rows = _orch().repo.list_table("wf49_evidence_index", workspace_id=workspace_id, limit=300)
    return {"evidence": rows, "total": len(rows)}


@router.get("/evidence/{evidence_id}/verify")
def verify_single_evidence(evidence_id: str, workspace_id: str = Query(default="default"), current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    return _orch().evidence.verify_integrity(evidence_id, workspace_id=workspace_id)


@router.get("/evidence/{evidence_id}/content")
def read_evidence_content(evidence_id: str, workspace_id: str = Query(default="default"), current_user: User = Depends(get_current_user)) -> Response:
    try:
        txt = _orch().evidence.read_artifact_safe(evidence_id, workspace_id=workspace_id)
        return Response(content=txt, media_type="text/plain; charset=utf-8", headers={"X-Content-Type-Options": "nosniff"})
    except Stage49SecurityError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# ── Unified Reporting Workspace ─────────────────────────────────────────────
@router.get("/reports")
def list_reports(workspace_id: str = Query(default="default"), current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    rows = _orch().repo.list_table("wf49_reports", workspace_id=workspace_id, limit=200)
    return {"reports": rows, "total": len(rows)}


@router.post("/reports/generate")
def generate_unified_report(req: ReportGenerateRequest, current_user: User = Depends(require_operator)) -> Dict[str, Any]:
    orch = _orch()
    try:
        spec = ReportCustomizationContract(
            workspace_id=req.workspace_id,
            target_scope=req.target_scope,
            report_type=ReportType(req.report_type),
            output_format=ReportFormat(req.output_format),
            workflow_execution_id=req.workflow_execution_id,
            include_sections=req.include_sections,
            exclude_sections=req.exclude_sections,
            include_screenshots=req.include_screenshots,
            include_ai_summaries=req.include_ai_summaries,
        )
        rec, rendered = orch.reporting.generate_and_persist(spec)
        return {"report": rec.model_dump(mode="json"), "preview": rendered[:2000]}
    except (ValueError, Stage49SecurityError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/reports/{report_id}/verify")
def verify_report(report_id: str, workspace_id: str = Query(default="default"), current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    return _orch().reporting.verify_report_integrity(report_id, workspace_id=workspace_id)


@router.get("/reports/{report_id}/content")
def get_report_content(report_id: str, workspace_id: str = Query(default="default"), current_user: User = Depends(get_current_user)) -> Response:
    orch = _orch()
    ws = sanitize_workspace_id(workspace_id)
    rows = orch.repo.safe_rows("SELECT * FROM wf49_reports WHERE report_id=:id AND workspace_id=:ws", {"id": report_id, "ws": ws})
    if not rows:
        raise HTTPException(status_code=404, detail="Report not found in workspace.")
    try:
        fpath = resolve_safe_storage_file(orch.reporting.output_dir, rows[0]["file_rel_path"])
        return Response(content=fpath.read_text(encoding="utf-8"), media_type="text/plain; charset=utf-8", headers={"X-Content-Type-Options": "nosniff"})
    except (FileNotFoundError, Stage49SecurityError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
