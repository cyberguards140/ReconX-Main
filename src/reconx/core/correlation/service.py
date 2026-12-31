"""
ReconX Stage 44 — Master Cross-Source Intelligence Correlation Service.

Orchestrates:
Canonical Entities (Stage 43) -> Cross-Stage Observations -> Extensible Rule Engine (13 categories)
-> Candidate Relationships -> Source Independence & Confidence Scoring -> Conflict Detection
-> Relationship Persistence -> Stage 22/7 Graph Integration -> Temporal History & Analytics.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
import threading
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import urlparse

from sqlalchemy import text

from reconx.core.correlation.catalogue import (
    CORRELATION_PROFILES,
    resolve_stage44_config,
)
from reconx.core.correlation.confidence import (
    SOURCE_LINEAGE_CATALOG,
    score_relationship,
)
from reconx.core.correlation.conflicts import ConflictDetectionEngine
from reconx.core.correlation.exporter import CorrelationExporter
from reconx.core.correlation.graph_bridge import CorrelationGraphEngine
from reconx.core.correlation.history import TemporalCorrelationTracker
from reconx.core.correlation.models import (
    CandidateRelationship,
    ConflictResolutionState,
    CorrelationConfig,
    CorrelationErrorRecord,
    CorrelationFactInput,
    CorrelationJobRecord,
    CorrelationRelationshipType as RT,
    CorrelationRuleDefinition,
    EpistemicClass as EC,
    GraphQueryParams,
    HistoricalStateRecord,
    RelationshipAssessmentRecord,
    RelationshipEvidenceItem,
    RelationshipRecord,
    RelationshipState,
)
from reconx.core.correlation.persistence import CorrelationRepository
from reconx.core.correlation.rules import CorrelationRuleRegistry, _canon_id
from reconx.core.correlation.security import (
    clamp_backfill_limit,
    sanitize_scope,
    sanitize_workspace_id,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _safe_json(raw: Any, default: Any) -> Any:
    if raw is None:
        return default
    if isinstance(raw, (dict, list)):
        return raw
    try:
        return json.loads(raw)
    except Exception:
        return default


class CorrelationService:
    """Authoritative Stage 44 Cross-Source Intelligence Correlation Engine."""

    def __init__(
        self,
        repository: Optional[CorrelationRepository] = None,
        rule_registry: Optional[CorrelationRuleRegistry] = None,
    ) -> None:
        self._repository = repository
        self.rule_registry = rule_registry or CorrelationRuleRegistry()
        self._bootstrapped = False
        self._bootstrap_lock = threading.Lock()
        self._cancelled_jobs: set[str] = set()
        if repository is not None:
            self._ensure_bootstrapped()

    def _ensure_bootstrapped(self) -> None:
        with self._bootstrap_lock:
            if self._repository is None:
                self._repository = CorrelationRepository()
            if not self._bootstrapped:
                self._repository.sync_rules(self.rule_registry.list_rules())
                self._repository.upsert_source_lineage(SOURCE_LINEAGE_CATALOG)
                self._bootstrapped = True

    @property
    def repository(self) -> CorrelationRepository:
        self._ensure_bootstrapped()
        assert self._repository is not None
        return self._repository

    @repository.setter
    def repository(self, value: CorrelationRepository) -> None:
        self._repository = value
        self._bootstrapped = False

    # ------------------------------------------------------------------
    # Rule Management
    # ------------------------------------------------------------------
    def list_rules(self) -> List[CorrelationRuleDefinition]:
        return self.rule_registry.list_rules()

    def set_rule_enabled(self, rule_id: str, enabled: bool) -> bool:
        ok = self.rule_registry.set_rule_enabled(rule_id, enabled)
        if ok:
            self.repository.set_rule_enabled_db(rule_id, enabled)
        return ok

    def register_custom_rule(self, rule: CorrelationRuleDefinition, evaluator: Any = None) -> None:
        self.rule_registry.register_rule(rule, evaluator=evaluator)
        self.repository.sync_rules([rule])

    # ------------------------------------------------------------------
    # Cross-Stage Observation Collector (Stages 7, 22, 24-43)
    # ------------------------------------------------------------------
    def _collect_cross_stage_facts(self, cfg: CorrelationConfig) -> List[CorrelationFactInput]:
        ws = sanitize_workspace_id(cfg.workspace_id)
        max_cap = clamp_backfill_limit(cfg.max_backfill_records)
        facts: List[CorrelationFactInput] = []

        with self.repository._engine.begin() as conn:
            tbls = {
                r[0]
                for r in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()
            }

            def _cols(t: str) -> Set[str]:
                return {c[1] for c in conn.execute(text(f'PRAGMA table_info("{t}")')).fetchall()}

            # 1. Stage 43 Canonical Entities & Stage 7 Assets / Relationships
            canon_lookup: Dict[Tuple[str, str], str] = {}
            if "dedup_canonical_entities" in tbls:
                for r in conn.execute(
                    text("SELECT canonical_id, entity_type, canonical_value FROM dedup_canonical_entities WHERE workspace_id = :ws AND status='active' LIMIT 2000"),
                    {"ws": ws},
                ).fetchall():
                    canon_lookup[(r[1].lower(), r[2].lower())] = r[0]

            if "assets" in tbls and {"id", "asset_type", "value"}.issubset(_cols("assets")):
                asset_map: Dict[str, Tuple[str, str]] = {}
                for r in conn.execute(text("SELECT id, asset_type, value, source FROM assets LIMIT 1000")).fetchall():
                    aid, atype, val, src = r[0], str(r[1] or "hostname").lower(), str(r[2] or ""), str(r[3] or "stage7")
                    if atype == "domain":
                        atype = "root_domain" if val.count(".") == 1 else "subdomain"
                    elif atype == "ip":
                        atype = "ipv6" if ":" in val else "ipv4"
                    asset_map[aid] = (atype, val)
                    facts.append(CorrelationFactInput(
                        obs_id=f"s7_asset:{aid}",
                        workspace_id=ws,
                        source_stage="stage7",
                        source_tool=src,
                        source_canonical_id=canon_lookup.get((atype, val.lower())),
                        source_entity_type=atype,
                        source_value=val,
                        fact_kind="asset_node",
                        directness=EC.DIRECTLY_OBSERVED,
                    ))
                if "asset_relationships" in tbls and {"parent_asset_id", "child_asset_id", "relationship_type"}.issubset(_cols("asset_relationships")):
                    for r in conn.execute(text("SELECT id, parent_asset_id, child_asset_id, relationship_type FROM asset_relationships LIMIT 1000")).fetchall():
                        rid, p_id, c_id, rtype = r[0], r[1], r[2], str(r[3] or "").upper()
                        p = asset_map.get(p_id)
                        c = asset_map.get(c_id)
                        if not p or not c:
                            continue
                        mapped_rt = {
                            "RESOLVES_TO": RT.HOSTNAME_RESOLVES_TO_IP.value,
                            "PARENT_OF": RT.DOMAIN_HAS_SUBDOMAIN.value,
                            "HAS_SUBDOMAIN": RT.DOMAIN_HAS_SUBDOMAIN.value,
                            "HOSTED_BY": RT.IP_ASSOCIATED_WITH_HOSTING_PROVIDER.value,
                        }.get(rtype, RT.DOMAIN_HAS_SUBDOMAIN.value)
                        facts.append(CorrelationFactInput(
                            obs_id=f"s7_rel:{rid}",
                            workspace_id=ws,
                            source_stage="stage7",
                            source_tool="stage7_assets",
                            source_canonical_id=canon_lookup.get((p[0], p[1].lower())),
                            source_entity_type=p[0],
                            source_value=p[1],
                            target_canonical_id=canon_lookup.get((c[0], c[1].lower())),
                            target_entity_type=c[0],
                            target_value=c[1],
                            fact_kind=mapped_rt,
                            directness=EC.DIRECTLY_OBSERVED,
                            attributes={"relationship_type": mapped_rt},
                        ))

            # 2. Stage 7/22 Attack Surface Nodes & Edges
            if "attack_surface_edges" in tbls and "attack_surface_nodes" in tbls:
                asg_rows = conn.execute(text("""
                    SELECT e.id, e.relationship_type, e.confidence, e.source_system,
                           n1.entity_type, n1.canonical_value, n2.entity_type, n2.canonical_value
                    FROM attack_surface_edges e
                    JOIN attack_surface_nodes n1 ON e.source_id = n1.id
                    JOIN attack_surface_nodes n2 ON e.target_id = n2.id
                    WHERE e.source_system != 'STAGE44_CORRELATOR'
                    LIMIT 1000
                """)).fetchall()
                for r in asg_rows:
                    eid, rtype, conf, ssys, stype, sval, ttype, tval = r
                    stype_l = "root_domain" if str(stype).lower() == "domain" else str(stype).lower()
                    ttype_l = "ipv4" if str(ttype).lower() == "ip" else str(ttype).lower()
                    mapped_rt = {
                        "PARENT_OF": RT.DOMAIN_HAS_SUBDOMAIN.value,
                        "RESOLVES_TO": RT.HOSTNAME_RESOLVES_TO_IP.value,
                        "HOSTS": RT.HOSTNAME_SERVES_WEB_ORIGIN.value,
                        "USES_TECHNOLOGY": RT.APPLICATION_USES_TECHNOLOGY.value,
                    }.get(str(rtype).upper())
                    if mapped_rt:
                        facts.append(CorrelationFactInput(
                            obs_id=f"asg_e:{eid}",
                            workspace_id=ws,
                            source_stage="stage22",
                            source_tool=str(ssys or "attack_surface"),
                            source_entity_type=stype_l,
                            source_value=str(sval),
                            target_entity_type=ttype_l,
                            target_value=str(tval),
                            fact_kind=mapped_rt,
                            directness=EC.DIRECTLY_OBSERVED,
                            reliability=float(conf or 0.85),
                            attributes={"relationship_type": mapped_rt},
                        ))

            # 3. Stage 24-25 Web Origins & Endpoints
            if "web_origins" in tbls and {"id", "hostname", "origin"}.issubset(_cols("web_origins")):
                for r in conn.execute(text("SELECT id, hostname, origin FROM web_origins LIMIT 300")).fetchall():
                    facts.append(CorrelationFactInput(
                        obs_id=f"wo:{r[0]}", workspace_id=ws, source_stage="stage25", source_tool="httpx",
                        source_entity_type="hostname", source_value=r[1],
                        target_entity_type="web_origin", target_value=r[2],
                        fact_kind=RT.HOSTNAME_SERVES_WEB_ORIGIN.value, directness=EC.DIRECTLY_OBSERVED,
                        attributes={"relationship_type": RT.HOSTNAME_SERVES_WEB_ORIGIN.value},
                    ))
            if "web_endpoints" in tbls and {"id", "normalized_url", "method"}.issubset(_cols("web_endpoints")):
                for r in conn.execute(text("SELECT id, normalized_url, method FROM web_endpoints LIMIT 300")).fetchall():
                    facts.append(CorrelationFactInput(
                        obs_id=f"wep:{r[0]}", workspace_id=ws, source_stage="stage25", source_tool="katana",
                        source_entity_type="api_endpoint", source_value=r[1],
                        fact_kind="api_endpoint_seen", directness=EC.DIRECTLY_OBSERVED,
                        attributes={"http_method": r[2] or "GET"},
                    ))

            # 4. Stage 32-37 JS, API, Schema, Parameters & App Comm
            if "api_schema_correlations" in tbls and {"correlation_id", "spec_id", "spec_path", "spec_method"}.issubset(_cols("api_schema_correlations")):
                for r in conn.execute(text("SELECT correlation_id, spec_id, endpoint_id, spec_path, spec_method, endpoint_path, confidence FROM api_schema_correlations LIMIT 300")).fetchall():
                    ep_val = r[5] or r[3]
                    if ep_val:
                        facts.append(CorrelationFactInput(
                            obs_id=f"s35:{r[0]}", workspace_id=ws, source_stage="stage35", source_tool="api_schema",
                            source_entity_type="api_endpoint", source_value=f"{r[4] or 'GET'} {ep_val}",
                            target_entity_type="api_schema", target_value=r[1],
                            fact_kind=RT.ENDPOINT_DOCUMENTED_BY_SCHEMA.value, directness=EC.DERIVED,
                            reliability=float(r[6] or 0.9),
                            attributes={"relationship_type": RT.ENDPOINT_DOCUMENTED_BY_SCHEMA.value, "http_method": r[4] or "GET", "context_key": r[4] or "GET"},
                        ))
            if "api_param_records" in tbls and {"param_key_id", "endpoint_path", "http_method", "normalized_name"}.issubset(_cols("api_param_records")):
                for r in conn.execute(text("SELECT param_key_id, endpoint_path, http_method, normalized_name, location FROM api_param_records LIMIT 400")).fetchall():
                    facts.append(CorrelationFactInput(
                        obs_id=f"s36:{r[0]}", workspace_id=ws, source_stage="stage36", source_tool="api_parameters",
                        source_entity_type="api_endpoint", source_value=f"{r[2] or 'GET'} {r[1]}",
                        target_entity_type="parameter_def", target_value=f"{r[4] or 'query'}:{r[3]}",
                        fact_kind=RT.ENDPOINT_EXPOSES_PARAMETER.value, directness=EC.DIRECTLY_OBSERVED,
                        attributes={"relationship_type": RT.ENDPOINT_EXPOSES_PARAMETER.value, "http_method": r[2] or "GET", "location": r[4] or "query"},
                    ))
            if "app_comm_relationships" in tbls and {"relationship_id", "app_id", "endpoint_url", "http_method"}.issubset(_cols("app_comm_relationships")):
                for r in conn.execute(text("SELECT relationship_id, app_id, endpoint_url, endpoint_host, http_method, api_group, confidence FROM app_comm_relationships LIMIT 300")).fetchall():
                    if r[2]:
                        facts.append(CorrelationFactInput(
                            obs_id=f"s37:{r[0]}", workspace_id=ws, source_stage="stage37", source_tool="app_communication",
                            source_entity_type="frontend_app", source_value=r[1] or "frontend_app",
                            target_entity_type="api_group" if r[5] else "web_origin", target_value=r[5] or r[3] or r[2],
                            fact_kind=RT.FRONTEND_APP_COMMUNICATES_WITH_BACKEND.value, directness=EC.INFERRED,
                            reliability=float(r[6] or 0.85),
                            attributes={"relationship_type": RT.FRONTEND_APP_COMMUNICATES_WITH_BACKEND.value, "endpoint_url": r[2], "http_method": r[4]},
                        ))

            # 5. Stage 38 Technology Detections (using verified column schema)
            if "tech_intel_detections" in tbls and {"detection_id", "canonical_name"}.issubset(_cols("tech_intel_detections")):
                for r in conn.execute(text("SELECT detection_id, canonical_name, vendor, application, version_summary, confidence, detection_state FROM tech_intel_detections LIMIT 300")).fetchall():
                    app_name = r[3] or "default_app"
                    tech_name = r[1]
                    facts.append(CorrelationFactInput(
                        obs_id=f"s38_app:{r[0]}", workspace_id=ws, source_stage="stage38", source_tool="tech_intel",
                        source_entity_type="frontend_app", source_value=app_name,
                        target_entity_type="technology", target_value=tech_name,
                        fact_kind=RT.APPLICATION_USES_TECHNOLOGY.value,
                        directness=EC.INFERRED if r[6] != "confirmed" else EC.DIRECTLY_OBSERVED,
                        reliability=float(r[5] or 0.8),
                        attributes={"relationship_type": RT.APPLICATION_USES_TECHNOLOGY.value},
                    ))
                    if r[2]:
                        facts.append(CorrelationFactInput(
                            obs_id=f"s38_vnd:{r[0]}", workspace_id=ws, source_stage="stage38", source_tool="tech_intel",
                            source_entity_type="product", source_value=tech_name,
                            target_entity_type="vendor", target_value=r[2],
                            fact_kind=RT.PRODUCT_BELONGS_TO_VENDOR.value, directness=EC.SOURCE_REPORTED,
                            attributes={"relationship_type": RT.PRODUCT_BELONGS_TO_VENDOR.value},
                        ))
                    if r[4]:
                        facts.append(CorrelationFactInput(
                            obs_id=f"s38_ver:{r[0]}", workspace_id=ws, source_stage="stage38", source_tool="tech_intel",
                            source_entity_type="product", source_value=tech_name,
                            target_entity_type="software_version", target_value=f"{tech_name}@{r[4]}",
                            fact_kind=RT.PRODUCT_HAS_DETECTED_VERSION.value, directness=EC.INFERRED,
                            attributes={"relationship_type": RT.PRODUCT_HAS_DETECTED_VERSION.value, "version": r[4]},
                        ))

            # 6. Stage 39 WAF / CDN / Hosting / DNS-IP Chains (verified tables!)
            if "infra_intel_asn_ip" in tbls and {"ip_rec_id", "domain", "ip_address", "asn"}.issubset(_cols("infra_intel_asn_ip")):
                for r in conn.execute(text("SELECT ip_rec_id, domain, ip_address, ip_version, asn, cidr, cloud_dataset_provider, is_anycast FROM infra_intel_asn_ip LIMIT 300")).fetchall():
                    rid, dom, ip, ipv, asn_num, cidr, cprov, anycast = r
                    ip_et = "ipv6" if int(ipv or 4) == 6 else "ipv4"
                    if dom and ip:
                        facts.append(CorrelationFactInput(
                            obs_id=f"s39_dns:{rid}", workspace_id=ws, source_stage="stage39", source_tool="infra_intel",
                            source_entity_type="hostname", source_value=dom,
                            target_entity_type=ip_et, target_value=ip,
                            fact_kind=RT.HOSTNAME_RESOLVES_TO_IP.value, directness=EC.DIRECTLY_OBSERVED,
                            attributes={"relationship_type": RT.HOSTNAME_RESOLVES_TO_IP.value, "is_anycast": bool(anycast), "cdn_provider": cprov},
                        ))
                    if ip and asn_num:
                        facts.append(CorrelationFactInput(
                            obs_id=f"s39_asn:{rid}", workspace_id=ws, source_stage="stage39", source_tool="infra_intel",
                            source_entity_type=ip_et, source_value=ip,
                            target_entity_type="asn", target_value=f"AS{asn_num}",
                            fact_kind=RT.IP_BELONGS_TO_ASN.value, directness=EC.SOURCE_REPORTED,
                            attributes={"relationship_type": RT.IP_BELONGS_TO_ASN.value},
                        ))
                    if ip and cidr:
                        facts.append(CorrelationFactInput(
                            obs_id=f"s39_cidr:{rid}", workspace_id=ws, source_stage="stage39", source_tool="infra_intel",
                            source_entity_type=ip_et, source_value=ip,
                            target_entity_type="cidr", target_value=cidr,
                            fact_kind=RT.IP_BELONGS_TO_CIDR.value, directness=EC.DERIVED,
                            attributes={"relationship_type": RT.IP_BELONGS_TO_CIDR.value},
                        ))
                    if dom and cprov:
                        facts.append(CorrelationFactInput(
                            obs_id=f"s39_cdn:{rid}", workspace_id=ws, source_stage="stage39", source_tool="infra_intel",
                            source_entity_type="hostname", source_value=dom,
                            target_entity_type="cdn_provider", target_value=str(cprov).lower(),
                            fact_kind=RT.DOMAIN_USES_CDN.value, directness=EC.INFERRED,
                            attributes={"relationship_type": RT.DOMAIN_USES_CDN.value, "is_anycast": bool(anycast)},
                        ))

            # 7. Stage 40 External Intel & Stage 42 Tool Health
            if "ext_intel_records" in tbls and {"result_id", "provider_id", "normalized_entity"}.issubset(_cols("ext_intel_records")):
                for r in conn.execute(text("SELECT result_id, provider_id, data_category, normalized_entity FROM ext_intel_records LIMIT 300")).fetchall():
                    if r[3]:
                        facts.append(CorrelationFactInput(
                            obs_id=f"s40:{r[0]}", workspace_id=ws, source_stage="stage40", source_tool=r[1],
                            source_provider=r[1], source_entity_type="hostname", source_value=r[3],
                            target_entity_type="provider_identity", target_value=r[1],
                            fact_kind=RT.ENTITY_REPORTED_BY_PROVIDER.value, directness=EC.SOURCE_REPORTED,
                            attributes={"relationship_type": RT.ENTITY_REPORTED_BY_PROVIDER.value, "category": r[2]},
                        ))
            if "th_tool_records" in tbls and {"record_id", "tool_id", "overall_health"}.issubset(_cols("th_tool_records")):
                for r in conn.execute(text("SELECT record_id, tool_id, overall_health, compatibility_state FROM th_tool_records LIMIT 100")).fetchall():
                    facts.append(CorrelationFactInput(
                        obs_id=f"s42_tool:{r[0]}", workspace_id=ws, source_stage="stage42", source_tool="tool_health",
                        source_entity_type="tool_identity", source_value=r[1],
                        target_entity_type="health_check_record", target_value=f"{r[1]}:{r[2]}",
                        fact_kind=RT.TOOL_HAS_HEALTH_OBSERVATION.value, directness=EC.DIRECTLY_OBSERVED,
                        attributes={"relationship_type": RT.TOOL_HAS_HEALTH_OBSERVATION.value, "compat": r[3]},
                    ))

        if cfg.target_scope:
            sc = cfg.target_scope.strip().lower()
            facts = [f for f in facts if sc in f.source_value.lower() or (f.target_value and sc in f.target_value.lower()) or f.target_scope.lower() == sc]
        if cfg.entity_type_filter:
            etf = {x.strip().lower() for x in cfg.entity_type_filter.split(",") if x.strip()}
            facts = [f for f in facts if f.source_entity_type.lower() in etf or (f.target_entity_type and f.target_entity_type.lower() in etf)]
        if cfg.source_filter:
            sf = {x.strip().lower() for x in cfg.source_filter.split(",") if x.strip()}
            facts = [f for f in facts if f.source_tool.lower() in sf or (f.source_provider and f.source_provider.lower() in sf)]
        return facts[:max_cap]

    # ------------------------------------------------------------------
    # Orchestrated Correlation Run
    # ------------------------------------------------------------------
    async def run_correlation_async(
        self,
        *,
        facts: Optional[List[CorrelationFactInput | Dict[str, Any]]] = None,
        workspace_id: str = "default",
        profile: Optional[str] = None,
        trigger_mode: str = "manual",
        target_scope: Optional[str] = None,
        dry_run: Optional[bool] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        entity_focus: Optional[str] = None,
        app_focus: Optional[str] = None,
        resume_job_id: Optional[str] = None,
    ) -> CorrelationJobRecord:
        ov = dict(explicit_overrides or {})
        ov["workspace_id"] = sanitize_workspace_id(workspace_id)
        if target_scope is not None:
            ov["target_scope"] = sanitize_scope(target_scope)
        if dry_run is not None:
            ov["dry_run"] = dry_run

        cfg, _, _ = resolve_stage44_config(profile=profile, explicit_overrides=ov)
        ws = sanitize_workspace_id(cfg.workspace_id)
        scope = sanitize_scope(cfg.target_scope)

        if resume_job_id and (prev_job := self.repository.get_job(resume_job_id)):
            job = prev_job
            job.status = "running"
            resume_rules_done = {c.rule_id for c in job.checkpoints}
        else:
            job = CorrelationJobRecord(
                workspace_id=ws,
                profile=cfg.profile,
                trigger_mode=trigger_mode,
                target_scope=scope,
                status="running",
                dry_run=cfg.dry_run,
                config=cfg.model_dump(mode="json", exclude={"resolved_flags"}),
                before_snapshot=self.repository.get_overview_metrics(ws),
            )
            self.repository.save_job(job)
            resume_rules_done = set()

        input_facts: List[CorrelationFactInput] = (
            [f if isinstance(f, CorrelationFactInput) else CorrelationFactInput(**f) for f in facts]
            if facts is not None
            else self._collect_cross_stage_facts(cfg)
        )
        if entity_focus:
            ef = entity_focus.strip().lower()
            input_facts = [
                f for f in input_facts
                if ef in f.source_value.lower() or (f.target_value and ef in f.target_value.lower()) or ef == (f.source_canonical_id or "").lower()
            ]
        if app_focus:
            af = app_focus.strip().lower()
            input_facts = [
                f for f in input_facts
                if af in f.source_value.lower() or (f.target_value and af in f.target_value.lower()) or af in json.dumps(f.attributes).lower()
            ]
        input_facts = input_facts[: clamp_backfill_limit(cfg.max_backfill_records)]
        job.total_inputs = len(input_facts)

        existing_rels = self.repository.list_relationships_map(ws)
        existing_ev = self.repository.list_evidence_map(ws)

        # Evaluate rules with per-rule isolation & checkpointing
        all_candidates: List[CandidateRelationship] = []
        rules_to_run = [r for r in self.rule_registry.list_rules() if self.rule_registry.rule_matches_config(r, cfg)]
        for idx, rule in enumerate(rules_to_run, start=1):
            if job.job_id in self._cancelled_jobs:
                job.cancelled = True
                job.status = "cancelled"
                break
            if cfg.resume_from_checkpoint and rule.rule_id in resume_rules_done:
                continue
            try:
                cands = await asyncio.to_thread(self.rule_registry.evaluate_rule, rule.rule_id, input_facts, cfg, ws)
                all_candidates.extend(cands)
                job.evaluated_rules += 1
            except Exception as exc:
                job.errors_count += 1
                job.errors.append(
                    CorrelationErrorRecord(
                        job_id=job.job_id,
                        rule_id=rule.rule_id,
                        error_type=type(exc).__name__,
                        error_message=str(exc)[:500],
                    )
                )
                if not cfg.isolate_failing_rules:
                    job.status = "failed"
                    self.repository.save_job(job)
                    raise
            from reconx.core.correlation.models import CorrelationCheckpointRecord
            job.checkpoints.append(
                CorrelationCheckpointRecord(
                    job_id=job.job_id,
                    rule_id=rule.rule_id,
                    batch_index=idx,
                    processed_count=len(all_candidates),
                )
            )
            self.repository.save_job(job)

        # Filter relationship types if explicitly requested
        if cfg.relationship_type_filter.strip():
            allowed_rt = {x.strip().lower() for x in cfg.relationship_type_filter.split(",") if x.strip()}
            all_candidates = [c for c in all_candidates if c.relationship_type.value in allowed_rt]

        # Conflict Detection
        conflicts, conf_evs = ConflictDetectionEngine.detect_conflicts(
            facts=input_facts, workspace_id=ws, target_scope=scope, cfg=cfg
        )
        job.conflicts_detected = len(conflicts)
        conflict_by_entity: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
        _dim_to_rels = {
            "dns_ip_resolution": {RT.HOSTNAME_RESOLVES_TO_IP.value, RT.PROVIDER_OBS_CONFLICTS_WITH_OBS.value},
            "dns_ipv6_resolution": {RT.HOSTNAME_RESOLVES_TO_IP.value, RT.PROVIDER_OBS_CONFLICTS_WITH_OBS.value},
            "dns_hostname_aliases_cname": {RT.HOSTNAME_ALIASES_CNAME.value},
            "dns_domain_uses_nameserver": {RT.DOMAIN_USES_NAMESERVER.value},
            "dns_domain_uses_mail_exchanger": {RT.DOMAIN_USES_MAIL_EXCHANGER.value},
            "tech_version_divergence": {RT.PRODUCT_HAS_DETECTED_VERSION.value},
            "api_method_mismatch": {RT.ENDPOINT_DOCUMENTED_BY_SCHEMA.value, RT.ENDPOINT_EXPOSES_PARAMETER.value},
            "hosting_provider_divergence": {RT.WEB_ORIGIN_HOSTED_BY_PROVIDER.value, RT.APPLICATION_DEPLOYED_ON_PLATFORM.value},
            "frontend_backend_mapping": {RT.FRONTEND_APP_COMMUNICATES_WITH_BACKEND.value},
        }
        for cf in conflicts:
            if cf.resolution_state == ConflictResolutionState.ACCEPTED_LEGITIMATE_VARIATION:
                continue
            subj_ent = (cf.affected_entities[0].lower() if cf.affected_entities else "")
            applicable_rels = _dim_to_rels.get(cf.conflict_kind, set())
            for rtype_s in applicable_rels:
                if subj_ent:
                    conflict_by_entity.setdefault((subj_ent, rtype_s), []).append({
                        "conflict_id": cf.conflict_id,
                        "kind": cf.conflict_kind,
                        "sources": cf.sources,
                        "explanations": cf.potential_explanations,
                    })

        # Deduplicate equivalent edges cleanly while preserving distinct relationship semantics & accumulating evidence
        grouped: Dict[str, Tuple[CandidateRelationship, List[RelationshipEvidenceItem]]] = {}
        for c in all_candidates:
            if not cfg.allow_hypothetical_relationships and c.epistemic_class == EC.HYPOTHETICAL:
                continue
            rid = c.evidence.relationship_id
            if rid not in grouped:
                grouped[rid] = (c, [c.evidence])
            else:
                grouped[rid][1].append(c.evidence)

        seen_rel_ids: set[str] = set()
        now = _now()
        for rid, (rep_cand, new_evs) in grouped.items():
            prev_rel = existing_rels.get(rid)
            prior_evs = existing_ev.get(rid, [])
            by_obs_id: Dict[str, RelationshipEvidenceItem] = {e.obs_id: e for e in prior_evs}
            for e in new_evs:
                by_obs_id[e.obs_id] = e
            merged_evs = list(by_obs_id.values())

            rel_conflicts = conflict_by_entity.get((rep_cand.source_value.lower(), rep_cand.relationship_type.value), [])
            has_conf = bool(rel_conflicts)
            weak_hdr = bool(rep_cand.attributes.get("weak_single_header"))
            rule_obj = self.rule_registry.get_rule(rep_cand.rule_id)
            score, cat, ind_cnt, breakdown = score_relationship(
                epistemic_class=rep_cand.epistemic_class,
                evidence_items=merged_evs,
                base_rule_confidence=rule_obj.base_confidence if rule_obj else 0.85,
                has_conflicts=has_conf,
                weak_single_header=weak_hdr,
                dedup_same_source_repeats=cfg.dedup_same_source_repeats,
                now=now,
            )
            if score < cfg.min_confidence:
                continue
            if cfg.require_independent_corroboration and ind_cnt < 2:
                continue

            seen_rel_ids.add(rid)
            state_val = RelationshipState.CONFLICTING if has_conf else (RelationshipState.CORROBORATED if ind_cnt >= 2 else RelationshipState.ACTIVE)
            ep_val = EC.CONFLICTING if has_conf else rep_cand.epistemic_class
            tools_seen = sorted({e.source_provider or e.source_tool for e in merged_evs})
            first_obs = min([e.observed_at for e in merged_evs] + ([prev_rel.first_observed_at] if prev_rel else []))
            last_obs = max([e.observed_at for e in merged_evs])

            rel_rec = RelationshipRecord(
                relationship_id=rid,
                workspace_id=ws,
                target_scope=scope,
                source_canonical_id=rep_cand.source_canonical_id,
                source_entity_type=rep_cand.source_entity_type,
                source_value=rep_cand.source_value,
                target_canonical_id=rep_cand.target_canonical_id,
                target_entity_type=rep_cand.target_entity_type,
                target_value=rep_cand.target_value,
                relationship_type=rep_cand.relationship_type,
                direction=rep_cand.direction,
                context_key=rep_cand.context_key,
                epistemic_class=ep_val,
                confidence_score=score,
                confidence_label=cat,
                relationship_state=state_val,
                independent_source_count=ind_cnt,
                observation_count=len(merged_evs),
                evidence_count=len(merged_evs),
                has_conflicts=has_conf,
                ownership_implied=rep_cand.ownership_implied,
                is_tool_ecosystem=rep_cand.is_tool_ecosystem,
                rule_id=rep_cand.rule_id,
                rule_version=rep_cand.rule_version,
                source_tools=tools_seen,
                explanation=rep_cand.explanation,
                confidence_breakdown=breakdown if cfg.include_confidence_breakdown else {},
                attributes=rep_cand.attributes,
                contradictions=rel_conflicts if cfg.include_contradictory_evidence else [],
                first_observed_at=first_obs,
                last_observed_at=last_obs,
                assessed_at=now,
            )
            hist_ev: Optional[HistoricalStateRecord] = None
            if cfg.enable_historical_tracking:
                hist_ev = TemporalCorrelationTracker.classify_transition(
                    workspace_id=ws, previous=prev_rel, current=rel_rec, job_id=job.job_id
                )
            if not cfg.dry_run:
                ass_rec = RelationshipAssessmentRecord(
                    relationship_id=rid,
                    workspace_id=ws,
                    rule_id=rel_rec.rule_id,
                    rule_version=rel_rec.rule_version,
                    epistemic_class=rel_rec.epistemic_class,
                    confidence_score=rel_rec.confidence_score,
                    confidence_label=rel_rec.confidence_label,
                    independent_source_count=ind_cnt,
                    breakdown=breakdown,
                    explanation=rel_rec.explanation,
                )
                self.repository.save_relationship_bundle(
                    relationship=rel_rec,
                    evidence_items=new_evs,
                    assessment=ass_rec,
                    history_event=hist_ev,
                )
            if prev_rel is None:
                job.relationships_created += 1
            else:
                job.relationships_updated += 1

        # Historical missing/expiry evaluation + snapshot (non-destructive)
        if not cfg.dry_run and not job.cancelled:
            if conflicts:
                self.repository.save_conflicts(conflicts, conf_evs)
            if cfg.enable_historical_tracking and cfg.mark_unseen_as_not_observed_only:
                is_full_run = (facts is not None or not cfg.incremental_only) and not entity_focus and not app_focus
                unseen_rels, unseen_events = TemporalCorrelationTracker.evaluate_missing_and_expiry(
                    existing_relationships=list(existing_rels.values()),
                    seen_rel_ids=seen_rel_ids,
                    cfg=cfg,
                    is_full_scan=is_full_run,
                    job_id=job.job_id,
                    now=now,
                )
                for urel in unseen_rels:
                    self.repository.save_relationship_bundle(
                        relationship=urel,
                        evidence_items=[],
                        assessment=RelationshipAssessmentRecord(
                            relationship_id=urel.relationship_id,
                            workspace_id=ws,
                            rule_id=urel.rule_id,
                            rule_version=urel.rule_version,
                            epistemic_class=urel.epistemic_class,
                            confidence_score=urel.confidence_score,
                            confidence_label=urel.confidence_label,
                            independent_source_count=urel.independent_source_count,
                            breakdown=urel.confidence_breakdown,
                            explanation=f"Temporal transition -> {urel.relationship_state.value}",
                        ),
                    )
                self.repository.save_historical_events(unseen_events)
            current_rels = list(self.repository.list_relationships_map(ws).values())
            self.repository.save_graph_snapshot(ws, scope, current_rels)

        if not job.cancelled:
            job.status = "completed"
        job.completed_at = _now()
        job.after_snapshot = self.repository.get_overview_metrics(ws)
        self.repository.save_job(job)
        return job

    def run_correlation(self, **kwargs: Any) -> CorrelationJobRecord:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(self.run_correlation_async(**kwargs))
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(lambda: asyncio.run(self.run_correlation_async(**kwargs))).result()

    def cancel_job(self, job_id: str) -> bool:
        self._cancelled_jobs.add(job_id)
        job = self.repository.get_job(job_id)
        if not job:
            return False
        job.cancelled = True
        job.status = "cancelled"
        job.completed_at = _now()
        self.repository.save_job(job)
        return True

    # ------------------------------------------------------------------
    # Query, Graph, Analysis Views, Conflicts & History
    # ------------------------------------------------------------------
    def get_overview(self, workspace_id: str = "default") -> Dict[str, Any]:
        return self.repository.get_overview_metrics(workspace_id)

    def search(self, **kwargs: Any) -> Dict[str, Any]:
        return self.repository.search_relationships(**kwargs)

    def get_relationship(self, relationship_id: str, *, workspace_id: str = "default") -> Optional[Dict[str, Any]]:
        return self.repository.get_relationship_detail(relationship_id, workspace_id=workspace_id)

    def query_graph(self, query: GraphQueryParams) -> Dict[str, Any]:
        ws = sanitize_workspace_id(query.workspace_id)
        rels = list(self.repository.list_relationships_map(ws).values())
        return CorrelationGraphEngine.traverse_bounded(rels, query)

    def get_application_view(self, workspace_id: str = "default", app_query: str = "") -> Dict[str, Any]:
        rels = list(self.repository.list_relationships_map(workspace_id).values())
        return CorrelationGraphEngine.build_application_view(sanitize_workspace_id(workspace_id), app_query, rels)

    def get_infrastructure_view(self, workspace_id: str = "default", subject_query: str = "") -> Dict[str, Any]:
        rels = list(self.repository.list_relationships_map(workspace_id).values())
        return CorrelationGraphEngine.build_infrastructure_view(sanitize_workspace_id(workspace_id), subject_query, rels)

    def get_cross_application_view(self, workspace_id: str = "default") -> Dict[str, Any]:
        rels = list(self.repository.list_relationships_map(workspace_id).values())
        return CorrelationGraphEngine.build_cross_application_view(sanitize_workspace_id(workspace_id), rels)

    def list_conflicts(self, **kwargs: Any) -> List[Any]:
        return self.repository.list_conflicts(**kwargs)

    def resolve_conflict(self, conflict_id: str, **kwargs: Any) -> Any:
        return self.repository.resolve_conflict(conflict_id, **kwargs)

    def list_history(self, **kwargs: Any) -> List[HistoricalStateRecord]:
        return self.repository.list_historical_events(**kwargs)

    def compare_snapshots(self, workspace_id: str = "default") -> Dict[str, Any]:
        snaps = self.repository.list_snapshots(workspace_id=workspace_id, limit=2)
        if not snaps:
            return TemporalCorrelationTracker.compare_snapshots(None, {"snapshot_id": None, "edge_digest": {}})
        current = snaps[0]
        baseline = snaps[1] if len(snaps) > 1 else None
        return TemporalCorrelationTracker.compare_snapshots(baseline, current)

    def list_jobs(self, workspace_id: str = "default", limit: int = 50) -> List[CorrelationJobRecord]:
        return self.repository.list_jobs(workspace_id=workspace_id, limit=limit)

    def get_job(self, job_id: str) -> Optional[CorrelationJobRecord]:
        return self.repository.get_job(job_id)

    def export_report(self, *, workspace_id: str = "default", fmt: str = "json") -> str:
        ws = sanitize_workspace_id(workspace_id)
        return CorrelationExporter.export(
            relationships=list(self.repository.list_relationships_map(ws).values()),
            conflicts=self.repository.list_conflicts(workspace_id=ws, limit=500),
            jobs=self.repository.list_jobs(workspace_id=ws, limit=50),
            metrics=self.repository.get_overview_metrics(ws),
            fmt=fmt,
        )


correlation_service = CorrelationService()
