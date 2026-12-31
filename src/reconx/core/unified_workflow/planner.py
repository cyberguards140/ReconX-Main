"""
ReconX Stage 49 — Dependency-Aware DAG Planner & Evidence Freshness Evaluator.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import ipaddress
import json
from typing import Any, Dict, List, Optional
from urllib.parse import urlsplit, urlunsplit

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


def normalize_evidence_target(target_scope: Optional[str]) -> Optional[tuple[str, str]]:
    """Return canonical (target_type, normalized_identity) for strict evidence matching.

    Preserves distinctions between target types (domain vs url vs ip vs cidr),
    URL schemes (http vs https), non-default ports, and paths, while normalizing
    case, trailing DNS dots, default ports, and IPv4/IPv6 canonical representation.
    Returns None when target_scope is empty or wildcard '*'.
    """
    raw = (target_scope or "").strip()
    if not raw or raw == "*":
        return None

    # URL (explicit scheme)
    if "://" in raw:
        parts = urlsplit(raw)
        scheme = (parts.scheme or "").lower()
        host = (parts.hostname or "").lower().rstrip(".")
        if not scheme or not host:
            return None
        try:
            host = str(ipaddress.ip_address(host))
        except ValueError:
            try:
                host = host.encode("idna").decode("ascii").lower()
            except UnicodeError:
                pass
        if ":" in host and not host.startswith("["):
            host_fmt = f"[{host}]"
        else:
            host_fmt = host
        try:
            port = parts.port
        except ValueError:
            return None
        default_port = 80 if scheme == "http" else (443 if scheme == "https" else None)
        netloc = f"{host_fmt}:{port}" if (port is not None and port != default_port) else host_fmt
        path = parts.path or ""
        if path == "/":
            path = ""
        elif len(path) > 1:
            path = path.rstrip("/")
        canonical = urlunsplit((scheme, netloc, path, parts.query, ""))
        return ("url", canonical)

    # CIDR
    if "/" in raw:
        try:
            net = ipaddress.ip_network(raw, strict=False)
            return ("cidr", str(net))
        except ValueError:
            pass

    # Bare IPv4 / IPv6 (with optional brackets)
    bare = raw.strip("[]")
    try:
        ip = ipaddress.ip_address(bare)
        return ("ip", str(ip))
    except ValueError:
        pass

    # Hostname / domain (with optional explicit port)
    host_only = raw
    port_suffix = ""
    if raw.startswith("[") and "]:" in raw:
        host_part, port_part = raw[1:].rsplit("]:", 1)
        try:
            ip = ipaddress.ip_address(host_part)
            return ("ip_port", f"[{ip}]:{int(port_part)}")
        except ValueError:
            return None
    if raw.count(":") == 1:
        maybe_host, maybe_port = raw.split(":", 1)
        if maybe_port.isdigit():
            host_only = maybe_host
            port_suffix = f":{int(maybe_port)}"

    norm_host = host_only.lower().rstrip(".")
    if not norm_host:
        return None
    try:
        norm_host = norm_host.encode("idna").decode("ascii").lower()
    except UnicodeError:
        pass
    if port_suffix:
        return ("host_port", f"{norm_host}{port_suffix}")
    return ("domain", norm_host)


def _canonical_json(data: Any) -> str:
    return json.dumps(data if data is not None else {}, sort_keys=True, separators=(",", ":"), default=str)


def compute_step_config_fingerprint(config: Optional[Dict[str, Any]]) -> str:
    return hashlib.sha256(_canonical_json(config or {}).encode("utf-8")).hexdigest()


def _extract_ev_dict(ev: Dict[str, Any], dict_key: str, json_key: str) -> Dict[str, Any]:
    val = ev.get(dict_key)
    if isinstance(val, dict):
        return val
    raw = ev.get(json_key)
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return parsed
        except (ValueError, TypeError):
            return {}
    return {}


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


def select_reusable_evidence(
    step: WorkflowStepContract,
    *,
    existing_evidence: List[Dict[str, Any]],
    cfg: UnifiedWorkflowConfig,
    target_scope: Optional[str] = None,
    collection_method: Optional[str] = None,
) -> tuple[EvidenceFreshnessState, str, List[str]]:
    """Strictly match reusable verified evidence for (target, tool, step, capability, config, method).

    Returns (freshness_state, human_reason, matched_evidence_ids).
    Never reuses evidence from a different target, wildcard scope, different tool/step/capability,
    or incompatible step configuration.
    """
    if not cfg.allow_step_reuse:
        return EvidenceFreshnessState.NOT_REFRESHED, "Step reuse disabled by configuration.", []
    ttl = step.freshness_ttl_seconds if step.freshness_ttl_seconds is not None else cfg.freshness_ttl_seconds
    if ttl <= 0:
        return EvidenceFreshnessState.EXPIRED_STALE, "Freshness TTL <= 0 requires fresh collection.", []

    expected_target = normalize_evidence_target(target_scope)
    if expected_target is None:
        return EvidenceFreshnessState.NOT_REFRESHED, "No canonical target scope supplied; reuse disabled.", []

    expected_cfg_fp = compute_step_config_fingerprint(step.config)
    now = datetime.now(timezone.utc)
    candidates: List[Dict[str, Any]] = []
    for ev in existing_evidence:
        ev_target = normalize_evidence_target(ev.get("target_scope"))
        if ev_target is None or ev_target != expected_target:
            continue
        if ev.get("source_tool") != step.tool_id:
            continue
        if ev.get("step_id") != step.step_id:
            continue
        # Require provenance completeness if column is present
        if "provenance_complete" in ev and not bool(ev.get("provenance_complete")):
            continue
        prov = _extract_ev_dict(ev, "provenance", "provenance_json")
        ev_cap = prov.get("capability_id")
        if ev_cap is not None and ev_cap != step.capability_id:
            continue
        if collection_method is not None:
            ev_method = prov.get("collection_method")
            if ev_method is not None and ev_method != collection_method:
                continue
        # Configuration snapshot MUST match (prevents reusing output collected under different params)
        ev_cfg = _extract_ev_dict(ev, "config_snapshot", "config_snapshot_json")
        if compute_step_config_fingerprint(ev_cfg) != expected_cfg_fp:
            continue
        # Evidence type compatibility: step outputs are stored as normalized_observation; reject incompatible cross-stage records
        ev_type = ev.get("evidence_type")
        if ev_type and ev_type not in ("normalized_observation", step.capability_id):
            continue
        candidates.append(ev)

    if not candidates:
        return EvidenceFreshnessState.NOT_REFRESHED, "No matching prior evidence found for target and step configuration.", []

    verified = [c for c in candidates if c.get("integrity_state") == "verified"]
    if not verified:
        return EvidenceFreshnessState.FAILED_REFRESH, "Existing target evidence failed integrity verification; re-collection required.", []

    fresh: List[tuple[datetime, str]] = []
    newest_dt: Optional[datetime] = None
    for c in verified:
        dt = _parse_dt(c.get("collected_at"))
        if not dt:
            continue
        if newest_dt is None or dt > newest_dt:
            newest_dt = dt
        age_s = (now - dt).total_seconds()
        if age_s <= ttl:
            eid = str(c.get("evidence_id") or "").strip()
            if eid:
                fresh.append((dt, eid))

    if newest_dt is None:
        return EvidenceFreshnessState.EXPIRED_STALE, "Prior evidence missing valid timestamp.", []

    if fresh:
        fresh.sort(key=lambda item: item[0], reverse=True)
        newest_age = (now - fresh[0][0]).total_seconds()
        matched_ids = [fresh[0][1]]
        return (
            EvidenceFreshnessState.REUSED_EXISTING,
            f"Valid verified target-matched evidence '{matched_ids[0]}' age {int(max(0, newest_age))}s <= TTL {ttl}s.",
            matched_ids,
        )

    age_s = (now - newest_dt).total_seconds()
    return EvidenceFreshnessState.EXPIRED_STALE, f"Prior target evidence age {int(age_s)}s exceeds TTL {ttl}s.", []


def evaluate_step_freshness(
    step: WorkflowStepContract,
    *,
    existing_evidence: List[Dict[str, Any]],
    cfg: UnifiedWorkflowConfig,
    target_scope: Optional[str] = None,
    collection_method: Optional[str] = None,
) -> tuple[EvidenceFreshnessState, str]:
    """Determine whether valid, non-stale target-matched evidence exists so redundant collection can be skipped safely."""
    state, reason, _ids = select_reusable_evidence(
        step,
        existing_evidence=existing_evidence,
        cfg=cfg,
        target_scope=target_scope,
        collection_method=collection_method,
    )
    return state, reason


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

            fstate, freason, matched_ids = select_reusable_evidence(
                st,
                existing_evidence=ev_rows,
                cfg=config,
                target_scope=target_scope,
            )
            if fstate == EvidenceFreshnessState.REUSED_EXISTING and matched_ids:
                decisions.append(PlannedStepDecision(
                    step_id=st.step_id, capability_id=st.capability_id, tool_id=st.tool_id,
                    scheduled=True, reason=f"Scheduled for reuse: {freason}", freshness_state=fstate,
                    depends_on=st.depends_on, resolved_config=st.config,
                    reused_evidence_ids=matched_ids,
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
