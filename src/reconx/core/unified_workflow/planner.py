"""
ReconX Stage 49 — Dependency-Aware DAG Planner & Evidence Freshness Evaluator.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from reconx.core.unified_workflow.models import (
    EvidenceFreshnessState,
    ExecutionPlanWave,
    PlannedStepDecision,
    UnifiedWorkflowConfig,
    WorkflowPlanContract,
    WorkflowStepContract,
)
from reconx.core.unified_workflow.security import Stage49SecurityError, validate_authorized_scope


class DagValidationError(ValueError):
    """Raised when a workflow DAG has cycles, duplicate IDs, or broken dependencies."""


def _parse_dt(val: Any) -> Optional[datetime]:
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
    if isinstance(val, str) and val:
        try:
            dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            return None
    return None


def evaluate_step_freshness(
    step: WorkflowStepContract,
    *,
    existing_evidence: List[Dict[str, Any]],
    cfg: UnifiedWorkflowConfig,
) -> tuple[EvidenceFreshnessState, str]:
    """Determine whether valid, non-stale evidence exists so redundant collection can be skipped safely."""
    if not cfg.allow_step_reuse:
        return EvidenceFreshnessState.NOT_REFRESHED, "Step reuse disabled by configuration."
    ttl = step.freshness_ttl_seconds if step.freshness_ttl_seconds is not None else cfg.freshness_ttl_seconds
    if ttl <= 0:
        return EvidenceFreshnessState.EXPIRED_STALE, "Freshness TTL <= 0 requires fresh collection."

    now = datetime.now(timezone.utc)
    candidates = [
        ev for ev in existing_evidence
        if (ev.get("source_tool") == step.tool_id or ev.get("step_id") == step.step_id or ev.get("evidence_type") == step.capability_id)
    ]
    if not candidates:
        return EvidenceFreshnessState.NOT_REFRESHED, "No prior evidence found in workspace."

    verified = [c for c in candidates if c.get("integrity_state") == "verified"]
    if not verified:
        return EvidenceFreshnessState.FAILED_REFRESH, "Existing evidence failed integrity verification; re-collection required."

    newest_dt: Optional[datetime] = None
    for c in verified:
        dt = _parse_dt(c.get("collected_at"))
        if dt and (newest_dt is None or dt > newest_dt):
            newest_dt = dt
    if newest_dt is None:
        return EvidenceFreshnessState.EXPIRED_STALE, "Prior evidence missing valid timestamp."

    age_s = (now - newest_dt).total_seconds()
    if age_s <= ttl:
        return EvidenceFreshnessState.REUSED_EXISTING, f"Valid verified evidence age {int(age_s)}s <= TTL {ttl}s."
    return EvidenceFreshnessState.EXPIRED_STALE, f"Prior evidence age {int(age_s)}s exceeds TTL {ttl}s."


_CAPABILITY_SWITCH_MAP: Dict[str, str] = {
    "domain_intel": "enable_domain_discovery",
    "subdomain_enum": "enable_subdomain_enum",
    "dns_intel": "enable_dns_intel",
    "ip_asn_intel": "enable_ip_asn_intel",
    "certificate_intel": "enable_certificate_intel",
    "port_discovery": "enable_port_discovery",
    "service_detection": "enable_service_detection",
    "tls_inspection": "enable_tls_inspection",
    "http_probing": "enable_http_probing",
    "crawling": "enable_crawling",
    "content_discovery": "enable_content_discovery",
    "js_analysis": "enable_js_analysis",
    "api_discovery": "enable_api_discovery",
    "parameter_intel": "enable_parameter_intel",
    "tech_fingerprinting": "enable_tech_fingerprinting",
    "waf_cdn_hosting": "enable_waf_cdn_hosting",
    "external_providers": "enable_external_providers",
    "tech_lifecycle": "enable_tech_lifecycle",
    "tool_health_preflight": "enable_tool_health_preflight",
    "deduplication": "enable_deduplication",
    "correlation": "enable_correlation",
    "historical_comparison": "enable_historical_comparison",
    "graph_projection": "enable_graph_projection",
    "repo_intel": "enable_repo_intel",
    "visual_intel": "enable_visual_intel",
    "intelligence_synthesis": "enable_intelligence_synthesis",
    "evidence_indexing": "enable_evidence_indexing",
    "local_ai": "enable_local_ai",
    "reporting": "auto_generate_report",
}


class DependencyAwarePlanner:
    """Validates scope, dependencies, cycles & produces explainable topological execution waves."""

    @staticmethod
    def build_plan(
        *,
        workflow_id: str,
        template_id: Optional[str],
        target_scope: str,
        steps: List[WorkflowStepContract],
        config: UnifiedWorkflowConfig,
        existing_evidence: Optional[List[Dict[str, Any]]] = None,
    ) -> WorkflowPlanContract:
        errors: List[str] = []

        # 1. Strict authorized target scope check
        try:
            validate_authorized_scope(target_scope, allow_local_harness=config.allow_local_harness)
        except Stage49SecurityError as exc:
            errors.append(str(exc))

        if not steps:
            errors.append("Workflow must define at least one step.")
            return WorkflowPlanContract(workflow_id=workflow_id, template_id=template_id, target_scope=target_scope, valid=False, validation_errors=errors)

        step_map: Dict[str, WorkflowStepContract] = {}
        for st in steps:
            if st.step_id in step_map:
                errors.append(f"Duplicate step_id '{st.step_id}'.")
            step_map[st.step_id] = st

        # 2. Missing dependency & cycle detection via Kahn's algorithm
        adj: Dict[str, List[str]] = {st.step_id: [] for st in steps}
        indeg: Dict[str, int] = {st.step_id: 0 for st in steps}
        dep_graph: Dict[str, List[str]] = {}
        for st in steps:
            dep_graph[st.step_id] = list(st.depends_on)
            for dep in st.depends_on:
                if dep not in step_map:
                    errors.append(f"Step '{st.step_id}' depends on missing step '{dep}'.")
                elif dep == st.step_id:
                    errors.append(f"Step '{st.step_id}' cannot depend on itself.")
                else:
                    adj[dep].append(st.step_id)
                    indeg[st.step_id] += 1

        waves: List[ExecutionPlanWave] = []
        if not any("missing step" in e or "cannot depend" in e or "Duplicate" in e for e in errors):
            cur = [sid for sid, d in indeg.items() if d == 0]
            visited = 0
            w_idx = 0
            while cur:
                waves.append(ExecutionPlanWave(wave_index=w_idx, step_ids=list(cur), parallelizable=len(cur) > 1))
                w_idx += 1
                nxt: List[str] = []
                for sid in cur:
                    visited += 1
                    for ch in adj[sid]:
                        indeg[ch] -= 1
                        if indeg[ch] == 0:
                            nxt.append(ch)
                cur = nxt
            if visited != len(step_map):
                errors.append("Circular dependency cycle detected in workflow DAG.")

        # 3. Evaluate enablement, external provider consent & freshness reuse per step
        ev_rows = existing_evidence or []
        decisions: List[PlannedStepDecision] = []
        for st in steps:
            cap_flag = _CAPABILITY_SWITCH_MAP.get(st.capability_id)
            if not st.enabled:
                decisions.append(PlannedStepDecision(step_id=st.step_id, capability_id=st.capability_id, tool_id=st.tool_id, scheduled=False, reason="Step explicitly disabled in workflow template/definition.", depends_on=st.depends_on))
                continue
            if cap_flag and not getattr(config, cap_flag, True):
                decisions.append(PlannedStepDecision(step_id=st.step_id, capability_id=st.capability_id, tool_id=st.tool_id, scheduled=False, reason=f"Capability '{st.capability_id}' disabled by configuration flag '{cap_flag}'.", depends_on=st.depends_on))
                continue
            if st.capability_id == "external_providers" and config.require_external_provider_consent and not config.enable_external_providers:
                decisions.append(PlannedStepDecision(step_id=st.step_id, capability_id=st.capability_id, tool_id=st.tool_id, scheduled=False, reason="External providers require explicit enablement and consent.", depends_on=st.depends_on))
                continue

            fstate, freason = evaluate_step_freshness(st, existing_evidence=ev_rows, cfg=config)
            if fstate == EvidenceFreshnessState.REUSED_EXISTING:
                decisions.append(PlannedStepDecision(
                    step_id=st.step_id, capability_id=st.capability_id, tool_id=st.tool_id,
                    scheduled=True, reason=f"Scheduled for reuse: {freason}", freshness_state=fstate,
                    depends_on=st.depends_on, resolved_config=st.config,
                ))
            else:
                decisions.append(PlannedStepDecision(
                    step_id=st.step_id, capability_id=st.capability_id, tool_id=st.tool_id,
                    scheduled=True, reason=f"Scheduled for execution ({freason})", freshness_state=EvidenceFreshnessState.NEWLY_COLLECTED,
                    depends_on=st.depends_on, resolved_config=st.config,
                ))

        return WorkflowPlanContract(
            workflow_id=workflow_id,
            template_id=template_id,
            target_scope=target_scope,
            valid=len(errors) == 0,
            validation_errors=errors,
            waves=waves,
            step_decisions=decisions,
            dependency_graph=dep_graph,
        )
