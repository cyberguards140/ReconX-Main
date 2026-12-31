"""
ReconX Stage 43 — Master Universal Deduplication & Identity Reconciliation Service.

Orchestrates:
Source -> Raw Observation (Immutable) -> Validation -> Normalization -> Identity Resolution
-> Duplicate Candidate / Conflict Detection -> Match Evaluation -> Canonical Association
-> Evidence Preservation -> Reversible History -> Stage 22 Graph Reconciliation.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
import sqlite3
import threading
from typing import Any, Dict, List, Optional, Tuple
import uuid

from sqlalchemy import text

from reconx.core.deduplication.catalogue import (
    DEDUP_PROFILES,
    DEFAULT_CANONICAL_RULES,
    MANDATORY_DEDUP_GUARDS,
    get_stage43_parameter_schema,
    resolve_stage43_config,
)
from reconx.core.deduplication.exporter import DedupExporter
from reconx.core.deduplication.graph_bridge import DedupGraphBridge
from reconx.core.deduplication.matcher import DuplicateMatcherEngine
from reconx.core.deduplication.merger import DeterministicMerger
from reconx.core.deduplication.models import (
    AgreementState,
    AssociationHistoryRecord,
    AssociationState,
    CanonicalEntityRecord,
    DecisionType,
    DedupConfig,
    DedupDecisionRecord,
    DedupEntityType,
    DuplicateCandidateRecord,
    EntityAssociationRecord,
    EntityDetailBundle,
    IdentityAliasRecord,
    IngestionObservationInput,
    MatchCategory,
    NormalizationStatus,
    NormalizedRepresentation,
    RawObservationRecord,
    ReconciliationCheckpointRecord,
    ReconciliationErrorRecord,
    ReconciliationJobRecord,
)
from reconx.core.deduplication.normalizers import UniversalNormalizerEngine
from reconx.core.deduplication.persistence import DedupRepository
from reconx.core.deduplication.security import sanitize_workspace_id, stable_hash_hex


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _canonical_id_for(workspace_id: str, entity_type: DedupEntityType, canonical_key: str) -> str:
    return f"dedup_{entity_type.value[:10]}_{stable_hash_hex(f'{workspace_id}:{canonical_key}', 16)}"


def _norm_entity_type(raw_type: DedupEntityType | str) -> DedupEntityType:
    if isinstance(raw_type, DedupEntityType):
        return raw_type
    s = str(raw_type or "").strip().lower()
    aliases = {
        "domain": DedupEntityType.HOSTNAME,
        "ip": DedupEntityType.IPV4,
        "endpoint": DedupEntityType.API_ENDPOINT,
        "javascript": DedupEntityType.JS_ASSET,
        "js": DedupEntityType.JS_ASSET,
        "tech": DedupEntityType.TECHNOLOGY,
        "provider": DedupEntityType.PROVIDER_IDENTITY,
        "tool": DedupEntityType.TOOL_IDENTITY,
        "service": DedupEntityType.NETWORK_SERVICE,
        "port": DedupEntityType.PORT,
        "dns": DedupEntityType.DNS_RECORD,
        "param": DedupEntityType.QUERY_PARAM,
        "parameter": DedupEntityType.PARAMETER_DEF,
    }
    if s in aliases:
        return aliases[s]
    return DedupEntityType(s)


class DeduplicationService:
    """Authoritative orchestrator for Stage 43 normalization, matching, merging & reconciliation."""

    def __init__(self, repository: Optional[DedupRepository] = None) -> None:
        self._repository = repository
        self._bootstrapped = False
        self._bootstrap_lock = threading.Lock()
        self._cancelled_jobs: set[str] = set()
        if repository is not None:
            self._ensure_bootstrapped()

    def _ensure_bootstrapped(self) -> None:
        with self._bootstrap_lock:
            if self._repository is None:
                self._repository = DedupRepository()
            if not self._bootstrapped:
                self._repository.sync_rules(DEFAULT_CANONICAL_RULES)
                self._bootstrapped = True

    @property
    def repository(self) -> DedupRepository:
        self._ensure_bootstrapped()
        assert self._repository is not None
        return self._repository

    @repository.setter
    def repository(self, value: DedupRepository) -> None:
        self._repository = value
        self._bootstrapped = False

    def inspect_normalization(
        self,
        entity_type: DedupEntityType | str,
        raw_value: str,
        attributes: Optional[Dict[str, Any]] = None,
        *,
        config_overrides: Optional[Dict[str, Any]] = None,
    ) -> NormalizedRepresentation:
        cfg, _, _ = resolve_stage43_config(explicit_overrides=config_overrides)
        et = _norm_entity_type(entity_type)
        obs = RawObservationRecord(
            raw_obs_id=f"preview_{uuid.uuid4().hex[:8]}",
            workspace_id=cfg.workspace_id,
            entity_type=et,
            raw_value=raw_value,
            raw_payload=attributes or {},
        )
        return UniversalNormalizerEngine.normalize(obs, config=cfg)

    def ingest_observation(
        self,
        inp: IngestionObservationInput | Dict[str, Any],
        *,
        profile: Optional[str] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        persist_on_dry_run: bool = False,
    ) -> Dict[str, Any]:
        req = inp if isinstance(inp, IngestionObservationInput) else IngestionObservationInput(**inp)
        cfg, _, warns = resolve_stage43_config(profile=profile, explicit_overrides={**(explicit_overrides or {}), "workspace_id": req.workspace_id})
        ws = sanitize_workspace_id(req.workspace_id)
        et = _norm_entity_type(req.entity_type)

        raw_obs = RawObservationRecord(
            workspace_id=ws,
            target_scope=req.target_scope,
            source_stage=req.source_stage,
            source_tool=req.source_tool,
            source_provider=req.source_provider,
            source_record_id=req.source_record_id,
            entity_type=et,
            raw_value=req.raw_value,
            raw_payload=req.attributes,
            evidence_ref=req.evidence_ref,
            evidence_sha256=req.evidence_sha256,
            original_confidence=req.confidence,
            observed_at=req.observed_at or _now(),
        )
        norm = UniversalNormalizerEngine.normalize(raw_obs, config=cfg)

        # Fast indexed lookup first: exact canonical_key or active alias_key -> O(1) hit!
        fast_ent, aliases_map = self.repository.get_entity_by_key_or_alias(ws, norm.canonical_key)
        if fast_ent is not None and cfg.enable_exact_matching:
            existing = [fast_ent]
        else:
            host_fam = {"hostname", "fqdn", "subdomain"}
            sc_types = sorted(host_fam) if (cfg.enable_source_aware_matching and et.value in host_fam) else [et.value]
            existing = self.repository.list_entities(workspace_id=ws, entity_types=sc_types, limit=500)
            aliases_map = self.repository.list_aliases_map(ws) if existing else {}
        matched_ent, evaluation, sim_cands, conflicts = DuplicateMatcherEngine.evaluate_against_index(
            obs=raw_obs,
            norm=norm,
            existing_entities=existing,
            aliases_map=aliases_map,
            config=cfg,
        )

        # Determine association outcome cleanly without destroying unresolved/conflicting records
        should_auto = False
        assoc_state = AssociationState.UNRESOLVED
        dec_type = DecisionType.HELD_UNRESOLVED_NORM_FAILED
        target_ent: Optional[CanonicalEntityRecord] = None

        if norm.norm_status in (NormalizationStatus.FAILED, NormalizationStatus.REJECTED):
            assoc_state = AssociationState.UNRESOLVED
            dec_type = DecisionType.HELD_UNRESOLVED_NORM_FAILED
        elif conflicts:
            assoc_state = AssociationState.CONFLICTING
            dec_type = DecisionType.HELD_CONFLICT
            target_ent = matched_ent or (existing[0] if evaluation.candidate_canonical_id and (ce := self.repository.get_entity(evaluation.candidate_canonical_id, workspace_id=ws)) else None)
            if evaluation.candidate_canonical_id and not target_ent:
                target_ent = self.repository.get_entity(evaluation.candidate_canonical_id, workspace_id=ws)
        elif matched_ent is not None:
            is_exact = evaluation.match_category == MatchCategory.EXACT_IDENTITY_MATCH and cfg.auto_associate_exact
            is_struct = evaluation.match_category == MatchCategory.STRONG_STRUCTURED_MATCH and cfg.auto_associate_structured
            if is_exact or is_struct:
                should_auto = True
                assoc_state = AssociationState.ACTIVE
                dec_type = DecisionType.AUTO_ASSOCIATED_EXACT if is_exact else DecisionType.AUTO_ASSOCIATED_STRUCTURED
                target_ent = matched_ent
            else:
                assoc_state = AssociationState.PROVISIONAL
                dec_type = DecisionType.HELD_PROVISIONAL_CANDIDATE
                target_ent = matched_ent
        elif sim_cands:
            # Never auto-merge similarity candidates unless explicitly overridden; still create canonical entity for new distinct form + candidate link!
            target_ent = self._build_new_canonical_entity(ws, raw_obs, norm)
            assoc_state = AssociationState.ACTIVE
            dec_type = DecisionType.CREATED_CANONICAL
        else:
            target_ent = self._build_new_canonical_entity(ws, raw_obs, norm)
            assoc_state = AssociationState.ACTIVE
            dec_type = DecisionType.CREATED_CANONICAL

        decision = DedupDecisionRecord(
            workspace_id=ws,
            raw_obs_id=raw_obs.raw_obs_id,
            canonical_id=target_ent.canonical_id if target_ent else evaluation.candidate_canonical_id,
            decision_type=dec_type,
            match_category=evaluation.match_category,
            confidence_score=evaluation.confidence_score,
            reason=evaluation.reason,
            confirmation_required=(dec_type in (DecisionType.HELD_PROVISIONAL_CANDIDATE, DecisionType.HELD_CONFLICT)),
            reversible=True,
        )

        assoc = EntityAssociationRecord(
            workspace_id=ws,
            raw_obs_id=raw_obs.raw_obs_id,
            canonical_id=target_ent.canonical_id if (target_ent and assoc_state == AssociationState.ACTIVE) else None,
            association_state=assoc_state,
            match_category=evaluation.match_category,
            confidence_score=evaluation.confidence_score,
            decision_id=decision.decision_id,
        )

        hist = AssociationHistoryRecord(
            workspace_id=ws,
            assoc_id=assoc.assoc_id,
            raw_obs_id=raw_obs.raw_obs_id,
            from_canonical_id=None,
            to_canonical_id=assoc.canonical_id,
            action="created",
            actor="dedup_service",
            reason=evaluation.reason,
            reversible_payload={"decision_id": decision.decision_id, "norm_key": norm.canonical_key},
        )

        created_cands: List[DuplicateCandidateRecord] = []
        if sim_cands and target_ent:
            for c_ent, sim_score, m_fields, d_fields in sim_cands:
                if c_ent.canonical_id == target_ent.canonical_id:
                    continue
                created_cands.append(
                    DuplicateCandidateRecord(
                        workspace_id=ws,
                        entity_type=et,
                        left_canonical_id=c_ent.canonical_id,
                        right_canonical_id=target_ent.canonical_id,
                        match_category=evaluation.match_category,
                        confidence_score=sim_score,
                        matching_fields=m_fields,
                        differing_fields=d_fields,
                        evidence_summary={
                            "left_sources": c_ent.distinct_source_count,
                            "right_source": raw_obs.source_tool,
                        },
                        recommended_action="manual_review_confirm_or_reject",
                        explanation=f"Detected {evaluation.match_category.value} (score={sim_score}) on {', '.join(m_fields)}; differing: {', '.join(d_fields)}.",
                    )
                )

        if cfg.dry_run and not persist_on_dry_run:
            return {
                "dry_run": True,
                "raw_observation": raw_obs.model_dump(mode="json"),
                "normalized": norm.model_dump(mode="json"),
                "evaluation": evaluation.model_dump(mode="json"),
                "decision": decision.model_dump(mode="json"),
                "canonical_entity": target_ent.model_dump(mode="json") if target_ent else None,
                "candidates_detected": len(created_cands),
                "conflicts_detected": len(conflicts),
                "warnings": warns,
            }

        # Persist atomically: immutable observation -> normalized identity -> canonical entity -> assoc & history -> eval/decision -> candidates/conflicts
        self.repository.save_raw_observation(raw_obs)
        self.repository.save_normalized_identity(norm)

        if target_ent and assoc_state == AssociationState.ACTIVE:
            if matched_ent is not None and should_auto:
                prior_obs = self.repository.get_observations_for_entity(matched_ent.canonical_id, workspace_id=ws)
                all_obs = prior_obs + [raw_obs]
                ag_state, src_cnt, ev_cnt = DeterministicMerger.compute_agreement_state(
                    all_obs, has_conflicts=(matched_ent.has_conflicts or bool(conflicts))
                )
                matched_ent.observation_count = len(all_obs)
                matched_ent.distinct_source_count = src_cnt
                matched_ent.evidence_count = ev_cnt
                matched_ent.agreement_state = ag_state
                matched_ent.identity_confidence = max(matched_ent.identity_confidence, norm.norm_confidence)
                matched_ent.first_observed_at = min(matched_ent.first_observed_at, raw_obs.observed_at)
                matched_ent.last_observed_at = max(matched_ent.last_observed_at, raw_obs.observed_at)
                matched_ent.updated_at = _now()
                target_ent = matched_ent
            self.repository.upsert_canonical_entity(target_ent)

            # Record raw variant alias if original raw value differs from normalized string cleanly
            if req.raw_value.strip() and req.raw_value.strip() != target_ent.canonical_value:
                self.repository.add_alias(
                    IdentityAliasRecord(
                        canonical_id=target_ent.canonical_id,
                        workspace_id=ws,
                        entity_type=et,
                        alias_key=f"raw_variant:{et.value}:{req.raw_value.strip()[:256]}",
                        alias_value=req.raw_value.strip()[:2048],
                        alias_kind="variant",
                    )
                )

        self.repository.save_association_and_history(assoc, hist)
        self.repository.save_evaluation_and_decision(evaluation, decision)
        for c in created_cands:
            self.repository.save_candidate(c)
        for cf in conflicts:
            self.repository.save_conflict(cf)

        return {
            "dry_run": False,
            "raw_obs_id": raw_obs.raw_obs_id,
            "canonical_id": assoc.canonical_id,
            "association_state": assoc.association_state.value,
            "match_category": evaluation.match_category.value,
            "confidence_score": evaluation.confidence_score,
            "decision_type": decision.decision_type.value,
            "canonical_entity": target_ent.model_dump(mode="json") if target_ent else None,
            "candidates_created": len(created_cands),
            "conflicts_flagged": len(conflicts),
        }

    def _build_new_canonical_entity(
        self,
        workspace_id: str,
        obs: RawObservationRecord,
        norm: NormalizedRepresentation,
    ) -> CanonicalEntityRecord:
        cid = _canonical_id_for(workspace_id, obs.entity_type, norm.canonical_key)
        attrs = {**norm.distinguishing_attrs, **norm.optional_attrs, "_primary_source": obs.source_tool}
        if norm.content_hash:
            attrs["content_hash"] = norm.content_hash
        return CanonicalEntityRecord(
            canonical_id=cid,
            workspace_id=workspace_id,
            target_scope=obs.target_scope,
            entity_type=obs.entity_type,
            canonical_key=norm.canonical_key,
            canonical_value=norm.normalized_value or obs.raw_value,
            display_value=norm.normalized_value or obs.raw_value,
            normalized_attributes=attrs,
            identity_confidence=round(min(norm.norm_confidence, max(0.5, obs.original_confidence)), 4),
            distinct_source_count=1,
            observation_count=1,
            evidence_count=1 if (obs.evidence_ref or obs.evidence_sha256) else 0,
            agreement_state=AgreementState.SINGLE_SOURCE,
            first_observed_at=obs.observed_at,
            last_observed_at=obs.observed_at,
        )

    def _collect_cross_stage_records(
        self,
        cfg: DedupConfig,
    ) -> List[IngestionObservationInput]:
        """Safely gather existing intelligence rows across ReconX stages without failing on missing tables."""
        items: List[IngestionObservationInput] = []
        ws = sanitize_workspace_id(cfg.workspace_id)
        allowed_stages = (
            {s.strip().lower() for s in cfg.selected_source_stages.split(",") if s.strip()}
            if cfg.selected_source_stages
            else None
        )

        with self.repository._engine.begin() as conn:
            tbls = {r[0] for r in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()}

            if "assets" in tbls and (not allowed_stages or "stage7" in allowed_stages):
                rows = conn.execute(text("SELECT id, project_id, asset_type, value, source, first_seen FROM assets LIMIT 1000")).fetchall()
                for r in rows:
                    m = dict(r._mapping)
                    try:
                        et = _norm_entity_type(m["asset_type"])
                    except Exception:
                        et = DedupEntityType.HOSTNAME
                    items.append(IngestionObservationInput(
                        workspace_id=ws,
                        target_scope=m.get("project_id") or "default",
                        source_stage="stage7",
                        source_tool=m.get("source") or "assets_table",
                        source_record_id=f"asset:{m['id']}",
                        entity_type=et,
                        raw_value=m["value"],
                        confidence=0.90,
                    ))

            if "api_endpoints" in tbls and cfg.include_js_api and (not allowed_stages or "stage34" in allowed_stages):
                cols = {c[1] for c in conn.execute(text("PRAGMA table_info(api_endpoints)")).fetchall()}
                if {"endpoint_id", "full_url", "http_method"}.issubset(cols):
                    rows = conn.execute(text("SELECT endpoint_id, full_url, http_method FROM api_endpoints LIMIT 500")).fetchall()
                    for r in rows:
                        m = dict(r._mapping)
                        if m.get("full_url"):
                            items.append(IngestionObservationInput(
                                workspace_id=ws, source_stage="stage34", source_tool="api_intel",
                                source_record_id=f"api_ep:{m['endpoint_id']}",
                                entity_type=DedupEntityType.API_ENDPOINT,
                                raw_value=m["full_url"],
                                attributes={"http_method": m.get("http_method") or "GET"},
                                confidence=0.90,
                            ))

            if "js_inventory_assets" in tbls and cfg.include_js_api and (not allowed_stages or "stage32" in allowed_stages):
                cols = {c[1] for c in conn.execute(text("PRAGMA table_info(js_inventory_assets)")).fetchall()}
                if {"asset_id", "url"}.issubset(cols):
                    rows = conn.execute(text("SELECT asset_id, url FROM js_inventory_assets LIMIT 500")).fetchall()
                    for r in rows:
                        m = dict(r._mapping)
                        if m.get("url"):
                            items.append(IngestionObservationInput(
                                workspace_id=ws, source_stage="stage32", source_tool="js_discovery",
                                source_record_id=f"js:{m['asset_id']}",
                                entity_type=DedupEntityType.JS_ASSET,
                                raw_value=m["url"],
                                confidence=0.88,
                            ))

            if "tech_intel_detections" in tbls and cfg.include_tech_infra and (not allowed_stages or "stage38" in allowed_stages):
                cols = {c[1] for c in conn.execute(text("PRAGMA table_info(tech_intel_detections)")).fetchall()}
                if {"detection_id", "raw_name"}.issubset(cols):
                    rows = conn.execute(text("SELECT detection_id, raw_name, version_detected FROM tech_intel_detections LIMIT 500")).fetchall()
                    for r in rows:
                        m = dict(r._mapping)
                        if m.get("raw_name"):
                            items.append(IngestionObservationInput(
                                workspace_id=ws, source_stage="stage38", source_tool="tech_intel",
                                source_record_id=f"tech:{m['detection_id']}",
                                entity_type=DedupEntityType.TECHNOLOGY,
                                raw_value=m["raw_name"],
                                attributes={"version": m.get("version_detected")} if m.get("version_detected") else {},
                                confidence=0.85,
                            ))

            if "ext_intel_records" in tbls and cfg.include_providers_tools and (not allowed_stages or "stage40" in allowed_stages):
                cols = {c[1] for c in conn.execute(text("PRAGMA table_info(ext_intel_records)")).fetchall()}
                if {"record_id", "provider_id", "normalized_entity"}.issubset(cols):
                    rows = conn.execute(text("SELECT record_id, provider_id, query_type, normalized_entity FROM ext_intel_records LIMIT 500")).fetchall()
                    for r in rows:
                        m = dict(r._mapping)
                        if m.get("normalized_entity"):
                            items.append(IngestionObservationInput(
                                workspace_id=ws, source_stage="stage40", source_tool=m["provider_id"],
                                source_provider=m["provider_id"],
                                source_record_id=m["record_id"],
                                entity_type=DedupEntityType.PROVIDER_OBSERVATION,
                                raw_value=m["normalized_entity"],
                                attributes={"provider_id": m["provider_id"], "query_type": m.get("query_type")},
                                confidence=0.82,
                            ))

            if "th_tool_records" in tbls and cfg.include_providers_tools and (not allowed_stages or "stage42" in allowed_stages):
                cols = {c[1] for c in conn.execute(text("PRAGMA table_info(th_tool_records)")).fetchall()}
                if {"tool_id", "display_name"}.issubset(cols):
                    rows = conn.execute(text("SELECT tool_id, detected_version FROM th_tool_records LIMIT 200")).fetchall()
                    for r in rows:
                        m = dict(r._mapping)
                        items.append(IngestionObservationInput(
                            workspace_id=ws, source_stage="stage42", source_tool="tool_health",
                            source_record_id=f"th:{m['tool_id']}",
                            entity_type=DedupEntityType.TOOL_IDENTITY,
                            raw_value=m["tool_id"],
                            confidence=0.95,
                        ))

        return items[: cfg.max_records_per_run]

    async def run_reconciliation_async(
        self,
        *,
        observations: Optional[List[IngestionObservationInput | Dict[str, Any]]] = None,
        profile: Optional[str] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        dry_run: Optional[bool] = None,
        resume_job_id: Optional[str] = None,
    ) -> ReconciliationJobRecord:
        ov = dict(explicit_overrides or {})
        if dry_run is not None:
            ov["dry_run"] = dry_run
        cfg, _, _ = resolve_stage43_config(profile=profile, explicit_overrides=ov)
        ws = sanitize_workspace_id(cfg.workspace_id)

        if resume_job_id and (prev := self.repository.get_job(resume_job_id)):
            job = prev
            job.status = "running"
            start_offset = sum(c.processed_count for c in job.checkpoints[-1:])
        else:
            job = ReconciliationJobRecord(
                workspace_id=ws,
                profile=cfg.profile,
                status="running",
                dry_run=cfg.dry_run,
                config=cfg.model_dump(mode="json", exclude={"resolved_flags"}),
                before_snapshot=self.repository.get_overview_metrics(ws),
            )
            self.repository.save_job(job)
            start_offset = 0

        source_items: List[IngestionObservationInput] = (
            [i if isinstance(i, IngestionObservationInput) else IngestionObservationInput(**i) for i in observations]
            if observations is not None
            else self._collect_cross_stage_records(cfg)
        )
        source_items = source_items[: cfg.max_records_per_run]

        # Idempotent filter for already-ingested identical (source_stage, source_tool, source_record_id)
        existing_sig_keys: set[Tuple[str, str, str]] = set()
        with self.repository._engine.begin() as conn:
            sig_rows = conn.execute(
                text("SELECT source_stage, source_tool, COALESCE(source_record_id, '') FROM dedup_raw_observations WHERE workspace_id = :ws"),
                {"ws": ws},
            ).fetchall()
            existing_sig_keys = {(r[0], r[1], r[2]) for r in sig_rows if r[2]}

        batch_sz = max(1, cfg.batch_size)
        for idx in range(start_offset, len(source_items), batch_sz):
            if job.job_id in self._cancelled_jobs:
                job.cancelled = True
                job.status = "cancelled"
                break
            chunk = source_items[idx : idx + batch_sz]
            for item in chunk:
                if job.job_id in self._cancelled_jobs:
                    job.cancelled = True
                    job.status = "cancelled"
                    break
                job.total_scanned += 1
                try:
                    sig = (item.source_stage, item.source_tool, item.source_record_id or "")
                    if item.source_record_id and sig in existing_sig_keys:
                        continue
                    res = await asyncio.to_thread(
                        self.ingest_observation,
                        item,
                        profile=cfg.profile,
                        explicit_overrides=ov,
                    )
                    if res.get("decision_type") == DecisionType.AUTO_ASSOCIATED_EXACT.value:
                        job.exact_merged += 1
                    elif res.get("decision_type") == DecisionType.AUTO_ASSOCIATED_STRUCTURED.value:
                        job.structured_merged += 1
                    elif res.get("decision_type") == DecisionType.HELD_UNRESOLVED_NORM_FAILED.value:
                        job.failed_normalizations += 1
                    job.candidates_created += int(res.get("candidates_created", 0))
                    job.conflicts_flagged += int(res.get("conflicts_flagged", 0))
                    if item.source_record_id and not cfg.dry_run:
                        existing_sig_keys.add(sig)
                except Exception as exc:
                    job.errors_count += 1
                    job.errors.append(
                        ReconciliationErrorRecord(
                            job_id=job.job_id,
                            source_stage=item.source_stage,
                            error_type=type(exc).__name__,
                            error_message=str(exc)[:500],
                        )
                    )

            job.checkpoints.append(
                ReconciliationCheckpointRecord(
                    job_id=job.job_id,
                    source_stage=chunk[-1].source_stage if chunk else "batch",
                    batch_index=(idx // batch_sz) + 1,
                    last_cursor=str(min(len(source_items), idx + len(chunk))),
                    processed_count=min(len(source_items), idx + len(chunk)),
                )
            )
            self.repository.save_job(job)

        if cfg.enable_graph_reconciliation and not cfg.dry_run and not job.cancelled:
            self._reconcile_stage22_graph_edges(ws)

        if not job.cancelled:
            job.status = "completed"
        job.completed_at = _now()
        job.after_snapshot = self.repository.get_overview_metrics(ws)
        self.repository.save_job(job)
        return job

    def run_reconciliation(self, **kwargs: Any) -> ReconciliationJobRecord:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(self.run_reconciliation_async(**kwargs))
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(lambda: asyncio.run(self.run_reconciliation_async(**kwargs))).result()

    def _reconcile_stage22_graph_edges(self, workspace_id: str) -> int:
        with self.repository._engine.begin() as conn:
            has_edges = conn.execute(
                text("SELECT name FROM sqlite_master WHERE type='table' AND name='attack_surface_edges'")
            ).fetchone()
            if not has_edges:
                return 0
            rows = conn.execute(
                text("""
                    SELECT n1.canonical_id AS src_cid, n2.canonical_id AS tgt_cid, e.relationship_type, e.source_system
                    FROM attack_surface_edges e
                    JOIN attack_surface_nodes n1 ON e.source_id = n1.id
                    JOIN attack_surface_nodes n2 ON e.target_id = n2.id
                    LIMIT 1000
                """)
            ).fetchall()
            # Ensure target canonical entities exist before attaching edge ref FK cleanly
            active_cids = {
                r[0]
                for r in conn.execute(
                    text("SELECT canonical_id FROM dedup_canonical_entities WHERE workspace_id = :ws"),
                    {"ws": workspace_id},
                ).fetchall()
            }
        raw_edges = [
            {
                "source_canonical_id": r[0],
                "target_canonical_id": r[1],
                "relationship_type": r[2],
                "evidence_ref": r[3],
            }
            for r in rows
            if r[0] in active_cids
        ]
        if not raw_edges:
            return 0
        aliases = self.repository.list_aliases_map(workspace_id)
        refs = DedupGraphBridge.reconcile_edges(workspace_id=workspace_id, raw_edges=raw_edges, alias_to_survivor=aliases)
        return self.repository.upsert_graph_references(refs)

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

    def preview_manual_merge(self, left_canonical_id: str, right_canonical_id: str, *, workspace_id: str = "default", policy: str = "highest_confidence_then_oldest") -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        left = self.repository.get_entity(left_canonical_id, workspace_id=ws)
        right = self.repository.get_entity(right_canonical_id, workspace_id=ws)
        if not left or not right:
            raise KeyError("One or both canonical entities not found inside workspace.")
        return DeterministicMerger.preview_merge(left, right, policy=policy)

    def confirm_manual_merge(
        self,
        left_canonical_id: str,
        right_canonical_id: str,
        *,
        workspace_id: str = "default",
        confirm: bool = False,
        actor: str = "operator",
        reason: str = "Confirmed equivalent duplicate entities.",
        policy: str = "highest_confidence_then_oldest",
        candidate_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        left = self.repository.get_entity(left_canonical_id, workspace_id=ws)
        right = self.repository.get_entity(right_canonical_id, workspace_id=ws)
        if not left or not right:
            raise KeyError("One or both canonical entities not found inside workspace.")
        survivor, absorbed, alias, decision = DeterministicMerger.prepare_confirmed_merge(
            left, right, confirm=confirm, actor=actor, reason=reason, policy=policy
        )
        moved = self.repository.apply_merge_transaction(survivor, absorbed, alias, decision, actor)
        if candidate_id:
            self.repository.update_candidate_status(candidate_id, "confirmed_merge", actor, workspace_id=ws)
        return {
            "decision_id": decision.decision_id,
            "survivor_id": survivor.canonical_id,
            "absorbed_id": absorbed.canonical_id,
            "observations_reassociated": moved,
            "reversible": True,
        }

    def reject_candidate(self, candidate_id: str, *, workspace_id: str = "default", actor: str = "operator") -> bool:
        self.repository.update_candidate_status(candidate_id, "rejected_distinct", actor, workspace_id=workspace_id)
        return True

    def rollback_decision(self, decision_id: str, *, workspace_id: str = "default", actor: str = "operator", reason: str = "Operator rollback") -> Dict[str, Any]:
        return self.repository.reverse_merge_decision(decision_id, workspace_id=workspace_id, actor=actor, reason=reason)

    def get_overview(self, workspace_id: str = "default") -> Dict[str, Any]:
        return self.repository.get_overview_metrics(workspace_id)

    def get_entity(self, canonical_id: str, *, workspace_id: str = "default") -> Optional[EntityDetailBundle]:
        return self.repository.get_entity_bundle(canonical_id, workspace_id=workspace_id)

    def list_entities(self, *, workspace_id: str = "default", entity_type: Optional[str] = None, limit: int = 200) -> List[CanonicalEntityRecord]:
        return self.repository.list_entities(workspace_id=workspace_id, entity_type=entity_type, limit=limit)

    def search(self, **kwargs: Any) -> Dict[str, Any]:
        return self.repository.search_entities(**kwargs)

    def list_candidates(self, **kwargs: Any) -> List[DuplicateCandidateRecord]:
        return self.repository.list_candidates(**kwargs)

    def list_conflicts(self, **kwargs: Any) -> List[Any]:
        return self.repository.list_conflicts(**kwargs)

    def list_unresolved(self, *, workspace_id: str = "default", limit: int = 200) -> List[Dict[str, Any]]:
        return self.repository.list_unresolved_observations(workspace_id=workspace_id, limit=limit)

    def list_jobs(self, *, workspace_id: str = "default", limit: int = 50) -> List[ReconciliationJobRecord]:
        return self.repository.list_jobs(workspace_id=workspace_id, limit=limit)

    def export_report(self, *, workspace_id: str = "default", fmt: str = "json") -> str:
        ws = sanitize_workspace_id(workspace_id)
        return DedupExporter.export(
            entities=self.repository.list_entities(workspace_id=ws, limit=2000),
            candidates=self.repository.list_candidates(workspace_id=ws, status=None, limit=500),
            conflicts=self.repository.list_conflicts(workspace_id=ws, limit=500),
            jobs=self.repository.list_jobs(workspace_id=ws, limit=50),
            metrics=self.repository.get_overview_metrics(ws),
            fmt=fmt,
        )


dedup_service = DeduplicationService()
