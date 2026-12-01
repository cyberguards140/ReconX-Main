"""
ReconX Stage 44 — SQLite FK-Safe Persistence, Search & History Repository Across 14 `corr_*` Tables.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import event, text
from sqlalchemy.engine import Engine

from reconx.core.correlation.models import (
    ConfidenceCategory,
    ConflictEvidenceItem,
    ConflictResolutionRecord,
    ConflictResolutionState,
    ConflictSeverityClass,
    CorrelationCheckpointRecord,
    CorrelationConflictRecord,
    CorrelationErrorRecord,
    CorrelationJobRecord,
    CorrelationRelationshipType,
    CorrelationRuleDefinition,
    EpistemicClass,
    HistoricalEventType,
    HistoricalStateRecord,
    RelationshipAssessmentRecord,
    RelationshipDirection,
    RelationshipEvidenceItem,
    RelationshipRecord,
    RelationshipState,
)
from reconx.core.correlation.security import (
    redact_secrets_from_text,
    sanitize_workspace_id,
    scrub_payload_secrets,
    stable_hash_hex,
)


def _ensure_listeners(engine: Engine) -> None:
    if getattr(engine, "_s44_listeners_bound", False):
        return
    engine._s44_listeners_bound = True  # type: ignore[attr-defined]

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


def _row_to_relationship(m: Dict[str, Any]) -> RelationshipRecord:
    return RelationshipRecord(
        relationship_id=m["relationship_id"],
        workspace_id=m["workspace_id"],
        target_scope=m["target_scope"],
        source_canonical_id=m["source_canonical_id"],
        source_entity_type=m["source_entity_type"],
        source_value=m["source_value"],
        target_canonical_id=m["target_canonical_id"],
        target_entity_type=m["target_entity_type"],
        target_value=m["target_value"],
        relationship_type=CorrelationRelationshipType(m["relationship_type"]),
        direction=RelationshipDirection(m["direction"]),
        context_key=m["context_key"],
        epistemic_class=EpistemicClass(m["epistemic_class"]),
        confidence_score=float(m["confidence_score"]),
        confidence_label=ConfidenceCategory(m["confidence_label"]),
        relationship_state=RelationshipState(m["relationship_state"]),
        historical_status=HistoricalEventType(m["historical_status"]),
        independent_source_count=int(m["independent_source_count"]),
        observation_count=int(m["observation_count"]),
        evidence_count=int(m["evidence_count"]),
        has_conflicts=bool(m["has_conflicts"]),
        ownership_implied=bool(m["ownership_implied"]),
        is_tool_ecosystem=bool(m["is_tool_ecosystem"]),
        rule_id=m["rule_id"],
        rule_version=m["rule_version"],
        source_tools=_jload(m.get("source_tools_json"), []),
        explanation=m.get("explanation") or "",
        confidence_breakdown=_jload(m.get("confidence_breakdown_json"), {}),
        attributes=_jload(m.get("attributes_json"), {}),
        contradictions=_jload(m.get("contradictions_json"), []),
        first_observed_at=_dt(m["first_observed_at"]),
        last_observed_at=_dt(m["last_observed_at"]),
        assessed_at=_dt(m["assessed_at"]),
        expires_at=_dt(m["expires_at"]) if m.get("expires_at") else None,
    )


class CorrelationRepository:
    """Thread-safe SQLAlchemy Core repository across all 14 Stage 44 `corr_*` tables."""

    def __init__(self, engine: Optional[Engine] = None) -> None:
        if engine is not None:
            had_listeners = getattr(engine, "_s44_listeners_bound", False)
            _ensure_listeners(engine)
            if not had_listeners:
                engine.dispose()
            self._engine = engine
        else:
            self._engine = _default_sync_engine()

    # ------------------------------------------------------------------
    # Rule Registry Persistence
    # ------------------------------------------------------------------
    def sync_rules(self, rules: List[CorrelationRuleDefinition]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._engine.begin() as conn:
            for r in rules:
                existing = conn.execute(
                    text("SELECT enabled FROM corr_rules WHERE rule_id = :rid"),
                    {"rid": r.rule_id},
                ).fetchone()
                if existing is not None:
                    r.enabled = bool(existing[0])
                conn.execute(
                    text("""
                        INSERT INTO corr_rules (
                            rule_id, name, description, category, relationship_type,
                            source_types_json, target_types_json, required_fields_json, optional_fields_json,
                            rule_version, enabled, execution_cost, base_confidence, time_window_days,
                            supported_sources_json, updated_at
                        ) VALUES (
                            :rid, :name, :desc, :cat, :rtype, :stypes, :ttypes, :reqf, :optf,
                            :ver, :en, :cost, :base, :tw, :ssrc, :upd
                        )
                        ON CONFLICT(rule_id) DO UPDATE SET
                            name = excluded.name,
                            description = excluded.description,
                            category = excluded.category,
                            relationship_type = excluded.relationship_type,
                            source_types_json = excluded.source_types_json,
                            target_types_json = excluded.target_types_json,
                            required_fields_json = excluded.required_fields_json,
                            optional_fields_json = excluded.optional_fields_json,
                            rule_version = excluded.rule_version,
                            execution_cost = excluded.execution_cost,
                            base_confidence = excluded.base_confidence,
                            time_window_days = excluded.time_window_days,
                            supported_sources_json = excluded.supported_sources_json,
                            updated_at = excluded.updated_at
                    """),
                    {
                        "rid": r.rule_id,
                        "name": r.name,
                        "desc": r.description,
                        "cat": r.category.value,
                        "rtype": r.relationship_type.value,
                        "stypes": _jdump(r.source_types),
                        "ttypes": _jdump(r.target_types),
                        "reqf": _jdump(r.required_fields),
                        "optf": _jdump(r.optional_fields),
                        "ver": r.rule_version,
                        "en": 1 if r.enabled else 0,
                        "cost": r.execution_cost,
                        "base": r.base_confidence,
                        "tw": r.time_window_days,
                        "ssrc": _jdump(r.supported_sources),
                        "upd": now,
                    },
                )
                v_id = f"rv_{stable_hash_hex(f'{r.rule_id}:{r.rule_version}', 12)}"
                conn.execute(
                    text("""
                        INSERT INTO corr_rule_versions (version_rec_id, rule_id, rule_version, definition_json, fixture_json, recorded_at)
                        VALUES (:vid, :rid, :ver, :defj, :fixj, :ts)
                        ON CONFLICT(rule_id, rule_version) DO UPDATE SET definition_json = excluded.definition_json
                    """),
                    {
                        "vid": v_id,
                        "rid": r.rule_id,
                        "ver": r.rule_version,
                        "defj": _jdump(r.model_dump(mode="json")),
                        "fixj": _jdump(r.test_fixtures),
                        "ts": now,
                    },
                )

    def set_rule_enabled_db(self, rule_id: str, enabled: bool) -> bool:
        with self._engine.begin() as conn:
            res = conn.execute(
                text("UPDATE corr_rules SET enabled = :en, updated_at = :upd WHERE rule_id = :rid"),
                {"en": 1 if enabled else 0, "upd": datetime.now(timezone.utc).isoformat(), "rid": rule_id},
            )
            return res.rowcount > 0

    def upsert_source_lineage(self, catalog: Dict[str, Dict[str, Any]]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._engine.begin() as conn:
            for sid, info in catalog.items():
                conn.execute(
                    text("""
                        INSERT INTO corr_source_independence (
                            source_id, source_type, upstream_origin, lineage_chain_json,
                            reliability_weight, is_aggregator, notes, updated_at
                        ) VALUES (:sid, :stype, :orig, :chain, :rel, :agg, :notes, :upd)
                        ON CONFLICT(source_id) DO UPDATE SET
                            upstream_origin = excluded.upstream_origin,
                            reliability_weight = excluded.reliability_weight,
                            is_aggregator = excluded.is_aggregator,
                            updated_at = excluded.updated_at
                    """),
                    {
                        "sid": sid,
                        "stype": "aggregator" if info.get("is_aggregator") else "direct_tool",
                        "orig": info["upstream_origin"],
                        "chain": _jdump([sid, info["upstream_origin"]]),
                        "rel": float(info.get("reliability", 0.8)),
                        "agg": 1 if info.get("is_aggregator") else 0,
                        "notes": "Known source lineage mapping for independence scoring",
                        "upd": now,
                    },
                )

    # ------------------------------------------------------------------
    # Relationships, Evidence, Assessments & Historical Transitions
    # ------------------------------------------------------------------
    def list_relationships_map(self, workspace_id: str) -> Dict[str, RelationshipRecord]:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            rows = conn.execute(
                text("SELECT * FROM corr_relationships WHERE workspace_id = :ws"),
                {"ws": ws},
            ).fetchall()
        return {r._mapping["relationship_id"]: _row_to_relationship(dict(r._mapping)) for r in rows}

    def list_evidence_map(self, workspace_id: str) -> Dict[str, List[RelationshipEvidenceItem]]:
        ws = sanitize_workspace_id(workspace_id)
        out: Dict[str, List[RelationshipEvidenceItem]] = {}
        with self._engine.begin() as conn:
            rows = conn.execute(
                text("SELECT * FROM corr_relationship_evidence WHERE workspace_id = :ws"),
                {"ws": ws},
            ).fetchall()
        for r in rows:
            m = dict(r._mapping)
            item = RelationshipEvidenceItem(
                rel_ev_id=m["rel_ev_id"],
                relationship_id=m["relationship_id"],
                workspace_id=m["workspace_id"],
                obs_id=m["obs_id"],
                source_stage=m["source_stage"],
                source_tool=m["source_tool"],
                source_provider=m.get("source_provider"),
                upstream_origin=m["upstream_origin"],
                directness=EpistemicClass(m["directness"]),
                reliability=float(m["reliability"]),
                evidence_ref=m.get("evidence_ref"),
                evidence_sha256=m.get("evidence_sha256"),
                summary=m.get("summary") or "",
                payload_redacted=_jload(m.get("payload_redacted_json"), {}),
                observed_at=_dt(m["observed_at"]),
                recorded_at=_dt(m["recorded_at"]),
            )
            out.setdefault(item.relationship_id, []).append(item)
        return out

    def save_relationship_bundle(
        self,
        *,
        relationship: RelationshipRecord,
        evidence_items: List[RelationshipEvidenceItem],
        assessment: RelationshipAssessmentRecord,
        history_event: Optional[HistoricalStateRecord] = None,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO corr_relationships (
                        relationship_id, workspace_id, target_scope, source_canonical_id,
                        source_entity_type, source_value, target_canonical_id, target_entity_type,
                        target_value, relationship_type, direction, context_key, epistemic_class,
                        confidence_score, confidence_label, relationship_state, historical_status,
                        independent_source_count, observation_count, evidence_count, has_conflicts,
                        ownership_implied, is_tool_ecosystem, rule_id, rule_version,
                        source_tools_json, explanation, confidence_breakdown_json, attributes_json,
                        contradictions_json, first_observed_at, last_observed_at, assessed_at, expires_at
                    ) VALUES (
                        :rid, :ws, :scope, :scid, :stype, :sval, :tcid, :ttype, :tval,
                        :rtype, :dir, :ctx, :epi, :cscore, :clabel, :rstate, :hstat,
                        :iscnt, :ocnt, :ecnt, :hconf, :own, :tooleco, :rule_id, :rver,
                        :stools, :expl, :cbreak, :attrs, :contr, :first_obs, :last_obs, :assessed, :exp
                    )
                    ON CONFLICT(relationship_id) DO UPDATE SET
                        epistemic_class = excluded.epistemic_class,
                        confidence_score = excluded.confidence_score,
                        confidence_label = excluded.confidence_label,
                        relationship_state = excluded.relationship_state,
                        historical_status = excluded.historical_status,
                        independent_source_count = excluded.independent_source_count,
                        observation_count = excluded.observation_count,
                        evidence_count = excluded.evidence_count,
                        has_conflicts = excluded.has_conflicts,
                        source_tools_json = excluded.source_tools_json,
                        explanation = excluded.explanation,
                        confidence_breakdown_json = excluded.confidence_breakdown_json,
                        attributes_json = excluded.attributes_json,
                        contradictions_json = excluded.contradictions_json,
                        last_observed_at = excluded.last_observed_at,
                        assessed_at = excluded.assessed_at
                """),
                {
                    "rid": relationship.relationship_id,
                    "ws": relationship.workspace_id,
                    "scope": relationship.target_scope,
                    "scid": relationship.source_canonical_id,
                    "stype": relationship.source_entity_type,
                    "sval": redact_secrets_from_text(relationship.source_value),
                    "tcid": relationship.target_canonical_id,
                    "ttype": relationship.target_entity_type,
                    "tval": redact_secrets_from_text(relationship.target_value),
                    "rtype": relationship.relationship_type.value,
                    "dir": relationship.direction.value,
                    "ctx": relationship.context_key,
                    "epi": relationship.epistemic_class.value,
                    "cscore": relationship.confidence_score,
                    "clabel": relationship.confidence_label.value,
                    "rstate": relationship.relationship_state.value,
                    "hstat": relationship.historical_status.value,
                    "iscnt": relationship.independent_source_count,
                    "ocnt": relationship.observation_count,
                    "ecnt": relationship.evidence_count,
                    "hconf": 1 if relationship.has_conflicts else 0,
                    "own": 1 if relationship.ownership_implied else 0,
                    "tooleco": 1 if relationship.is_tool_ecosystem else 0,
                    "rule_id": relationship.rule_id,
                    "rver": relationship.rule_version,
                    "stools": _jdump(relationship.source_tools),
                    "expl": redact_secrets_from_text(relationship.explanation),
                    "cbreak": _jdump(relationship.confidence_breakdown),
                    "attrs": _jdump(scrub_payload_secrets(relationship.attributes)),
                    "contr": _jdump(scrub_payload_secrets(relationship.contradictions)),
                    "first_obs": relationship.first_observed_at,
                    "last_obs": relationship.last_observed_at,
                    "assessed": relationship.assessed_at,
                    "exp": relationship.expires_at,
                },
            )
            for ev in evidence_items:
                conn.execute(
                    text("""
                        INSERT INTO corr_relationship_evidence (
                            rel_ev_id, relationship_id, workspace_id, obs_id, source_stage,
                            source_tool, source_provider, upstream_origin, directness, reliability,
                            evidence_ref, evidence_sha256, summary, payload_redacted_json, observed_at, recorded_at
                        ) VALUES (
                            :eid, :rid, :ws, :oid, :stage, :tool, :prov, :orig, :dir, :rel,
                            :eref, :esha, :sum, :pay, :o_at, :r_at
                        )
                        ON CONFLICT(relationship_id, obs_id) DO NOTHING
                    """),
                    {
                        "eid": ev.rel_ev_id,
                        "rid": relationship.relationship_id,
                        "ws": relationship.workspace_id,
                        "oid": ev.obs_id,
                        "stage": ev.source_stage,
                        "tool": ev.source_tool,
                        "prov": ev.source_provider,
                        "orig": ev.upstream_origin,
                        "dir": ev.directness.value,
                        "rel": ev.reliability,
                        "eref": redact_secrets_from_text(ev.evidence_ref),
                        "esha": ev.evidence_sha256,
                        "sum": redact_secrets_from_text(ev.summary),
                        "pay": _jdump(scrub_payload_secrets(ev.payload_redacted)),
                        "o_at": ev.observed_at,
                        "r_at": ev.recorded_at,
                    },
                )
            conn.execute(
                text("""
                    INSERT INTO corr_relationship_assessments (
                        assessment_id, relationship_id, workspace_id, rule_id, rule_version,
                        epistemic_class, confidence_score, confidence_label,
                        independent_source_count, breakdown_json, explanation, assessed_at
                    ) VALUES (:aid, :rid, :ws, :rule, :rver, :epi, :cscore, :clabel, :iscnt, :br, :expl, :ts)
                """),
                {
                    "aid": assessment.assessment_id,
                    "rid": assessment.relationship_id,
                    "ws": assessment.workspace_id,
                    "rule": assessment.rule_id,
                    "rver": assessment.rule_version,
                    "epi": assessment.epistemic_class.value,
                    "cscore": assessment.confidence_score,
                    "clabel": assessment.confidence_label.value,
                    "iscnt": assessment.independent_source_count,
                    "br": _jdump(assessment.breakdown),
                    "expl": redact_secrets_from_text(assessment.explanation),
                    "ts": assessment.assessed_at,
                },
            )
            if history_event:
                self._insert_history_tx(conn, history_event)

    def save_historical_events(self, events: List[HistoricalStateRecord]) -> None:
        if not events:
            return
        with self._engine.begin() as conn:
            for h in events:
                self._insert_history_tx(conn, h)

    @staticmethod
    def _insert_history_tx(conn: Any, h: HistoricalStateRecord) -> None:
        conn.execute(
            text("""
                INSERT INTO corr_historical_states (
                    history_id, workspace_id, relationship_id, event_type,
                    previous_state, new_state, previous_confidence, new_confidence,
                    reason, job_id, recorded_at
                ) VALUES (:hid, :ws, :rid, :ev, :pst, :nst, :pc, :nc, :rsn, :jid, :ts)
            """),
            {
                "hid": h.history_id,
                "ws": h.workspace_id,
                "rid": h.relationship_id,
                "ev": h.event_type.value,
                "pst": h.previous_state,
                "nst": h.new_state,
                "pc": h.previous_confidence,
                "nc": h.new_confidence,
                "rsn": redact_secrets_from_text(h.reason),
                "jid": h.job_id,
                "ts": h.recorded_at,
            },
        )

    def get_relationship_detail(self, relationship_id: str, *, workspace_id: str = "default") -> Optional[Dict[str, Any]]:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            row = conn.execute(
                text("SELECT * FROM corr_relationships WHERE relationship_id = :rid AND workspace_id = :ws"),
                {"rid": relationship_id, "ws": ws},
            ).fetchone()
            if not row:
                return None
            rel = _row_to_relationship(dict(row._mapping))
            ev_rows = conn.execute(
                text("SELECT * FROM corr_relationship_evidence WHERE relationship_id = :rid ORDER BY observed_at DESC"),
                {"rid": relationship_id},
            ).fetchall()
            ass_rows = conn.execute(
                text("SELECT * FROM corr_relationship_assessments WHERE relationship_id = :rid ORDER BY assessed_at DESC LIMIT 20"),
                {"rid": relationship_id},
            ).fetchall()
            hist_rows = conn.execute(
                text("SELECT * FROM corr_historical_states WHERE relationship_id = :rid ORDER BY recorded_at DESC LIMIT 50"),
                {"rid": relationship_id},
            ).fetchall()
            conf_rows = conn.execute(
                text("SELECT * FROM corr_conflicts WHERE workspace_id = :ws AND (relationship_id = :rid OR affected_entities_json LIKE :sval)"),
                {"ws": ws, "rid": relationship_id, "sval": f"%{rel.source_value}%"},
            ).fetchall()
        return {
            "relationship": rel.model_dump(mode="json"),
            "evidence": [dict(r._mapping) for r in ev_rows],
            "assessments": [dict(r._mapping) for r in ass_rows],
            "history": [dict(r._mapping) for r in hist_rows],
            "related_conflicts": [dict(r._mapping) for r in conf_rows],
        }

    # ------------------------------------------------------------------
    # Conflicts & Reversible Resolution
    # ------------------------------------------------------------------
    def save_conflicts(self, conflicts: List[CorrelationConflictRecord], ev_items: List[ConflictEvidenceItem]) -> None:
        if not conflicts:
            return
        with self._engine.begin() as conn:
            for c in conflicts:
                existing = conn.execute(
                    text("SELECT resolution_state FROM corr_conflicts WHERE conflict_id = :cid"),
                    {"cid": c.conflict_id},
                ).fetchone()
                # Preserve operator resolution if already decided
                res_state = existing[0] if existing and existing[0] != ConflictResolutionState.OPEN.value else c.resolution_state.value
                conn.execute(
                    text("""
                        INSERT INTO corr_conflicts (
                            conflict_id, workspace_id, target_scope, relationship_id, conflict_kind,
                            conflicting_field, affected_entities_json, observations_json, sources_json,
                            timestamps_json, potential_explanations_json, confidence_impact,
                            severity_class, resolution_state, created_at, updated_at
                        ) VALUES (
                            :cid, :ws, :scope, :rid, :ckind, :cfield, :aff, :obs, :src,
                            :ts, :expl, :cimp, :sev, :rstate, :cat, :uat
                        )
                        ON CONFLICT(conflict_id) DO UPDATE SET
                            observations_json = excluded.observations_json,
                            sources_json = excluded.sources_json,
                            timestamps_json = excluded.timestamps_json,
                            potential_explanations_json = excluded.potential_explanations_json,
                            resolution_state = :rstate,
                            updated_at = excluded.updated_at
                    """),
                    {
                        "cid": c.conflict_id,
                        "ws": c.workspace_id,
                        "scope": c.target_scope,
                        "rid": c.relationship_id,
                        "ckind": c.conflict_kind,
                        "cfield": c.conflicting_field,
                        "aff": _jdump(c.affected_entities),
                        "obs": _jdump(scrub_payload_secrets(c.observations)),
                        "src": _jdump(c.sources),
                        "ts": _jdump(c.timestamps),
                        "expl": _jdump(c.potential_explanations),
                        "cimp": c.confidence_impact,
                        "sev": c.severity_class.value,
                        "rstate": res_state,
                        "cat": c.created_at,
                        "uat": c.updated_at,
                    },
                )
            for item in ev_items:
                conn.execute(
                    text("""
                        INSERT OR IGNORE INTO corr_conflict_evidence (
                            ce_id, conflict_id, obs_id, source_name, observed_value, reliability, observed_at
                        ) VALUES (:ceid, :cid, :oid, :sname, :val, :rel, :oat)
                    """),
                    {
                        "ceid": item.ce_id,
                        "cid": item.conflict_id,
                        "oid": item.obs_id,
                        "sname": item.source_name,
                        "val": redact_secrets_from_text(item.observed_value),
                        "rel": item.reliability,
                        "oat": item.observed_at,
                    },
                )

    def resolve_conflict(
        self,
        conflict_id: str,
        *,
        workspace_id: str = "default",
        new_state: ConflictResolutionState | str,
        actor: str = "operator",
        rationale: str = "Reviewed by operator",
    ) -> ConflictResolutionRecord:
        ws = sanitize_workspace_id(workspace_id)
        ns = new_state if isinstance(new_state, ConflictResolutionState) else ConflictResolutionState(str(new_state).strip().lower())
        with self._engine.begin() as conn:
            row = conn.execute(
                text("SELECT resolution_state, observations_json FROM corr_conflicts WHERE conflict_id = :cid AND workspace_id = :ws"),
                {"cid": conflict_id, "ws": ws},
            ).fetchone()
            if not row:
                raise KeyError(f"Conflict '{conflict_id}' not found in workspace '{ws}'.")
            prev = ConflictResolutionState(row[0])
            rec = ConflictResolutionRecord(
                conflict_id=conflict_id,
                workspace_id=ws,
                previous_state=prev,
                new_state=ns,
                actor=actor,
                rationale=redact_secrets_from_text(rationale),
                rollback_payload={"previous_state": prev.value},
            )
            conn.execute(
                text("UPDATE corr_conflicts SET resolution_state = :nst, updated_at = :ts WHERE conflict_id = :cid AND workspace_id = :ws"),
                {"nst": ns.value, "ts": rec.resolved_at, "cid": conflict_id, "ws": ws},
            )
            conn.execute(
                text("""
                    INSERT INTO corr_conflict_resolutions (
                        resolution_id, conflict_id, workspace_id, previous_state, new_state,
                        actor, rationale, reversible, rollback_payload_json, resolved_at
                    ) VALUES (:rid, :cid, :ws, :pst, :nst, :act, :rat, 1, :rb, :ts)
                """),
                {
                    "rid": rec.resolution_id,
                    "cid": conflict_id,
                    "ws": ws,
                    "pst": prev.value,
                    "nst": ns.value,
                    "act": actor,
                    "rat": rec.rationale,
                    "rb": _jdump(rec.rollback_payload),
                    "ts": rec.resolved_at,
                },
            )
        return rec

    def list_conflicts(
        self,
        *,
        workspace_id: str = "default",
        resolution_state: Optional[str] = None,
        conflict_kind: Optional[str] = None,
        limit: int = 200,
    ) -> List[CorrelationConflictRecord]:
        ws = sanitize_workspace_id(workspace_id)
        sql = "SELECT * FROM corr_conflicts WHERE workspace_id = :ws"
        params: Dict[str, Any] = {"ws": ws, "lim": max(1, min(limit, 500))}
        if resolution_state:
            sql += " AND resolution_state = :rst"
            params["rst"] = resolution_state
        if conflict_kind:
            sql += " AND conflict_kind = :ck"
            params["ck"] = conflict_kind
        sql += " ORDER BY updated_at DESC LIMIT :lim"
        with self._engine.begin() as conn:
            rows = conn.execute(text(sql), params).fetchall()
        out: List[CorrelationConflictRecord] = []
        for r in rows:
            m = dict(r._mapping)
            out.append(
                CorrelationConflictRecord(
                    conflict_id=m["conflict_id"],
                    workspace_id=m["workspace_id"],
                    target_scope=m["target_scope"],
                    relationship_id=m.get("relationship_id"),
                    conflict_kind=m["conflict_kind"],
                    conflicting_field=m["conflicting_field"],
                    affected_entities=_jload(m.get("affected_entities_json"), []),
                    observations=_jload(m.get("observations_json"), []),
                    sources=_jload(m.get("sources_json"), []),
                    timestamps=_jload(m.get("timestamps_json"), []),
                    potential_explanations=_jload(m.get("potential_explanations_json"), []),
                    confidence_impact=float(m["confidence_impact"]),
                    severity_class=ConflictSeverityClass(m["severity_class"]),
                    resolution_state=ConflictResolutionState(m["resolution_state"]),
                    created_at=_dt(m["created_at"]),
                    updated_at=_dt(m["updated_at"]),
                )
            )
        return out

    # ------------------------------------------------------------------
    # Search, Snapshots, Jobs & Overview
    # ------------------------------------------------------------------
    def search_relationships(
        self,
        *,
        workspace_id: str = "default",
        query: Optional[str] = None,
        relationship_type: Optional[str] = None,
        epistemic_class: Optional[str] = None,
        entity_type: Optional[str] = None,
        source_tool: Optional[str] = None,
        min_confidence: Optional[float] = None,
        max_confidence: Optional[float] = None,
        min_independent_sources: Optional[int] = None,
        has_conflicts: Optional[bool] = None,
        include_tool_ecosystem: bool = True,
        since_days: Optional[int] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        where = ["workspace_id = :ws"]
        params: Dict[str, Any] = {"ws": ws, "lim": max(1, min(limit, 500)), "off": max(0, offset)}
        if not include_tool_ecosystem:
            where.append("is_tool_ecosystem = 0")
        if relationship_type:
            where.append("relationship_type = :rtype")
            params["rtype"] = relationship_type.strip().lower()
        if epistemic_class:
            where.append("epistemic_class = :epi")
            params["epi"] = epistemic_class.strip().lower()
        if entity_type:
            where.append("(source_entity_type = :etype OR target_entity_type = :etype)")
            params["etype"] = entity_type.strip().lower()
        if source_tool:
            where.append("source_tools_json LIKE :stool")
            params["stool"] = f"%{source_tool.strip()}%"
        if min_confidence is not None:
            where.append("confidence_score >= :minc")
            params["minc"] = float(min_confidence)
        if max_confidence is not None:
            where.append("confidence_score <= :maxc")
            params["maxc"] = float(max_confidence)
        if min_independent_sources is not None:
            where.append("independent_source_count >= :minsrc")
            params["minsrc"] = int(min_independent_sources)
        if has_conflicts is not None:
            where.append("has_conflicts = :hc")
            params["hc"] = 1 if has_conflicts else 0
        if since_days is not None:
            cutoff = (datetime.now(timezone.utc) - timedelta(days=int(since_days))).isoformat()
            where.append("last_observed_at >= :cut")
            params["cut"] = cutoff
        if query:
            q_pat = f"%{query.strip().lower()}%"
            where.append(
                "(LOWER(source_value) LIKE :q OR LOWER(target_value) LIKE :q OR LOWER(relationship_type) LIKE :q "
                "OR LOWER(explanation) LIKE :q OR LOWER(source_canonical_id) LIKE :q OR LOWER(target_canonical_id) LIKE :q)"
            )
            params["q"] = q_pat

        cond = " AND ".join(where)
        with self._engine.begin() as conn:
            total = conn.execute(text(f"SELECT COUNT(*) FROM corr_relationships WHERE {cond}"), params).scalar() or 0
            rows = conn.execute(
                text(f"SELECT * FROM corr_relationships WHERE {cond} ORDER BY confidence_score DESC, last_observed_at DESC LIMIT :lim OFFSET :off"),
                params,
            ).fetchall()
        items = [_row_to_relationship(dict(r._mapping)) for r in rows]
        return {"workspace_id": ws, "total": total, "limit": params["lim"], "offset": params["off"], "items": items}

    def save_graph_snapshot(self, workspace_id: str, target_scope: str, relationships: List[RelationshipRecord]) -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        now = datetime.now(timezone.utc)
        snap_id = f"csnap_{stable_hash_hex(f'{ws}:{now.isoformat()}', 12)}"
        nodes: set[str] = set()
        rel_counts: Dict[str, int] = {}
        edge_digest: Dict[str, Dict[str, Any]] = {}
        for r in relationships:
            nodes.add(r.source_canonical_id)
            nodes.add(r.target_canonical_id)
            rt = r.relationship_type.value
            rel_counts[rt] = rel_counts.get(rt, 0) + 1
            edge_digest[r.relationship_id] = {
                "source": r.source_value,
                "target": r.target_value,
                "type": rt,
                "state": r.relationship_state.value,
                "confidence": r.confidence_score,
                "epistemic": r.epistemic_class.value,
            }
        summary = f"Snapshot {snap_id}: {len(nodes)} nodes, {len(relationships)} relationships."
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO corr_graph_snapshots (
                        snapshot_id, workspace_id, target_scope, node_count, edge_count,
                        relationship_counts_json, edge_digest_json, summary, created_at
                    ) VALUES (:sid, :ws, :scope, :nc, :ec, :rc, :ed, :sum, :ts)
                """),
                {
                    "sid": snap_id,
                    "ws": ws,
                    "scope": target_scope,
                    "nc": len(nodes),
                    "ec": len(relationships),
                    "rc": _jdump(rel_counts),
                    "ed": _jdump(edge_digest),
                    "sum": summary,
                    "ts": now,
                },
            )
        return {
            "snapshot_id": snap_id,
            "workspace_id": ws,
            "target_scope": target_scope,
            "node_count": len(nodes),
            "edge_count": len(relationships),
            "relationship_counts": rel_counts,
            "edge_digest": edge_digest,
            "summary": summary,
            "created_at": now.isoformat(),
        }

    def list_snapshots(self, workspace_id: str = "default", limit: int = 20) -> List[Dict[str, Any]]:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            rows = conn.execute(
                text("SELECT * FROM corr_graph_snapshots WHERE workspace_id = :ws ORDER BY created_at DESC LIMIT :lim"),
                {"ws": ws, "lim": limit},
            ).fetchall()
        out = []
        for r in rows:
            m = dict(r._mapping)
            out.append({
                "snapshot_id": m["snapshot_id"],
                "workspace_id": m["workspace_id"],
                "target_scope": m["target_scope"],
                "node_count": m["node_count"],
                "edge_count": m["edge_count"],
                "relationship_counts": _jload(m.get("relationship_counts_json"), {}),
                "edge_digest": _jload(m.get("edge_digest_json"), {}),
                "summary": m["summary"],
                "created_at": str(m["created_at"]),
            })
        return out

    def save_job(self, job: CorrelationJobRecord) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO corr_jobs (
                        job_id, workspace_id, profile, trigger_mode, target_scope, status,
                        dry_run, cancelled, config_json, total_inputs, evaluated_rules,
                        relationships_created, relationships_updated, conflicts_detected,
                        errors_count, before_snapshot_json, after_snapshot_json, started_at, completed_at
                    ) VALUES (
                        :jid, :ws, :prof, :trig, :scope, :st, :dry, :can, :cfg,
                        :tinp, :erules, :rcr, :rup, :cdet, :errcnt, :bsnap, :asnap, :sat, :cat
                    )
                    ON CONFLICT(job_id) DO UPDATE SET
                        status = excluded.status,
                        cancelled = excluded.cancelled,
                        total_inputs = excluded.total_inputs,
                        evaluated_rules = excluded.evaluated_rules,
                        relationships_created = excluded.relationships_created,
                        relationships_updated = excluded.relationships_updated,
                        conflicts_detected = excluded.conflicts_detected,
                        errors_count = excluded.errors_count,
                        after_snapshot_json = excluded.after_snapshot_json,
                        completed_at = excluded.completed_at
                """),
                {
                    "jid": job.job_id,
                    "ws": job.workspace_id,
                    "prof": job.profile,
                    "trig": job.trigger_mode,
                    "scope": job.target_scope,
                    "st": job.status,
                    "dry": 1 if job.dry_run else 0,
                    "can": 1 if job.cancelled else 0,
                    "cfg": _jdump(scrub_payload_secrets(job.config)),
                    "tinp": job.total_inputs,
                    "erules": job.evaluated_rules,
                    "rcr": job.relationships_created,
                    "rup": job.relationships_updated,
                    "cdet": job.conflicts_detected,
                    "errcnt": job.errors_count,
                    "bsnap": _jdump(job.before_snapshot),
                    "asnap": _jdump(job.after_snapshot),
                    "sat": job.started_at,
                    "cat": job.completed_at,
                },
            )
            for ck in job.checkpoints:
                conn.execute(
                    text("""
                        INSERT OR IGNORE INTO corr_checkpoints (ckpt_id, job_id, rule_id, batch_index, cursor_token, processed_count, updated_at)
                        VALUES (:cid, :jid, :rid, :bi, :cur, :pc, :ts)
                    """),
                    {
                        "cid": ck.ckpt_id,
                        "jid": job.job_id,
                        "rid": ck.rule_id,
                        "bi": ck.batch_index,
                        "cur": ck.cursor_token,
                        "pc": ck.processed_count,
                        "ts": ck.updated_at,
                    },
                )
            for er in job.errors:
                conn.execute(
                    text("""
                        INSERT OR IGNORE INTO corr_errors (err_id, job_id, rule_id, stage_name, error_type, error_message, recorded_at)
                        VALUES (:eid, :jid, :rid, :st, :et, :msg, :ts)
                    """),
                    {
                        "eid": er.err_id,
                        "jid": job.job_id,
                        "rid": er.rule_id,
                        "st": er.stage_name,
                        "et": er.error_type,
                        "msg": redact_secrets_from_text(er.error_message),
                        "ts": er.recorded_at,
                    },
                )

    def get_job(self, job_id: str) -> Optional[CorrelationJobRecord]:
        with self._engine.begin() as conn:
            row = conn.execute(text("SELECT * FROM corr_jobs WHERE job_id = :jid"), {"jid": job_id}).fetchone()
            if not row:
                return None
            m = dict(row._mapping)
            cks = conn.execute(text("SELECT * FROM corr_checkpoints WHERE job_id = :jid"), {"jid": job_id}).fetchall()
            ers = conn.execute(text("SELECT * FROM corr_errors WHERE job_id = :jid"), {"jid": job_id}).fetchall()
        return CorrelationJobRecord(
            job_id=m["job_id"],
            workspace_id=m["workspace_id"],
            profile=m["profile"],
            trigger_mode=m["trigger_mode"],
            target_scope=m["target_scope"],
            status=m["status"],
            dry_run=bool(m["dry_run"]),
            cancelled=bool(m["cancelled"]),
            config=_jload(m.get("config_json"), {}),
            total_inputs=int(m["total_inputs"]),
            evaluated_rules=int(m["evaluated_rules"]),
            relationships_created=int(m["relationships_created"]),
            relationships_updated=int(m["relationships_updated"]),
            conflicts_detected=int(m["conflicts_detected"]),
            errors_count=int(m["errors_count"]),
            before_snapshot=_jload(m.get("before_snapshot_json"), {}),
            after_snapshot=_jload(m.get("after_snapshot_json"), {}),
            checkpoints=[CorrelationCheckpointRecord(**{**dict(c._mapping), "updated_at": _dt(dict(c._mapping)["updated_at"])}) for c in cks],
            errors=[CorrelationErrorRecord(**{**dict(e._mapping), "recorded_at": _dt(dict(e._mapping)["recorded_at"])}) for e in ers],
            started_at=_dt(m["started_at"]),
            completed_at=_dt(m["completed_at"]) if m.get("completed_at") else None,
        )

    def list_jobs(self, workspace_id: str = "default", limit: int = 50) -> List[CorrelationJobRecord]:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            rows = conn.execute(
                text("SELECT job_id FROM corr_jobs WHERE workspace_id = :ws ORDER BY started_at DESC LIMIT :lim"),
                {"ws": ws, "lim": limit},
            ).fetchall()
        return [j for j in (self.get_job(r[0]) for r in rows) if j is not None]

    def list_historical_events(
        self,
        *,
        workspace_id: str = "default",
        relationship_id: Optional[str] = None,
        event_type: Optional[str] = None,
        limit: int = 200,
    ) -> List[HistoricalStateRecord]:
        ws = sanitize_workspace_id(workspace_id)
        where = ["workspace_id = :ws"]
        params: Dict[str, Any] = {"ws": ws, "lim": limit}
        if relationship_id:
            where.append("relationship_id = :rid")
            params["rid"] = relationship_id
        if event_type:
            where.append("event_type = :ev")
            params["ev"] = event_type
        with self._engine.begin() as conn:
            rows = conn.execute(
                text(f"SELECT * FROM corr_historical_states WHERE {' AND '.join(where)} ORDER BY recorded_at DESC LIMIT :lim"),
                params,
            ).fetchall()
        return [
            HistoricalStateRecord(
                history_id=r._mapping["history_id"],
                workspace_id=r._mapping["workspace_id"],
                relationship_id=r._mapping["relationship_id"],
                event_type=HistoricalEventType(r._mapping["event_type"]),
                previous_state=r._mapping["previous_state"],
                new_state=r._mapping["new_state"],
                previous_confidence=r._mapping["previous_confidence"],
                new_confidence=float(r._mapping["new_confidence"]),
                reason=r._mapping["reason"],
                job_id=r._mapping["job_id"],
                recorded_at=_dt(r._mapping["recorded_at"]),
            )
            for r in rows
        ]

    def get_overview_metrics(self, workspace_id: str = "default") -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        recent_cutoff = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
        with self._engine.begin() as conn:
            has_dedup = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='dedup_canonical_entities'")).fetchone()
            canon_cnt = (
                conn.execute(text("SELECT COUNT(*) FROM dedup_canonical_entities WHERE workspace_id = :ws AND status='active'"), {"ws": ws}).scalar()
                if has_dedup
                else 0
            ) or 0
            total_rels = conn.execute(text("SELECT COUNT(*) FROM corr_relationships WHERE workspace_id = :ws"), {"ws": ws}).scalar() or 0
            direct_rels = conn.execute(text("SELECT COUNT(*) FROM corr_relationships WHERE workspace_id = :ws AND epistemic_class='directly_observed'"), {"ws": ws}).scalar() or 0
            inferred_rels = conn.execute(text("SELECT COUNT(*) FROM corr_relationships WHERE workspace_id = :ws AND epistemic_class IN ('inferred','probable','hypothetical')"), {"ws": ws}).scalar() or 0
            corroborated = conn.execute(text("SELECT COUNT(*) FROM corr_relationships WHERE workspace_id = :ws AND independent_source_count >= 2"), {"ws": ws}).scalar() or 0
            conflicting_rels = conn.execute(text("SELECT COUNT(*) FROM corr_relationships WHERE workspace_id = :ws AND has_conflicts = 1"), {"ws": ws}).scalar() or 0
            unresolved_rels = conn.execute(text("SELECT COUNT(*) FROM corr_relationships WHERE workspace_id = :ws AND (relationship_state IN ('provisional','conflicting','not_observed_latest') OR epistemic_class='unverified')"), {"ws": ws}).scalar() or 0
            recent_rels = conn.execute(text("SELECT COUNT(*) FROM corr_relationships WHERE workspace_id = :ws AND assessed_at >= :cut"), {"ws": ws, "cut": recent_cutoff}).scalar() or 0
            rules_enabled = conn.execute(text("SELECT COUNT(*) FROM corr_rules WHERE enabled = 1")).scalar() or 0
            open_conflicts = conn.execute(text("SELECT COUNT(*) FROM corr_conflicts WHERE workspace_id = :ws AND resolution_state = 'open'"), {"ws": ws}).scalar() or 0
            failed_jobs = conn.execute(text("SELECT COUNT(*) FROM corr_jobs WHERE workspace_id = :ws AND (status = 'failed' OR errors_count > 0)"), {"ws": ws}).scalar() or 0
            last_job = conn.execute(text("SELECT completed_at FROM corr_jobs WHERE workspace_id = :ws AND status='completed' ORDER BY completed_at DESC LIMIT 1"), {"ws": ws}).scalar()

        return {
            "workspace_id": ws,
            "canonical_entities": int(canon_cnt),
            "total_relationships": int(total_rels),
            "directly_observed": int(direct_rels),
            "inferred": int(inferred_rels),
            "corroborated": int(corroborated),
            "conflicting_relationships": int(conflicting_rels),
            "unresolved_relationships": int(unresolved_rels),
            "recently_updated": int(recent_rels),
            "rules_enabled": int(rules_enabled),
            "open_conflicts": int(open_conflicts),
            "jobs_failed": int(failed_jobs),
            "last_successful_correlation": str(last_job) if last_job else None,
        }
