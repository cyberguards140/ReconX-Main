"""
ReconX Stage 45 — Collection Snapshot Assembler & Completeness Evaluator.

Assembles point-in-time snapshots tied to explicit execution contexts (sources,
providers, enabled stages, errors, rate-limits and tool availability) without ever
treating partial or failed runs as equivalent to complete snapshots.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional

from sqlalchemy import text
from sqlalchemy.engine import Engine

from reconx.core.evolution.models import (
    PresenceState,
    SnapshotCompleteness,
    SnapshotEntityEntry,
    SnapshotRecord,
    SnapshotRelationshipEntry,
    SnapshotSourceStatus,
)
from reconx.core.evolution.security import sanitize_scope, sanitize_workspace_id, stable_digest


def evaluate_completeness(
    *,
    collection_status: str,
    unavailable_tools: List[str],
    rate_limited_providers: List[str],
    timed_out_sources: List[str],
    disabled_stages: List[str],
    errors: List[str],
    is_reconstructed: bool = False,
) -> SnapshotCompleteness:
    st = (collection_status or "completed").strip().lower()
    if st in ("failed", "error"):
        return SnapshotCompleteness.FAILED
    if st == "cancelled":
        return SnapshotCompleteness.CANCELLED
    if st == "interrupted":
        return SnapshotCompleteness.INTERRUPTED
    if st == "partial":
        return SnapshotCompleteness.PARTIAL
    if st == "not_comparable":
        return SnapshotCompleteness.NOT_COMPARABLE
    if unavailable_tools or rate_limited_providers or timed_out_sources or errors:
        return SnapshotCompleteness.INCOMPLETE_SOURCE_FAILURE
    if is_reconstructed:
        # Reconstructed snapshots lacking full source execution assurance must remain qualified partial
        return SnapshotCompleteness.PARTIAL
    if disabled_stages:
        return SnapshotCompleteness.PARTIAL
    return SnapshotCompleteness.COMPLETE


class SnapshotAssembler:
    """Assembles complete or partial-qualified snapshots from payloads and cross-stage ReconX tables."""

    @staticmethod
    def build_snapshot_from_inputs(
        *,
        workspace_id: str,
        target_scope: str,
        entities: List[SnapshotEntityEntry | Dict[str, Any]],
        relationships: Optional[List[SnapshotRelationshipEntry | Dict[str, Any]]] = None,
        source_statuses: Optional[List[SnapshotSourceStatus | Dict[str, Any]]] = None,
        collection_id: Optional[str] = None,
        execution_id: Optional[str] = None,
        scope_definition_ref: str = "default",
        collection_status: str = "completed",
        completeness_override: Optional[SnapshotCompleteness] = None,
        source_tools: Optional[List[str]] = None,
        external_providers: Optional[List[str]] = None,
        enabled_stages: Optional[List[str]] = None,
        enabled_capabilities: Optional[List[str]] = None,
        unavailable_tools: Optional[List[str]] = None,
        rate_limited_providers: Optional[List[str]] = None,
        timed_out_sources: Optional[List[str]] = None,
        disabled_stages: Optional[List[str]] = None,
        errors: Optional[List[str]] = None,
        is_reconstructed: bool = False,
        collection_started_at: Optional[datetime] = None,
        collection_ended_at: Optional[datetime] = None,
    ) -> Tuple[SnapshotRecord, List[SnapshotEntityEntry], List[SnapshotRelationshipEntry], List[SnapshotSourceStatus]]:
        ws = sanitize_workspace_id(workspace_id)
        scope = sanitize_scope(target_scope)
        now = datetime.now(timezone.utc)
        c_start = collection_started_at or now
        c_end = collection_ended_at or now

        unavail = list(unavailable_tools or [])
        rl_prov = list(rate_limited_providers or [])
        tout = list(timed_out_sources or [])
        dis_st = list(disabled_stages or [])
        errs = list(errors or [])

        src_objs = [s if isinstance(s, SnapshotSourceStatus) else SnapshotSourceStatus(**s) for s in (source_statuses or [])]
        for s in src_objs:
            sl = s.status.lower()
            if sl == "unavailable" and s.source_name not in unavail:
                unavail.append(s.source_name)
            elif sl == "rate_limited" and s.source_name not in rl_prov:
                rl_prov.append(s.source_name)
            elif sl == "timed_out" and s.source_name not in tout:
                tout.append(s.source_name)
            elif sl == "disabled" and s.source_name not in dis_st:
                dis_st.append(s.source_name)
            elif sl == "failed" and s.error_message:
                errs.append(f"{s.source_name}: {s.error_message}")

        completeness = completeness_override or evaluate_completeness(
            collection_status=collection_status,
            unavailable_tools=unavail,
            rate_limited_providers=rl_prov,
            timed_out_sources=tout,
            disabled_stages=dis_st,
            errors=errs,
            is_reconstructed=is_reconstructed,
        )

        ent_objs: List[SnapshotEntityEntry] = []
        seen_cids: set[str] = set()
        tools_used = set(source_tools or [])
        for raw_e in entities:
            e = raw_e if isinstance(raw_e, SnapshotEntityEntry) else SnapshotEntityEntry(**raw_e)
            e.workspace_id = ws
            if not e.canonical_id:
                e.canonical_id = f"dedup_{e.entity_type[:10]}_{stable_digest(f'{ws}:{e.entity_type}:{e.canonical_value}', 16)}"
            if e.canonical_id in seen_cids:
                continue
            seen_cids.add(e.canonical_id)
            tools_used.update(e.source_tools)
            ent_objs.append(e)

        ent_val_map = {e.canonical_id: e.canonical_value for e in ent_objs}
        rel_objs: List[SnapshotRelationshipEntry] = []
        for raw_r in (relationships or []):
            if isinstance(raw_r, SnapshotRelationshipEntry):
                r = raw_r
            else:
                rd = dict(raw_r)
                if "confidence" in rd and "confidence_score" not in rd:
                    rd["confidence_score"] = rd.pop("confidence")
                src_cid = str(rd.get("source_canonical_id") or "")
                tgt_cid = str(rd.get("target_canonical_id") or "")
                rtype = str(rd.get("relationship_type") or "related_to")
                rd.setdefault("source_value", ent_val_map.get(src_cid, src_cid))
                rd.setdefault("target_value", ent_val_map.get(tgt_cid, tgt_cid))
                rd.setdefault(
                    "relationship_id",
                    f"rel_{stable_digest(f'{ws}:{src_cid}:{rtype}:{tgt_cid}', 16)}",
                )
                r = SnapshotRelationshipEntry(**rd)
            r.workspace_id = ws
            rel_objs.append(r)

        digest_seed = "|".join(sorted(f"{e.canonical_id}:{e.content_hash or ''}" for e in ent_objs))
        snap = SnapshotRecord(
            workspace_id=ws,
            target_scope=scope,
            collection_id=collection_id,
            execution_id=execution_id,
            collection_started_at=c_start,
            collection_ended_at=c_end,
            created_at=now,
            source_tools=sorted(tools_used),
            external_providers=list(external_providers or []),
            enabled_stages=list(enabled_stages or []),
            enabled_capabilities=list(enabled_capabilities or []),
            collection_status=collection_status,
            scope_definition_ref=scope_definition_ref,
            completeness_state=completeness,
            is_reconstructed=is_reconstructed,
            errors=errs,
            missing_sources=sorted(set(unavail + rl_prov + tout)),
            unavailable_tools=sorted(set(unavail)),
            rate_limited_providers=sorted(set(rl_prov)),
            disabled_stages=sorted(set(dis_st)),
            timed_out_sources=sorted(set(tout)),
            observation_count=sum(max(1, len(e.obs_ref_ids)) for e in ent_objs),
            entity_count=len(ent_objs),
            relationship_count=len(rel_objs),
            provenance={"assembled_at": now.isoformat(), "reconstructed": is_reconstructed},
            content_digest=stable_digest(digest_seed, 32),
        )
        for e in ent_objs:
            e.snapshot_id = snap.snapshot_id
            e.se_id = f"hse_{stable_digest(f'{snap.snapshot_id}:{e.canonical_id}', 16)}"
        for r in rel_objs:
            r.snapshot_id = snap.snapshot_id
            r.sr_id = f"hsr_{stable_digest(f'{snap.snapshot_id}:{r.relationship_id}', 16)}"
        for idx, s in enumerate(src_objs):
            s.snapshot_id = snap.snapshot_id
            s.ss_id = f"hsrc_{stable_digest(f'{snap.snapshot_id}:{s.source_name}:{idx}', 16)}"
        return snap, ent_objs, rel_objs, src_objs

    @staticmethod
    def reconstruct_from_host_db(
        *,
        engine: Engine,
        workspace_id: str,
        target_scope: str = "default",
        max_records: int = 2500,
    ) -> Tuple[SnapshotRecord, List[SnapshotEntityEntry], List[SnapshotRelationshipEntry], List[SnapshotSourceStatus]]:
        """
        Safely capture/reconstruct a qualified snapshot from existing ReconX tables
        (Stages 7, 25, 34-44). Explicitly attaches Stage 42 unavailable-tool context.
        """
        ws = sanitize_workspace_id(workspace_id)
        entities: List[SnapshotEntityEntry] = []
        rels: List[SnapshotRelationshipEntry] = []
        src_statuses: List[SnapshotSourceStatus] = []
        unavail_tools: List[str] = []
        rl_providers: List[str] = []
        stages_seen: set[str] = set()
        ext_provs: set[str] = set()

        with engine.begin() as conn:
            tbls = {r[0] for r in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()}

            # Stage 42 health context
            if "th_tool_records" in tbls:
                for r in conn.execute(text("SELECT tool_id, overall_health, execution_readiness, detected_version FROM th_tool_records LIMIT 100")).fetchall():
                    st = "unavailable" if str(r[2]).lower() in ("blocked", "missing", "unavailable") or str(r[1]).lower() in ("unhealthy", "unavailable") else "completed"
                    if st == "unavailable":
                        unavail_tools.append(r[0])
                    src_statuses.append(SnapshotSourceStatus(source_name=r[0], source_kind="tool", source_version=r[3], status=st))
            if "th_provider_health" in tbls:
                for r in conn.execute(text("SELECT provider_id, connectivity_state, rate_limit_state FROM th_provider_health LIMIT 100")).fetchall():
                    ext_provs.add(r[0])
                    st = "rate_limited" if "limit" in str(r[2]).lower() and str(r[2]).lower() not in ("ok", "healthy", "none", "unknown") else (
                        "unavailable" if str(r[1]).lower() in ("unreachable", "down", "error") else "completed"
                    )
                    if st == "rate_limited":
                        rl_providers.append(r[0])
                    elif st == "unavailable":
                        unavail_tools.append(r[0])
                    src_statuses.append(SnapshotSourceStatus(source_name=r[0], source_kind="provider", status=st))

            # Prefer Stage 43 canonical entities if populated cleanly for this workspace
            if "dedup_canonical_entities" in tbls:
                d_rows = conn.execute(
                    text("SELECT canonical_id, entity_type, canonical_value, normalized_attributes_json, identity_confidence, first_observed_at, last_observed_at FROM dedup_canonical_entities WHERE workspace_id=:ws AND status='active' LIMIT :lim"),
                    {"ws": ws, "lim": max_records},
                ).fetchall()
                if d_rows:
                    stages_seen.add("stage43")
                for r in d_rows:
                    attrs = json.loads(r[3]) if r[3] else {}
                    entities.append(SnapshotEntityEntry(
                        workspace_id=ws,
                        canonical_id=r[0],
                        entity_type=r[1],
                        canonical_value=r[2],
                        attributes=attrs,
                        content_hash=attrs.get("content_hash"),
                        confidence=float(r[4] or 0.9),
                        source_tools=["stage43"],
                    ))

            # Fall back/supplement from Stage 7 assets & Stage 38 tech_intel & Stage 39 infra_intel
            if "assets" in tbls and len(entities) < max_records:
                stages_seen.add("stage7")
                for r in conn.execute(text("SELECT id, asset_type, value, source, status FROM assets LIMIT 500")).fetchall():
                    atype = str(r[1] or "hostname").lower()
                    if atype == "domain":
                        atype = "root_domain" if str(r[2]).count(".") == 1 else "subdomain"
                    elif atype == "ip":
                        atype = "ipv6" if ":" in str(r[2]) else "ipv4"
                    entities.append(SnapshotEntityEntry(
                        workspace_id=ws,
                        canonical_id=f"dedup_{atype[:10]}_{stable_digest(f'{ws}:{atype}:{str(r[2]).lower()}', 16)}",
                        entity_type=atype,
                        canonical_value=str(r[2]),
                        attributes={"asset_status": r[4]},
                        source_tools=[str(r[3] or "stage7")],
                        obs_ref_ids=[f"s7:{r[0]}"],
                    ))

            if "tech_intel_detections" in tbls and len(entities) < max_records:
                stages_seen.add("stage38")
                for r in conn.execute(text("SELECT detection_id, canonical_name, vendor, application, version_summary, confidence FROM tech_intel_detections LIMIT 300")).fetchall():
                    val = f"{r[3] or 'default'}:{r[1]}"
                    entities.append(SnapshotEntityEntry(
                        workspace_id=ws,
                        canonical_id=f"dedup_technology_{stable_digest(f'{ws}:technology:{val.lower()}', 16)}",
                        entity_type="technology",
                        canonical_value=val,
                        attributes={"vendor": r[2], "application": r[3], "version": r[4]},
                        confidence=float(r[5] or 0.8),
                        source_tools=["tech_intel"],
                        obs_ref_ids=[f"s38:{r[0]}"],
                    ))

            if "corr_relationships" in tbls:
                r_rows = conn.execute(
                    text("SELECT relationship_id, source_canonical_id, source_value, target_canonical_id, target_value, relationship_type, epistemic_class, confidence_score, independent_source_count, relationship_state FROM corr_relationships WHERE workspace_id=:ws LIMIT 1000"),
                    {"ws": ws},
                ).fetchall()
                if r_rows:
                    stages_seen.add("stage44")
                for r in r_rows:
                    rels.append(SnapshotRelationshipEntry(
                        workspace_id=ws,
                        relationship_id=r[0],
                        source_canonical_id=r[1],
                        source_value=r[2],
                        target_canonical_id=r[3],
                        target_value=r[4],
                        relationship_type=r[5],
                        epistemic_class=r[6],
                        confidence_score=float(r[7] or 0.8),
                        independent_source_count=int(r[8] or 1),
                        state=r[9],
                    ))

        return SnapshotAssembler.build_snapshot_from_inputs(
            workspace_id=ws,
            target_scope=target_scope,
            entities=entities[:max_records],
            relationships=rels,
            source_statuses=src_statuses,
            external_providers=sorted(ext_provs),
            enabled_stages=sorted(stages_seen),
            unavailable_tools=unavail_tools,
            rate_limited_providers=rl_providers,
            is_reconstructed=True,
        )
