"""
ReconX Stage 45 — SQLite FK-Safe Historical Snapshot, Diff & Timeline Repository (`15` `hist_*` Tables).
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import event, text
from sqlalchemy.engine import Engine

from reconx.core.evolution.models import (
    AttributeDeltaRecord,
    ChangeEventRecord,
    ChangeFamily,
    ChangeType,
    ComparisonResultRecord,
    EvolutionJobRecord,
    HistoricalGraphDelta,
    PresenceState,
    PriorityClass,
    SnapshotCompleteness,
    SnapshotEntityEntry,
    SnapshotRecord,
    SnapshotRelationshipEntry,
    SnapshotSourceStatus,
)
from reconx.core.evolution.security import (
    redact_secrets_from_text,
    sanitize_workspace_id,
    scrub_payload_secrets,
    stable_digest,
)


def _ensure_listeners(engine: Engine) -> None:
    if getattr(engine, "_s45_listeners_bound", False):
        return
    engine._s45_listeners_bound = True  # type: ignore[attr-defined]

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _conn_record):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    @event.listens_for(engine, "before_cursor_execute", retval=True)
    def _iso_dt(conn, cursor, statement, parameters, context, executemany):
        if isinstance(parameters, dict):
            parameters = {
                k: (v.isoformat() if isinstance(v, datetime) else v)
                for k, v in parameters.items()
            }
        elif isinstance(parameters, tuple):
            parameters = tuple(v.isoformat() if isinstance(v, datetime) else v for v in parameters)
        return statement, parameters


def _default_sync_engine() -> Engine:
    from reconx.core.database.session import sync_engine

    _ensure_listeners(sync_engine)
    return sync_engine


def _jdump(obj: Any) -> str:
    return json.dumps(obj, default=str)


def _jload(raw: Optional[str], default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except Exception:
        return default


def _dt(val: Any) -> datetime:
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
    if isinstance(val, str):
        try:
            d = datetime.fromisoformat(val.replace("Z", "+00:00"))
            return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        except Exception:
            pass
    return datetime.now(timezone.utc)


def _row_to_snapshot(m: Dict[str, Any]) -> SnapshotRecord:
    return SnapshotRecord(
        snapshot_id=m["snapshot_id"],
        workspace_id=m["workspace_id"],
        target_scope=m["target_scope"],
        collection_id=m.get("collection_id"),
        execution_id=m.get("execution_id"),
        collection_started_at=_dt(m["collection_started_at"]),
        collection_ended_at=_dt(m["collection_ended_at"]),
        created_at=_dt(m["created_at"]),
        source_tools=_jload(m.get("source_tools_json"), []),
        external_providers=_jload(m.get("external_providers_json"), []),
        enabled_stages=_jload(m.get("enabled_stages_json"), []),
        enabled_capabilities=_jload(m.get("enabled_capabilities_json"), []),
        collection_status=m["collection_status"],
        scope_definition_ref=m["scope_definition_ref"],
        completeness_state=SnapshotCompleteness(m["completeness_state"]),
        is_reconstructed=bool(m["is_reconstructed"]),
        errors=_jload(m.get("errors_json"), []),
        missing_sources=_jload(m.get("missing_sources_json"), []),
        unavailable_tools=_jload(m.get("unavailable_tools_json"), []),
        rate_limited_providers=_jload(m.get("rate_limited_providers_json"), []),
        disabled_stages=_jload(m.get("disabled_stages_json"), []),
        timed_out_sources=_jload(m.get("timed_out_sources_json"), []),
        observation_count=int(m["observation_count"]),
        entity_count=int(m["entity_count"]),
        relationship_count=int(m["relationship_count"]),
        schema_version=m["schema_version"],
        provenance=_jload(m.get("provenance_json"), {}),
        content_digest=m.get("content_digest"),
    )


def _row_to_change(m: Dict[str, Any]) -> ChangeEventRecord:
    return ChangeEventRecord(
        change_id=m["change_id"],
        comparison_id=m.get("comparison_id"),
        workspace_id=m["workspace_id"],
        target_scope=m["target_scope"],
        canonical_id=m["canonical_id"],
        entity_type=m["entity_type"],
        entity_value=m["entity_value"],
        change_family=ChangeFamily(m["change_family"]),
        change_type=ChangeType(m["change_type"]),
        presence_transition=m.get("presence_transition"),
        priority_class=PriorityClass(m["priority_class"]),
        priority_reason=m.get("priority_reason") or "",
        before_value=m.get("before_value"),
        after_value=m.get("after_value"),
        changed_attribute=m.get("changed_attribute"),
        semantic_diff=_jload(m.get("semantic_diff_json"), {}),
        confidence_score=float(m["confidence_score"]),
        confidence_label=m["confidence_label"],
        assessment_explanation=m.get("assessment_explanation") or "",
        evidence_refs=_jload(m.get("evidence_refs_json"), []),
        source_tools=_jload(m.get("source_tools_json"), []),
        baseline_obs_at=_dt(m["baseline_obs_at"]) if m.get("baseline_obs_at") else None,
        current_obs_at=_dt(m["current_obs_at"]) if m.get("current_obs_at") else None,
        baseline_collected_at=_dt(m["baseline_collected_at"]) if m.get("baseline_collected_at") else None,
        current_collected_at=_dt(m["current_collected_at"]) if m.get("current_collected_at") else None,
        change_interval_start=_dt(m["change_interval_start"]) if m.get("change_interval_start") else None,
        change_interval_end=_dt(m["change_interval_end"]) if m.get("change_interval_end") else None,
        assessment_reversible=bool(m["assessment_reversible"]),
        assessment_status=m["assessment_status"],
        detected_at=_dt(m["detected_at"]),
    )


class EvolutionRepository:
    """Thread-safe SQLAlchemy Core repository over all 15 Stage 45 `hist_*` tables."""

    def __init__(self, engine: Optional[Engine] = None) -> None:
        if engine is not None:
            had = getattr(engine, "_s45_listeners_bound", False)
            _ensure_listeners(engine)
            if not had:
                engine.dispose()
            self._engine = engine
        else:
            self._engine = _default_sync_engine()

    def sync_comparison_rules(self, rules: List[Dict[str, Any]]) -> None:
        with self._engine.begin() as conn:
            for r in rules:
                conn.execute(
                    text("""
                        INSERT INTO hist_comparison_rules (
                            rule_id, rule_name, entity_category, attribute_name, comparison_type,
                            normalizer, meaningful_rule, min_confidence, precedence_policy, rule_version, enabled
                        ) VALUES (:rid, :rname, :ecat, :aname, :ctype, :norm, :mrule, :minc, :ppol, :ver, 1)
                        ON CONFLICT(rule_id) DO UPDATE SET meaningful_rule = excluded.meaningful_rule
                    """),
                    {
                        "rid": r["rule_id"], "rname": r["rule_name"], "ecat": r["entity_category"],
                        "aname": r["attribute_name"], "ctype": r["comparison_type"], "norm": r["normalizer"],
                        "mrule": r["meaningful_rule"], "minc": r["min_confidence"],
                        "ppol": r["precedence_policy"], "ver": "45.1.0",
                    },
                )

    def save_snapshot_bundle(
        self,
        snap: SnapshotRecord,
        entities: List[SnapshotEntityEntry],
        rels: List[SnapshotRelationshipEntry],
        sources: List[SnapshotSourceStatus],
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO hist_snapshots (
                        snapshot_id, workspace_id, target_scope, collection_id, execution_id,
                        collection_started_at, collection_ended_at, created_at, source_tools_json,
                        external_providers_json, enabled_stages_json, enabled_capabilities_json,
                        collection_status, scope_definition_ref, completeness_state, is_reconstructed,
                        errors_json, missing_sources_json, unavailable_tools_json, rate_limited_providers_json,
                        disabled_stages_json, timed_out_sources_json, observation_count, entity_count,
                        relationship_count, schema_version, provenance_json, content_digest
                    ) VALUES (
                        :sid, :ws, :scope, :cid, :eid, :cs, :ce, :cr, :tools, :provs, :stages, :caps,
                        :cstat, :sref, :comp, :recon, :errs, :msrc, :unav, :rl, :dis, :tout, :oc, :ec, :rc,
                        :sver, :provj, :cdig
                    )
                    ON CONFLICT(snapshot_id) DO NOTHING
                """),
                {
                    "sid": snap.snapshot_id, "ws": snap.workspace_id, "scope": snap.target_scope,
                    "cid": snap.collection_id, "eid": snap.execution_id,
                    "cs": snap.collection_started_at, "ce": snap.collection_ended_at, "cr": snap.created_at,
                    "tools": _jdump(snap.source_tools), "provs": _jdump(snap.external_providers),
                    "stages": _jdump(snap.enabled_stages), "caps": _jdump(snap.enabled_capabilities),
                    "cstat": snap.collection_status, "sref": snap.scope_definition_ref,
                    "comp": snap.completeness_state.value, "recon": 1 if snap.is_reconstructed else 0,
                    "errs": _jdump(snap.errors), "msrc": _jdump(snap.missing_sources),
                    "unav": _jdump(snap.unavailable_tools), "rl": _jdump(snap.rate_limited_providers),
                    "dis": _jdump(snap.disabled_stages), "tout": _jdump(snap.timed_out_sources),
                    "oc": snap.observation_count, "ec": snap.entity_count, "rc": snap.relationship_count,
                    "sver": snap.schema_version, "provj": _jdump(scrub_payload_secrets(snap.provenance)),
                    "cdig": snap.content_digest,
                },
            )
            for e in entities:
                conn.execute(
                    text("""
                        INSERT OR IGNORE INTO hist_snapshot_entities (
                            se_id, snapshot_id, workspace_id, canonical_id, entity_type, canonical_value,
                            presence_state, attributes_json, content_hash, content_algorithm, content_metadata_json,
                            source_tools_json, confidence, observed_at, collected_at, obs_ref_ids_json
                        ) VALUES (
                            :seid, :sid, :ws, :cid, :et, :val, :ps, :attrs, :chash, :calg, :cmeta,
                            :stools, :conf, :oat, :cat, :orefs
                        )
                    """),
                    {
                        "seid": e.se_id, "sid": snap.snapshot_id, "ws": e.workspace_id,
                        "cid": e.canonical_id, "et": e.entity_type, "val": redact_secrets_from_text(e.canonical_value),
                        "ps": e.presence_state.value, "attrs": _jdump(scrub_payload_secrets(e.attributes)),
                        "chash": e.content_hash, "calg": e.content_algorithm,
                        "cmeta": _jdump(scrub_payload_secrets(e.content_metadata)),
                        "stools": _jdump(e.source_tools), "conf": e.confidence,
                        "oat": e.observed_at, "cat": e.collected_at, "orefs": _jdump(e.obs_ref_ids),
                    },
                )
                # Append timeline discovery/observation checkpoint non-destructively
                ev_id = f"hev_{stable_digest(f'{snap.snapshot_id}:{e.canonical_id}', 16)}"
                conn.execute(
                    text("""
                        INSERT OR IGNORE INTO hist_entity_timelines (
                            event_id, workspace_id, canonical_id, entity_type, canonical_value, event_kind,
                            snapshot_id, observed_at, collected_at, assessed_at, sources_json, summary, metadata_json
                        ) VALUES (:evid, :ws, :cid, :et, :val, :ek, :sid, :oat, :cat, :aat, :src, :sum, :meta)
                    """),
                    {
                        "evid": ev_id, "ws": e.workspace_id, "cid": e.canonical_id, "et": e.entity_type,
                        "val": redact_secrets_from_text(e.canonical_value), "ek": "snapshot_observation",
                        "sid": snap.snapshot_id, "oat": e.observed_at, "cat": e.collected_at, "aat": snap.created_at,
                        "src": _jdump(e.source_tools),
                        "sum": f"Observed in snapshot {snap.snapshot_id} ({snap.completeness_state.value}).",
                        "meta": _jdump({"presence": e.presence_state.value, "confidence": e.confidence}),
                    },
                )
            for r in rels:
                conn.execute(
                    text("""
                        INSERT OR IGNORE INTO hist_snapshot_relationships (
                            sr_id, snapshot_id, workspace_id, relationship_id, source_canonical_id,
                            source_value, target_canonical_id, target_value, relationship_type,
                            epistemic_class, confidence_score, independent_source_count, state, evidence_refs_json
                        ) VALUES (:srid, :sid, :ws, :rid, :scid, :sval, :tcid, :tval, :rtype, :epi, :conf, :isc, :st, :erefs)
                    """),
                    {
                        "srid": r.sr_id, "sid": snap.snapshot_id, "ws": r.workspace_id, "rid": r.relationship_id,
                        "scid": r.source_canonical_id, "sval": redact_secrets_from_text(r.source_value),
                        "tcid": r.target_canonical_id, "tval": redact_secrets_from_text(r.target_value),
                        "rtype": r.relationship_type, "epi": r.epistemic_class,
                        "conf": r.confidence_score, "isc": r.independent_source_count, "st": r.state,
                        "erefs": _jdump(r.evidence_refs),
                    },
                )
            for s in sources:
                conn.execute(
                    text("""
                        INSERT INTO hist_snapshot_sources (
                            ss_id, snapshot_id, source_name, source_kind, source_version, status,
                            records_count, error_message, recorded_at
                        ) VALUES (:ssid, :sid, :sname, :skind, :sver, :st, :rcnt, :err, :rat)
                    """),
                    {
                        "ssid": s.ss_id, "sid": snap.snapshot_id, "sname": s.source_name,
                        "skind": s.source_kind, "sver": s.source_version, "st": s.status,
                        "rcnt": s.records_count, "err": redact_secrets_from_text(s.error_message), "rat": s.recorded_at,
                    },
                )

    def get_snapshot_bundle(
        self,
        snapshot_id: str,
        *,
        workspace_id: str = "default",
    ) -> Optional[Tuple[SnapshotRecord, List[SnapshotEntityEntry], List[SnapshotRelationshipEntry], List[SnapshotSourceStatus]]]:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            row = conn.execute(
                text("SELECT * FROM hist_snapshots WHERE snapshot_id = :sid AND workspace_id = :ws"),
                {"sid": snapshot_id, "ws": ws},
            ).fetchone()
            if not row:
                return None
            snap = _row_to_snapshot(dict(row._mapping))
            e_rows = conn.execute(text("SELECT * FROM hist_snapshot_entities WHERE snapshot_id = :sid"), {"sid": snapshot_id}).fetchall()
            r_rows = conn.execute(text("SELECT * FROM hist_snapshot_relationships WHERE snapshot_id = :sid"), {"sid": snapshot_id}).fetchall()
            s_rows = conn.execute(text("SELECT * FROM hist_snapshot_sources WHERE snapshot_id = :sid"), {"sid": snapshot_id}).fetchall()

        ents = [
            SnapshotEntityEntry(
                se_id=m["se_id"], snapshot_id=m["snapshot_id"], workspace_id=m["workspace_id"],
                canonical_id=m["canonical_id"], entity_type=m["entity_type"], canonical_value=m["canonical_value"],
                presence_state=PresenceState(m["presence_state"]), attributes=_jload(m.get("attributes_json"), {}),
                content_hash=m.get("content_hash"), content_algorithm=m.get("content_algorithm"),
                content_metadata=_jload(m.get("content_metadata_json"), {}),
                source_tools=_jload(m.get("source_tools_json"), []), confidence=float(m["confidence"]),
                observed_at=_dt(m["observed_at"]), collected_at=_dt(m["collected_at"]),
                obs_ref_ids=_jload(m.get("obs_ref_ids_json"), []),
            )
            for m in (dict(x._mapping) for x in e_rows)
        ]
        rels = [
            SnapshotRelationshipEntry(
                sr_id=m["sr_id"], snapshot_id=m["snapshot_id"], workspace_id=m["workspace_id"],
                relationship_id=m["relationship_id"], source_canonical_id=m["source_canonical_id"],
                source_value=m["source_value"], target_canonical_id=m["target_canonical_id"],
                target_value=m["target_value"], relationship_type=m["relationship_type"],
                epistemic_class=m["epistemic_class"], confidence_score=float(m["confidence_score"]),
                independent_source_count=int(m["independent_source_count"]), state=m["state"],
                evidence_refs=_jload(m.get("evidence_refs_json"), []),
            )
            for m in (dict(x._mapping) for x in r_rows)
        ]
        srcs = [
            SnapshotSourceStatus(
                ss_id=m["ss_id"], snapshot_id=m["snapshot_id"], source_name=m["source_name"],
                source_kind=m["source_kind"], source_version=m.get("source_version"),
                status=m["status"], records_count=int(m["records_count"]),
                error_message=m.get("error_message"), recorded_at=_dt(m["recorded_at"]),
            )
            for m in (dict(x._mapping) for x in s_rows)
        ]
        return snap, ents, rels, srcs

    def list_snapshots(
        self,
        *,
        workspace_id: str = "default",
        target_scope: Optional[str] = None,
        completeness_state: Optional[str] = None,
        limit: int = 200,
    ) -> List[SnapshotRecord]:
        ws = sanitize_workspace_id(workspace_id)
        where = ["workspace_id = :ws"]
        params: Dict[str, Any] = {"ws": ws, "lim": max(1, min(limit, 500))}
        if target_scope:
            where.append("target_scope = :scope")
            params["scope"] = target_scope
        if completeness_state:
            where.append("completeness_state = :comp")
            params["comp"] = completeness_state
        with self._engine.begin() as conn:
            rows = conn.execute(
                text(f"SELECT * FROM hist_snapshots WHERE {' AND '.join(where)} ORDER BY collection_started_at DESC, created_at DESC LIMIT :lim"),
                params,
            ).fetchall()
        return [_row_to_snapshot(dict(r._mapping)) for r in rows]

    def get_prior_absence_and_miss_maps(self, workspace_id: str) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, int]]:
        ws = sanitize_workspace_id(workspace_id)
        prior_abs: Dict[str, Dict[str, Any]] = {}
        miss_counts: Dict[str, int] = {}
        with self._engine.begin() as conn:
            rows = conn.execute(
                text("SELECT canonical_id, presence_state, consecutive_missing_complete_runs, recorded_at FROM hist_presence_records WHERE workspace_id = :ws ORDER BY recorded_at ASC"),
                {"ws": ws},
            ).fetchall()
        for r in rows:
            cid, st, mcnt, rat = r[0], r[1], int(r[2] or 0), r[3]
            miss_counts[cid] = mcnt
            if st in (
                PresenceState.NOT_OBSERVED_LATEST.value,
                PresenceState.POTENTIALLY_ABSENT.value,
                PresenceState.CONFIRMED_ABSENT.value,
            ):
                prior_abs[cid] = {"presence_state": st, "recorded_at": str(rat)}
            elif st in (PresenceState.PRESENT.value, PresenceState.REAPPEARED.value, PresenceState.NEWLY_OBSERVED.value):
                # Keep prior absence record visible if needed? Wait: reappearance should ONLY trigger if LATEST state before current was absent!
                # Store separate latest vs historical absence:
                prior_abs.pop(cid, None)
        return prior_abs, miss_counts

    def save_comparison_bundle(
        self,
        comp: ComparisonResultRecord,
        changes: List[ChangeEventRecord],
        attr_deltas: List[AttributeDeltaRecord],
        graph_delta: HistoricalGraphDelta,
        presence_updates: List[Dict[str, Any]],
    ) -> None:
        now = datetime.now(timezone.utc)
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO hist_comparisons (
                        comparison_id, workspace_id, target_scope, scope_definition_ref,
                        baseline_snapshot_id, current_snapshot_id, rule_version, compatibility_status,
                        completeness_warning, missing_sources_json, total_changes, new_assets_count,
                        previously_known_count, no_longer_observed_count, potentially_absent_count,
                        confirmed_absent_count, reappeared_count, attribute_changes_count,
                        content_changes_count, relationship_changes_count, priority_counts_json,
                        summary, summary_json, compared_at
                    ) VALUES (
                        :cid, :ws, :scope, :sref, :bsid, :csid, :ver, :compat, :warn, :msrc,
                        :tchg, :ncnt, :pkcnt, :nocnt, :pacnt, :cacnt, :rcnt, :acnt, :ccnt, :relcnt,
                        :pcnts, :sum, :sumj, :cat
                    )
                    ON CONFLICT(comparison_id) DO NOTHING
                """),
                {
                    "cid": comp.comparison_id, "ws": comp.workspace_id, "scope": comp.target_scope,
                    "sref": comp.scope_definition_ref, "bsid": comp.baseline_snapshot_id,
                    "csid": comp.current_snapshot_id, "ver": comp.rule_version,
                    "compat": comp.compatibility_status, "warn": comp.completeness_warning,
                    "msrc": _jdump(comp.missing_sources), "tchg": comp.total_changes,
                    "ncnt": comp.new_assets_count, "pkcnt": comp.previously_known_count,
                    "nocnt": comp.no_longer_observed_count, "pacnt": comp.potentially_absent_count,
                    "cacnt": comp.confirmed_absent_count, "rcnt": comp.reappeared_count,
                    "acnt": comp.attribute_changes_count, "ccnt": comp.content_changes_count,
                    "relcnt": comp.relationship_changes_count, "pcnts": _jdump(comp.priority_counts),
                    "sum": redact_secrets_from_text(comp.summary), "sumj": _jdump(comp.summary_data),
                    "cat": comp.compared_at,
                },
            )
            for ch in changes:
                conn.execute(
                    text("""
                        INSERT OR IGNORE INTO hist_change_events (
                            change_id, comparison_id, workspace_id, target_scope, canonical_id, entity_type,
                            entity_value, change_family, change_type, presence_transition, priority_class,
                            priority_reason, before_value, after_value, changed_attribute, semantic_diff_json,
                            confidence_score, confidence_label, assessment_explanation, evidence_refs_json,
                            source_tools_json, baseline_obs_at, current_obs_at, baseline_collected_at,
                            current_collected_at, change_interval_start, change_interval_end,
                            assessment_reversible, assessment_status, detected_at
                        ) VALUES (
                            :chid, :cmpid, :ws, :scope, :cid, :et, :val, :fam, :ct, :pt, :pcls, :prsn,
                            :bv, :av, :cattr, :sdiff, :cs, :cl, :expl, :erefs, :stools, :bo, :co,
                            :bc, :cc, :is, :ie, :rev, :ast, :det
                        )
                    """),
                    {
                        "chid": ch.change_id, "cmpid": comp.comparison_id, "ws": ch.workspace_id,
                        "scope": ch.target_scope, "cid": ch.canonical_id, "et": ch.entity_type,
                        "val": redact_secrets_from_text(ch.entity_value), "fam": ch.change_family.value,
                        "ct": ch.change_type.value, "pt": ch.presence_transition,
                        "pcls": ch.priority_class.value, "prsn": redact_secrets_from_text(ch.priority_reason),
                        "bv": redact_secrets_from_text(ch.before_value) if ch.before_value else None,
                        "av": redact_secrets_from_text(ch.after_value) if ch.after_value else None,
                        "cattr": ch.changed_attribute, "sdiff": _jdump(scrub_payload_secrets(ch.semantic_diff)),
                        "cs": ch.confidence_score, "cl": ch.confidence_label,
                        "expl": redact_secrets_from_text(ch.assessment_explanation),
                        "erefs": _jdump(ch.evidence_refs), "stools": _jdump(ch.source_tools),
                        "bo": ch.baseline_obs_at, "co": ch.current_obs_at, "bc": ch.baseline_collected_at,
                        "cc": ch.current_collected_at, "is": ch.change_interval_start, "ie": ch.change_interval_end,
                        "rev": 1 if ch.assessment_reversible else 0, "ast": ch.assessment_status, "det": ch.detected_at,
                    },
                )
                ev_id = f"hev_{stable_digest(f'{ch.change_id}:timeline', 16)}"
                conn.execute(
                    text("""
                        INSERT OR IGNORE INTO hist_entity_timelines (
                            event_id, workspace_id, canonical_id, entity_type, canonical_value, event_kind,
                            snapshot_id, comparison_id, change_id, observed_at, collected_at, assessed_at,
                            sources_json, summary, metadata_json
                        ) VALUES (:evid, :ws, :cid, :et, :val, :ek, :sid, :cmpid, :chid, :oat, :cat, :aat, :src, :sum, :meta)
                    """),
                    {
                        "evid": ev_id, "ws": ch.workspace_id, "cid": ch.canonical_id, "et": ch.entity_type,
                        "val": redact_secrets_from_text(ch.entity_value), "ek": ch.change_type.value,
                        "sid": comp.current_snapshot_id, "cmpid": comp.comparison_id, "chid": ch.change_id,
                        "oat": ch.current_obs_at or ch.baseline_obs_at,
                        "cat": ch.current_collected_at or comp.compared_at,
                        "aat": comp.compared_at,
                        "src": _jdump(ch.source_tools),
                        "sum": redact_secrets_from_text(ch.assessment_explanation),
                        "meta": _jdump({"priority": ch.priority_class.value, "transition": ch.presence_transition}),
                    },
                )
            for d in attr_deltas:
                conn.execute(
                    text("""
                        INSERT OR IGNORE INTO hist_attribute_deltas (
                            delta_id, change_id, comparison_id, canonical_id, attribute_name,
                            comparison_mode, before_json, after_json, meaningful_difference, source_precedence_note
                        ) VALUES (:did, :chid, :cmpid, :cid, :aname, :cmode, :bj, :aj, :md, :spn)
                    """),
                    {
                        "did": d.delta_id, "chid": d.change_id, "cmpid": comp.comparison_id,
                        "cid": d.canonical_id, "aname": d.attribute_name, "cmode": d.comparison_mode,
                        "bj": _jdump(scrub_payload_secrets(d.before_value)),
                        "aj": _jdump(scrub_payload_secrets(d.after_value)),
                        "md": 1 if d.meaningful_difference else 0, "spn": d.source_precedence_note,
                    },
                )
            conn.execute(
                text("""
                    INSERT OR IGNORE INTO hist_graph_deltas (
                        gdelta_id, comparison_id, workspace_id, baseline_snapshot_id, current_snapshot_id,
                        added_nodes_json, no_longer_observed_nodes_json, reappeared_nodes_json,
                        added_edges_json, changed_edges_json, no_longer_observed_edges_json,
                        restored_edges_json, confidence_deltas_json, created_at
                    ) VALUES (:gid, :cmpid, :ws, :bsid, :csid, :an, :nn, :rn, :ae, :ce, :ne, :re, :cd, :cat)
                """),
                {
                    "gid": graph_delta.gdelta_id, "cmpid": comp.comparison_id, "ws": comp.workspace_id,
                    "bsid": comp.baseline_snapshot_id, "csid": comp.current_snapshot_id,
                    "an": _jdump(graph_delta.added_nodes), "nn": _jdump(graph_delta.no_longer_observed_nodes),
                    "rn": _jdump(graph_delta.reappeared_nodes), "ae": _jdump(graph_delta.added_edges),
                    "ce": _jdump(graph_delta.changed_edges), "ne": _jdump(graph_delta.no_longer_observed_edges),
                    "re": _jdump(graph_delta.restored_edges), "cd": _jdump(graph_delta.confidence_deltas),
                    "cat": graph_delta.created_at,
                },
            )
            for p in presence_updates:
                canon_id = p["canonical_id"]
                pid = f"hpr_{stable_digest(f'{comp.current_snapshot_id}:{canon_id}', 16)}"
                conn.execute(
                    text("""
                        INSERT INTO hist_presence_records (
                            pres_id, workspace_id, canonical_id, entity_type, canonical_value,
                            snapshot_id, presence_state, absence_evidence_notes,
                            consecutive_missing_complete_runs, observed_at, recorded_at
                        ) VALUES (:pid, :ws, :cid, :et, :val, :sid, :ps, :notes, :mcnt, :oat, :rat)
                        ON CONFLICT(snapshot_id, canonical_id) DO UPDATE SET
                            presence_state = excluded.presence_state,
                            absence_evidence_notes = excluded.absence_evidence_notes,
                            consecutive_missing_complete_runs = excluded.consecutive_missing_complete_runs,
                            recorded_at = excluded.recorded_at
                    """),
                    {
                        "pid": pid, "ws": comp.workspace_id, "cid": p["canonical_id"], "et": p["entity_type"],
                        "val": redact_secrets_from_text(p["canonical_value"]), "sid": comp.current_snapshot_id,
                        "ps": p["presence_state"], "notes": redact_secrets_from_text(p["absence_evidence_notes"]),
                        "mcnt": p["consecutive_missing_complete_runs"], "oat": p.get("observed_at"), "rat": now,
                    },
                )

    def reverse_change_assessment(self, change_id: str, *, workspace_id: str, new_status: str, actor: str, rationale: str) -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        if new_status not in ("active", "superseded", "reversed"):
            raise ValueError(f"Invalid reversible assessment status: '{new_status}'.")
        now = datetime.now(timezone.utc)
        rev_id = f"hrev_{stable_digest(f'{change_id}:{now.isoformat()}', 12)}"
        with self._engine.begin() as conn:
            row = conn.execute(
                text("SELECT assessment_status FROM hist_change_events WHERE change_id = :chid AND workspace_id = :ws"),
                {"chid": change_id, "ws": ws},
            ).fetchone()
            if not row:
                raise KeyError(f"Change event '{change_id}' not found in workspace '{ws}'.")
            prev = row[0]
            conn.execute(
                text("UPDATE hist_change_events SET assessment_status = :ns WHERE change_id = :chid AND workspace_id = :ws"),
                {"ns": new_status, "chid": change_id, "ws": ws},
            )
            conn.execute(
                text("""
                    INSERT INTO hist_comparison_reversals (rev_id, change_id, workspace_id, previous_status, new_status, actor, rationale, reversed_at)
                    VALUES (:rid, :chid, :ws, :ps, :ns, :act, :rat, :ts)
                """),
                {"rid": rev_id, "chid": change_id, "ws": ws, "ps": prev, "ns": new_status, "act": actor, "rat": redact_secrets_from_text(rationale), "ts": now},
            )
        return {"rev_id": rev_id, "change_id": change_id, "previous_status": prev, "new_status": new_status, "actor": actor, "reversible": True}

    def list_comparisons(self, workspace_id: str = "default", limit: int = 50) -> List[ComparisonResultRecord]:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            rows = conn.execute(
                text("SELECT * FROM hist_comparisons WHERE workspace_id = :ws ORDER BY compared_at DESC LIMIT :lim"),
                {"ws": ws, "lim": limit},
            ).fetchall()
        out = []
        for r in rows:
            m = dict(r._mapping)
            out.append(ComparisonResultRecord(
                comparison_id=m["comparison_id"], workspace_id=m["workspace_id"], target_scope=m["target_scope"],
                scope_definition_ref=m["scope_definition_ref"], baseline_snapshot_id=m["baseline_snapshot_id"],
                current_snapshot_id=m["current_snapshot_id"], rule_version=m["rule_version"],
                compatibility_status=m["compatibility_status"], completeness_warning=m.get("completeness_warning"),
                missing_sources=_jload(m.get("missing_sources_json"), []), total_changes=int(m["total_changes"]),
                new_assets_count=int(m["new_assets_count"]), previously_known_count=int(m["previously_known_count"]),
                no_longer_observed_count=int(m["no_longer_observed_count"]),
                potentially_absent_count=int(m["potentially_absent_count"]),
                confirmed_absent_count=int(m["confirmed_absent_count"]), reappeared_count=int(m["reappeared_count"]),
                attribute_changes_count=int(m["attribute_changes_count"]), content_changes_count=int(m["content_changes_count"]),
                relationship_changes_count=int(m["relationship_changes_count"]),
                priority_counts=_jload(m.get("priority_counts_json"), {}), summary=m["summary"],
                summary_data=_jload(m.get("summary_json"), {}), compared_at=_dt(m["compared_at"]),
            ))
        return out

    def query_changes(
        self,
        *,
        workspace_id: str = "default",
        comparison_id: Optional[str] = None,
        change_family: Optional[str] = None,
        change_type: Optional[str] = None,
        entity_type: Optional[str] = None,
        priority_class: Optional[str] = None,
        query: Optional[str] = None,
        min_confidence: Optional[float] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        where = ["workspace_id = :ws"]
        params: Dict[str, Any] = {"ws": ws, "lim": max(1, min(limit, 500)), "off": max(0, offset)}
        if comparison_id:
            where.append("comparison_id = :cmpid")
            params["cmpid"] = comparison_id
        if change_family:
            where.append("change_family = :fam")
            params["fam"] = change_family.strip().lower()
        if change_type:
            where.append("change_type = :ct")
            params["ct"] = change_type.strip().lower()
        if entity_type:
            where.append("entity_type = :et")
            params["et"] = entity_type.strip().lower()
        if priority_class:
            where.append("priority_class = :pcls")
            params["pcls"] = priority_class.strip().lower()
        if min_confidence is not None:
            where.append("confidence_score >= :mc")
            params["mc"] = float(min_confidence)
        if query:
            where.append("(LOWER(entity_value) LIKE :q OR LOWER(assessment_explanation) LIKE :q OR LOWER(canonical_id) LIKE :q)")
            params["q"] = f"%{query.strip().lower()}%"

        cond = " AND ".join(where)
        with self._engine.begin() as conn:
            total = conn.execute(text(f"SELECT COUNT(*) FROM hist_change_events WHERE {cond}"), params).scalar() or 0
            rows = conn.execute(
                text(f"SELECT * FROM hist_change_events WHERE {cond} ORDER BY detected_at DESC, change_id ASC LIMIT :lim OFFSET :off"),
                params,
            ).fetchall()
        return {"workspace_id": ws, "total": total, "limit": params["lim"], "offset": params["off"], "items": [_row_to_change(dict(r._mapping)) for r in rows]}

    def get_change_detail(self, change_id: str, *, workspace_id: str = "default") -> Optional[Dict[str, Any]]:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            row = conn.execute(text("SELECT * FROM hist_change_events WHERE change_id = :chid AND workspace_id = :ws"), {"chid": change_id, "ws": ws}).fetchone()
            if not row:
                return None
            deltas = conn.execute(text("SELECT * FROM hist_attribute_deltas WHERE change_id = :chid"), {"chid": change_id}).fetchall()
            revs = conn.execute(text("SELECT * FROM hist_comparison_reversals WHERE change_id = :chid ORDER BY reversed_at DESC"), {"chid": change_id}).fetchall()
        return {
            "change": _row_to_change(dict(row._mapping)).model_dump(mode="json"),
            "attribute_deltas": [dict(d._mapping) for d in deltas],
            "reversals": [dict(r._mapping) for r in revs],
        }

    def get_graph_delta(self, comparison_id: str, *, workspace_id: str = "default") -> Optional[Dict[str, Any]]:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            row = conn.execute(
                text("SELECT * FROM hist_graph_deltas WHERE comparison_id = :cmpid AND workspace_id = :ws"),
                {"cmpid": comparison_id, "ws": ws},
            ).fetchone()
        if not row:
            return None
        m = dict(row._mapping)
        return {
            "gdelta_id": m["gdelta_id"],
            "comparison_id": m["comparison_id"],
            "baseline_snapshot_id": m["baseline_snapshot_id"],
            "current_snapshot_id": m["current_snapshot_id"],
            "added_nodes": _jload(m.get("added_nodes_json"), []),
            "no_longer_observed_nodes": _jload(m.get("no_longer_observed_nodes_json"), []),
            "reappeared_nodes": _jload(m.get("reappeared_nodes_json"), []),
            "added_edges": _jload(m.get("added_edges_json"), []),
            "changed_edges": _jload(m.get("changed_edges_json"), []),
            "no_longer_observed_edges": _jload(m.get("no_longer_observed_edges_json"), []),
            "restored_edges": _jload(m.get("restored_edges_json"), []),
            "confidence_deltas": _jload(m.get("confidence_deltas_json"), []),
        }

    def get_entity_timeline(self, entity_identifier: str, *, workspace_id: str = "default", limit: int = 200) -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        ident = entity_identifier.strip()
        with self._engine.begin() as conn:
            rows = conn.execute(
                text("""
                    SELECT * FROM hist_entity_timelines
                    WHERE workspace_id = :ws AND (canonical_id = :id OR LOWER(canonical_value) = :low)
                    ORDER BY collected_at ASC, assessed_at ASC LIMIT :lim
                """),
                {"ws": ws, "id": ident, "low": ident.lower(), "lim": max(1, min(limit, 500))},
            ).fetchall()
            pres_rows = conn.execute(
                text("SELECT snapshot_id, presence_state, absence_evidence_notes, recorded_at FROM hist_presence_records WHERE workspace_id = :ws AND (canonical_id = :id OR LOWER(canonical_value) = :low) ORDER BY recorded_at ASC"),
                {"ws": ws, "id": ident, "low": ident.lower()},
            ).fetchall()

        events = []
        sources_seen: set[str] = set()
        obs_times: List[str] = []
        reappear_cnt = 0
        for r in rows:
            m = dict(r._mapping)
            srcs = _jload(m.get("sources_json"), [])
            sources_seen.update(srcs)
            if m.get("observed_at"):
                obs_times.append(str(m["observed_at"]))
            if "reappear" in str(m["event_kind"]):
                reappear_cnt += 1
            events.append({
                "event_id": m["event_id"],
                "event_kind": m["event_kind"],
                "snapshot_id": m.get("snapshot_id"),
                "comparison_id": m.get("comparison_id"),
                "change_id": m.get("change_id"),
                "observed_at": str(m.get("observed_at")) if m.get("observed_at") else None,
                "collected_at": str(m["collected_at"]),
                "assessed_at": str(m["assessed_at"]),
                "sources": srcs,
                "summary": m["summary"],
            })
        return {
            "workspace_id": ws,
            "entity_query": ident,
            "first_observed": min(obs_times) if obs_times else (events[0]["collected_at"] if events else None),
            "last_observed": max(obs_times) if obs_times else (events[-1]["collected_at"] if events else None),
            "observation_events_count": len(events),
            "reappearance_count": reappear_cnt,
            "sources": sorted(sources_seen),
            "presence_history": [dict(p._mapping) for p in pres_rows],
            "timeline": events,
        }

    def save_job(self, job: EvolutionJobRecord) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO hist_jobs (
                        job_id, workspace_id, job_kind, profile, status, dry_run, cancelled,
                        config_json, total_items, processed_items, changes_detected, errors_count,
                        before_snapshot_json, after_snapshot_json, started_at, completed_at
                    ) VALUES (
                        :jid, :ws, :jk, :prof, :st, :dry, :can, :cfg, :ti, :pi, :cd, :ec, :bs, :as_, :sa, :ca
                    )
                    ON CONFLICT(job_id) DO UPDATE SET
                        status = excluded.status, cancelled = excluded.cancelled, total_items = excluded.total_items,
                        processed_items = excluded.processed_items, changes_detected = excluded.changes_detected,
                        errors_count = excluded.errors_count, after_snapshot_json = excluded.after_snapshot_json,
                        completed_at = excluded.completed_at
                """),
                {
                    "jid": job.job_id, "ws": job.workspace_id, "jk": job.job_kind, "prof": job.profile,
                    "st": job.status, "dry": 1 if job.dry_run else 0, "can": 1 if job.cancelled else 0,
                    "cfg": _jdump(scrub_payload_secrets(job.config)), "ti": job.total_items,
                    "pi": job.processed_items, "cd": job.changes_detected, "ec": job.errors_count,
                    "bs": _jdump(job.before_snapshot), "as_": _jdump(job.after_snapshot),
                    "sa": job.started_at, "ca": job.completed_at,
                },
            )
            for ck in job.checkpoints:
                conn.execute(
                    text("INSERT OR IGNORE INTO hist_checkpoints (ckpt_id, job_id, batch_index, cursor_token, processed_count, updated_at) VALUES (:cid, :jid, :bi, :ct, :pc, :ts)"),
                    {"cid": ck["ckpt_id"], "jid": job.job_id, "bi": ck["batch_index"], "ct": ck.get("cursor_token"), "pc": ck["processed_count"], "ts": datetime.now(timezone.utc)},
                )
            for er in job.errors:
                conn.execute(
                    text("INSERT OR IGNORE INTO hist_errors (err_id, job_id, stage_name, error_type, error_message, recorded_at) VALUES (:eid, :jid, :sn, :et, :msg, :ts)"),
                    {"eid": er["err_id"], "jid": job.job_id, "sn": er["stage_name"], "et": er["error_type"], "msg": redact_secrets_from_text(er["error_message"]), "ts": datetime.now(timezone.utc)},
                )

    def get_job(self, job_id: str) -> Optional[EvolutionJobRecord]:
        with self._engine.begin() as conn:
            row = conn.execute(text("SELECT * FROM hist_jobs WHERE job_id = :jid"), {"jid": job_id}).fetchone()
            if not row:
                return None
            m = dict(row._mapping)
            cks = conn.execute(text("SELECT * FROM hist_checkpoints WHERE job_id = :jid"), {"jid": job_id}).fetchall()
            ers = conn.execute(text("SELECT * FROM hist_errors WHERE job_id = :jid"), {"jid": job_id}).fetchall()
        return EvolutionJobRecord(
            job_id=m["job_id"], workspace_id=m["workspace_id"], job_kind=m["job_kind"], profile=m["profile"],
            status=m["status"], dry_run=bool(m["dry_run"]), cancelled=bool(m["cancelled"]),
            config=_jload(m.get("config_json"), {}), total_items=int(m["total_items"]),
            processed_items=int(m["processed_items"]), changes_detected=int(m["changes_detected"]),
            errors_count=int(m["errors_count"]), before_snapshot=_jload(m.get("before_snapshot_json"), {}),
            after_snapshot=_jload(m.get("after_snapshot_json"), {}),
            checkpoints=[dict(c._mapping) for c in cks], errors=[dict(e._mapping) for e in ers],
            started_at=_dt(m["started_at"]), completed_at=_dt(m["completed_at"]) if m.get("completed_at") else None,
        )

    def list_jobs(self, workspace_id: str = "default", limit: int = 50) -> List[EvolutionJobRecord]:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            rows = conn.execute(text("SELECT job_id FROM hist_jobs WHERE workspace_id = :ws ORDER BY started_at DESC LIMIT :lim"), {"ws": ws, "lim": limit}).fetchall()
        return [j for j in (self.get_job(r[0]) for r in rows) if j is not None]

    def get_overview_metrics(self, workspace_id: str = "default") -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            total_snaps = conn.execute(text("SELECT COUNT(*) FROM hist_snapshots WHERE workspace_id = :ws"), {"ws": ws}).scalar() or 0
            complete_snaps = conn.execute(text("SELECT COUNT(*) FROM hist_snapshots WHERE workspace_id = :ws AND completeness_state = 'complete'"), {"ws": ws}).scalar() or 0
            partial_snaps = conn.execute(text("SELECT COUNT(*) FROM hist_snapshots WHERE workspace_id = :ws AND completeness_state IN ('partial','incomplete_source_failure','interrupted')"), {"ws": ws}).scalar() or 0
            failed_colls = conn.execute(text("SELECT COUNT(*) FROM hist_snapshots WHERE workspace_id = :ws AND completeness_state IN ('failed','cancelled')"), {"ws": ws}).scalar() or 0
            hist_ents = conn.execute(text("SELECT COUNT(DISTINCT canonical_id) FROM hist_snapshot_entities WHERE workspace_id = :ws"), {"ws": ws}).scalar() or 0
            new_obs = conn.execute(text("SELECT COUNT(*) FROM hist_change_events WHERE workspace_id = :ws AND change_type LIKE 'new_%'"), {"ws": ws}).scalar() or 0
            no_obs = conn.execute(text("SELECT COUNT(*) FROM hist_change_events WHERE workspace_id = :ws AND (change_type LIKE '%no_longer_observed%' OR change_type LIKE '%absent%')"), {"ws": ws}).scalar() or 0
            reapp = conn.execute(text("SELECT COUNT(*) FROM hist_change_events WHERE workspace_id = :ws AND (change_type LIKE '%reappeared%' OR change_type LIKE '%restored%')"), {"ws": ws}).scalar() or 0
            attr_ch = conn.execute(text("SELECT COUNT(*) FROM hist_attribute_deltas WHERE comparison_id IN (SELECT comparison_id FROM hist_comparisons WHERE workspace_id = :ws)"), {"ws": ws}).scalar() or 0
            rel_ch = conn.execute(text("SELECT COUNT(*) FROM hist_change_events WHERE workspace_id = :ws AND change_family = 'relationship'"), {"ws": ws}).scalar() or 0
            total_chg = conn.execute(text("SELECT COUNT(*) FROM hist_change_events WHERE workspace_id = :ws"), {"ws": ws}).scalar() or 0
            active_ass = conn.execute(text("SELECT COUNT(*) FROM hist_change_events WHERE workspace_id = :ws AND assessment_status = 'active'"), {"ws": ws}).scalar() or 0
            last_cmp = conn.execute(text("SELECT compared_at FROM hist_comparisons WHERE workspace_id = :ws ORDER BY compared_at DESC LIMIT 1"), {"ws": ws}).scalar()
        return {
            "workspace_id": ws,
            "total_snapshots": int(total_snaps),
            "complete_snapshots": int(complete_snaps),
            "partial_snapshots": int(partial_snaps),
            "failed_collections": int(failed_colls),
            "historical_entities": int(hist_ents),
            "new_observations": int(new_obs),
            "no_longer_observed_assets": int(no_obs),
            "reappeared_assets": int(reapp),
            "attribute_changes": int(attr_ch),
            "relationship_changes": int(rel_ch),
            "total_changes": int(total_chg),
            "open_assessments": int(active_ass),
            "last_comparison_at": str(last_cmp) if last_cmp else None,
        }
