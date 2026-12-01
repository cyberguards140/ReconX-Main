"""
ReconX Stage 43 — SQLite FK-Safe Persistence & Search Repository Across 15 `dedup_*` Tables.
Reuses host engine cleanly and auto-enforces `PRAGMA foreign_keys=ON`.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine

from reconx.core.deduplication.models import (
    AgreementState,
    AssociationHistoryRecord,
    AssociationState,
    CanonicalEntityRecord,
    CanonicalRuleSpec,
    DecisionType,
    DedupDecisionRecord,
    DedupEntityType,
    DuplicateCandidateRecord,
    EntityAssociationRecord,
    EntityDetailBundle,
    GraphReconcileReference,
    IdentityAliasRecord,
    IdentityConflictRecord,
    MatchCategory,
    MatchEvaluationRecord,
    MatchStrategy,
    NormalizationStatus,
    NormalizedRepresentation,
    RawObservationRecord,
    ReconciliationCheckpointRecord,
    ReconciliationErrorRecord,
    ReconciliationJobRecord,
)
from reconx.core.deduplication.security import sanitize_workspace_id, scrub_payload_secrets


def _default_sync_engine() -> Engine:
    from reconx.core.database.session import sync_engine
    _ensure_fk_listener(sync_engine)
    return sync_engine


def _ensure_fk_listener(engine: Engine) -> None:
    if getattr(engine, "_s43_listeners_bound", False):
        return
    engine._s43_listeners_bound = True  # type: ignore[attr-defined]

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _conn_record):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    @event.listens_for(engine, "before_cursor_execute", retval=True)
    def _iso_datetimes(conn, cursor, statement, parameters, context, executemany):
        if isinstance(parameters, dict):
            parameters = {
                k: (v.isoformat() if isinstance(v, datetime) else v)
                for k, v in parameters.items()
            }
        elif isinstance(parameters, tuple):
            parameters = tuple(v.isoformat() if isinstance(v, datetime) else v for v in parameters)
        return statement, parameters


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


class DedupRepository:
    """Thread-safe SQLAlchemy Core repository over all 15 Stage 43 `dedup_*` tables."""

    def __init__(self, engine: Optional[Engine] = None) -> None:
        if engine is not None:
            self._engine = engine
            _ensure_fk_listener(engine)
        else:
            self._engine = _default_sync_engine()
        self._ensure_schema_exists()

    def _ensure_schema_exists(self) -> None:
        """Create any missing Stage 43 tables cleanly if instantiated on an isolated in-test engine."""
        with self._engine.begin() as conn:
            has_ce = conn.execute(
                text("SELECT name FROM sqlite_master WHERE type='table' AND name='dedup_canonical_entities'")
            ).fetchone()
            if has_ce:
                return
            from sqlalchemy import MetaData
            from migrations.versions.p400_34_stage43_universal_dedup_identity import (
                upgrade as _u34,
            )
            # Fall back to lightweight DDL matching p400_34 directly on isolated DBs
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS dedup_normalization_rules (
                    rule_id VARCHAR(128) PRIMARY KEY, entity_type VARCHAR(64) NOT NULL,
                    normalizer_version VARCHAR(32) NOT NULL, case_policy VARCHAR(32) NOT NULL DEFAULT 'lowercase',
                    defaults_policy VARCHAR(64) NOT NULL DEFAULT 'preserve_unknown',
                    distinguishing_fields_json TEXT NOT NULL DEFAULT '[]', optional_fields_json TEXT NOT NULL DEFAULT '[]',
                    ambiguity_rules_json TEXT NOT NULL DEFAULT '[]', active BOOLEAN NOT NULL DEFAULT 1,
                    updated_at DATETIME NOT NULL
                )"""))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS dedup_canonical_entities (
                    canonical_id VARCHAR(256) PRIMARY KEY, workspace_id VARCHAR(64) NOT NULL,
                    target_scope VARCHAR(256) NOT NULL DEFAULT 'default', entity_type VARCHAR(64) NOT NULL,
                    canonical_key VARCHAR(512) NOT NULL, canonical_value VARCHAR(2048) NOT NULL,
                    display_value VARCHAR(2048) NOT NULL, normalized_attributes_json TEXT NOT NULL DEFAULT '{}',
                    identity_confidence FLOAT NOT NULL DEFAULT 1.0, distinct_source_count INTEGER NOT NULL DEFAULT 1,
                    observation_count INTEGER NOT NULL DEFAULT 1, evidence_count INTEGER NOT NULL DEFAULT 0,
                    agreement_state VARCHAR(32) NOT NULL DEFAULT 'single_source', has_conflicts BOOLEAN NOT NULL DEFAULT 0,
                    normalizer_version VARCHAR(32) NOT NULL DEFAULT '43.1.0', status VARCHAR(32) NOT NULL DEFAULT 'active',
                    survivor_of_id VARCHAR(256), first_observed_at DATETIME NOT NULL,
                    last_observed_at DATETIME NOT NULL, updated_at DATETIME NOT NULL,
                    UNIQUE (workspace_id, entity_type, canonical_key)
                )"""))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS dedup_raw_observations (
                    raw_obs_id VARCHAR(64) PRIMARY KEY, workspace_id VARCHAR(64) NOT NULL,
                    target_scope VARCHAR(256) NOT NULL DEFAULT 'default', source_stage VARCHAR(64) NOT NULL,
                    source_tool VARCHAR(64) NOT NULL, source_provider VARCHAR(64),
                    source_record_id VARCHAR(256), entity_type VARCHAR(64) NOT NULL,
                    raw_value TEXT NOT NULL, raw_payload_json TEXT NOT NULL DEFAULT '{}',
                    evidence_ref VARCHAR(512), evidence_sha256 VARCHAR(64),
                    original_confidence FLOAT NOT NULL DEFAULT 0.8, is_immutable BOOLEAN NOT NULL DEFAULT 1,
                    collected_at DATETIME NOT NULL, observed_at DATETIME NOT NULL, ingested_at DATETIME NOT NULL
                )"""))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS dedup_normalized_identities (
                    norm_id VARCHAR(64) PRIMARY KEY,
                    raw_obs_id VARCHAR(64) NOT NULL REFERENCES dedup_raw_observations(raw_obs_id) ON DELETE CASCADE,
                    entity_type VARCHAR(64) NOT NULL, original_value TEXT NOT NULL, normalized_value TEXT NOT NULL,
                    canonical_key VARCHAR(512) NOT NULL, comparison_key VARCHAR(512) NOT NULL,
                    content_hash VARCHAR(64), normalizer_version VARCHAR(32) NOT NULL,
                    norm_status VARCHAR(32) NOT NULL, norm_confidence FLOAT NOT NULL DEFAULT 1.0,
                    error_reason TEXT, distinguishing_attrs_json TEXT NOT NULL DEFAULT '{}',
                    normalized_at DATETIME NOT NULL
                )"""))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS dedup_identity_aliases (
                    alias_id VARCHAR(64) PRIMARY KEY,
                    canonical_id VARCHAR(256) NOT NULL REFERENCES dedup_canonical_entities(canonical_id) ON DELETE CASCADE,
                    workspace_id VARCHAR(64) NOT NULL, entity_type VARCHAR(64) NOT NULL,
                    alias_key VARCHAR(512) NOT NULL, alias_value VARCHAR(2048) NOT NULL,
                    alias_kind VARCHAR(64) NOT NULL DEFAULT 'variant', is_active BOOLEAN NOT NULL DEFAULT 1,
                    created_at DATETIME NOT NULL, UNIQUE (workspace_id, canonical_id, alias_key)
                )"""))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS dedup_entity_associations (
                    assoc_id VARCHAR(64) PRIMARY KEY, workspace_id VARCHAR(64) NOT NULL,
                    raw_obs_id VARCHAR(64) NOT NULL REFERENCES dedup_raw_observations(raw_obs_id) ON DELETE CASCADE,
                    canonical_id VARCHAR(256) REFERENCES dedup_canonical_entities(canonical_id) ON DELETE CASCADE,
                    association_state VARCHAR(32) NOT NULL, match_category VARCHAR(32) NOT NULL,
                    confidence_score FLOAT NOT NULL DEFAULT 1.0, decision_id VARCHAR(64),
                    is_current BOOLEAN NOT NULL DEFAULT 1, created_at DATETIME NOT NULL, updated_at DATETIME NOT NULL
                )"""))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS dedup_association_history (
                    hist_id VARCHAR(64) PRIMARY KEY, workspace_id VARCHAR(64) NOT NULL,
                    assoc_id VARCHAR(64) NOT NULL, raw_obs_id VARCHAR(64) NOT NULL,
                    from_canonical_id VARCHAR(256), to_canonical_id VARCHAR(256),
                    action VARCHAR(64) NOT NULL, actor VARCHAR(64) NOT NULL DEFAULT 'system',
                    reason TEXT NOT NULL, reversible_payload_json TEXT NOT NULL DEFAULT '{}',
                    recorded_at DATETIME NOT NULL
                )"""))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS dedup_duplicate_candidates (
                    cand_id VARCHAR(64) PRIMARY KEY, workspace_id VARCHAR(64) NOT NULL,
                    entity_type VARCHAR(64) NOT NULL,
                    left_canonical_id VARCHAR(256) NOT NULL REFERENCES dedup_canonical_entities(canonical_id) ON DELETE CASCADE,
                    right_canonical_id VARCHAR(256) NOT NULL REFERENCES dedup_canonical_entities(canonical_id) ON DELETE CASCADE,
                    match_category VARCHAR(32) NOT NULL, confidence_score FLOAT NOT NULL,
                    matching_fields_json TEXT NOT NULL DEFAULT '[]', differing_fields_json TEXT NOT NULL DEFAULT '[]',
                    evidence_summary_json TEXT NOT NULL DEFAULT '{}', recommended_action VARCHAR(64) NOT NULL,
                    explanation TEXT NOT NULL, review_status VARCHAR(32) NOT NULL DEFAULT 'pending',
                    reviewed_by VARCHAR(64), reviewed_at DATETIME, created_at DATETIME NOT NULL
                )"""))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS dedup_match_evaluations (
                    eval_id VARCHAR(64) PRIMARY KEY, workspace_id VARCHAR(64) NOT NULL,
                    raw_obs_id VARCHAR(64) NOT NULL REFERENCES dedup_raw_observations(raw_obs_id) ON DELETE CASCADE,
                    candidate_canonical_id VARCHAR(256), match_strategy VARCHAR(32) NOT NULL,
                    match_category VARCHAR(32) NOT NULL, compared_fields_json TEXT NOT NULL DEFAULT '[]',
                    matching_fields_json TEXT NOT NULL DEFAULT '[]', differing_fields_json TEXT NOT NULL DEFAULT '[]',
                    missing_fields_json TEXT NOT NULL DEFAULT '[]', rules_applied_json TEXT NOT NULL DEFAULT '[]',
                    normalizer_version VARCHAR(32) NOT NULL, confidence_score FLOAT NOT NULL,
                    reason TEXT NOT NULL, evaluated_at DATETIME NOT NULL
                )"""))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS dedup_decisions (
                    decision_id VARCHAR(64) PRIMARY KEY, workspace_id VARCHAR(64) NOT NULL,
                    raw_obs_id VARCHAR(64), canonical_id VARCHAR(256), decision_type VARCHAR(64) NOT NULL,
                    match_category VARCHAR(32) NOT NULL, confidence_score FLOAT NOT NULL,
                    reason TEXT NOT NULL, confirmation_required BOOLEAN NOT NULL DEFAULT 0,
                    confirmed_by VARCHAR(64), reversible BOOLEAN NOT NULL DEFAULT 1,
                    rollback_payload_json TEXT NOT NULL DEFAULT '{}', decided_at DATETIME NOT NULL
                )"""))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS dedup_identity_conflicts (
                    conflict_id VARCHAR(64) PRIMARY KEY, workspace_id VARCHAR(64) NOT NULL,
                    entity_type VARCHAR(64) NOT NULL, canonical_id VARCHAR(256),
                    raw_obs_id_a VARCHAR(64) NOT NULL, raw_obs_id_b VARCHAR(64) NOT NULL,
                    conflicting_field VARCHAR(128) NOT NULL, value_a TEXT NOT NULL, value_b TEXT NOT NULL,
                    source_a VARCHAR(64) NOT NULL, source_b VARCHAR(64) NOT NULL,
                    resolution_status VARCHAR(32) NOT NULL DEFAULT 'open', explanation TEXT NOT NULL,
                    detected_at DATETIME NOT NULL
                )"""))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS dedup_reconciliation_jobs (
                    job_id VARCHAR(64) PRIMARY KEY, workspace_id VARCHAR(64) NOT NULL,
                    profile VARCHAR(64) NOT NULL, status VARCHAR(32) NOT NULL,
                    dry_run BOOLEAN NOT NULL DEFAULT 0, config_json TEXT NOT NULL DEFAULT '{}',
                    total_scanned INTEGER NOT NULL DEFAULT 0, exact_merged INTEGER NOT NULL DEFAULT 0,
                    structured_merged INTEGER NOT NULL DEFAULT 0, candidates_created INTEGER NOT NULL DEFAULT 0,
                    conflicts_flagged INTEGER NOT NULL DEFAULT 0, failed_normalizations INTEGER NOT NULL DEFAULT 0,
                    errors_count INTEGER NOT NULL DEFAULT 0, before_snapshot_json TEXT NOT NULL DEFAULT '{}',
                    after_snapshot_json TEXT NOT NULL DEFAULT '{}', cancelled BOOLEAN NOT NULL DEFAULT 0,
                    started_at DATETIME NOT NULL, completed_at DATETIME
                )"""))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS dedup_reconciliation_checkpoints (
                    ckpt_id VARCHAR(64) PRIMARY KEY,
                    job_id VARCHAR(64) NOT NULL REFERENCES dedup_reconciliation_jobs(job_id) ON DELETE CASCADE,
                    source_stage VARCHAR(64) NOT NULL, batch_index INTEGER NOT NULL DEFAULT 0,
                    last_cursor VARCHAR(256), processed_count INTEGER NOT NULL DEFAULT 0,
                    updated_at DATETIME NOT NULL
                )"""))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS dedup_reconciliation_errors (
                    err_id VARCHAR(64) PRIMARY KEY,
                    job_id VARCHAR(64) NOT NULL REFERENCES dedup_reconciliation_jobs(job_id) ON DELETE CASCADE,
                    raw_obs_id VARCHAR(64), source_stage VARCHAR(64) NOT NULL,
                    error_type VARCHAR(64) NOT NULL, error_message TEXT NOT NULL,
                    recorded_at DATETIME NOT NULL
                )"""))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS dedup_graph_references (
                    ref_id VARCHAR(64) PRIMARY KEY, workspace_id VARCHAR(64) NOT NULL,
                    canonical_id VARCHAR(256) NOT NULL REFERENCES dedup_canonical_entities(canonical_id) ON DELETE CASCADE,
                    graph_node_id VARCHAR(256) NOT NULL, source_canonical_id VARCHAR(256) NOT NULL,
                    target_canonical_id VARCHAR(256) NOT NULL, relationship_type VARCHAR(64) NOT NULL,
                    direction VARCHAR(32) NOT NULL DEFAULT 'DIRECTED',
                    context_key VARCHAR(256) NOT NULL DEFAULT 'default',
                    evidence_refs_json TEXT NOT NULL DEFAULT '[]', last_reconciled_at DATETIME NOT NULL,
                    UNIQUE (workspace_id, source_canonical_id, target_canonical_id, relationship_type, direction, context_key)
                )"""))

    def sync_rules(self, rules: List[CanonicalRuleSpec]) -> None:
        now = datetime.now(timezone.utc)
        with self._engine.begin() as conn:
            for r in rules:
                conn.execute(
                    text("""
                        INSERT INTO dedup_normalization_rules
                        (rule_id, entity_type, normalizer_version, case_policy, defaults_policy,
                         distinguishing_fields_json, optional_fields_json, ambiguity_rules_json, active, updated_at)
                        VALUES (:id, :et, :ver, :cp, :dp, :df, :of, :ar, 1, :ts)
                        ON CONFLICT(rule_id) DO UPDATE SET
                            normalizer_version=excluded.normalizer_version,
                            case_policy=excluded.case_policy,
                            defaults_policy=excluded.defaults_policy,
                            distinguishing_fields_json=excluded.distinguishing_fields_json,
                            optional_fields_json=excluded.optional_fields_json,
                            ambiguity_rules_json=excluded.ambiguity_rules_json,
                            updated_at=excluded.updated_at
                    """),
                    {
                        "id": r.rule_id,
                        "et": r.entity_type.value,
                        "ver": r.normalizer_version,
                        "cp": r.case_policy,
                        "dp": r.defaults_policy,
                        "df": _jdump(r.distinguishing_fields),
                        "of": _jdump(r.optional_fields),
                        "ar": _jdump(r.ambiguity_rules),
                        "ts": now,
                    },
                )

    def save_raw_observation(self, obs: RawObservationRecord) -> None:
        """Append immutable raw observation (never updates existing source evidence)."""
        safe_payload = scrub_payload_secrets(obs.raw_payload)
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT OR IGNORE INTO dedup_raw_observations
                    (raw_obs_id, workspace_id, target_scope, source_stage, source_tool,
                     source_provider, source_record_id, entity_type, raw_value, raw_payload_json,
                     evidence_ref, evidence_sha256, original_confidence, is_immutable,
                     collected_at, observed_at, ingested_at)
                    VALUES (:id, :ws, :ts, :st, :tl, :pr, :srid, :et, :rv, :rp, :er, :es, :oc, 1, :ca, :oa, :ia)
                """),
                {
                    "id": obs.raw_obs_id,
                    "ws": sanitize_workspace_id(obs.workspace_id),
                    "ts": obs.target_scope,
                    "st": obs.source_stage,
                    "tl": obs.source_tool,
                    "pr": obs.source_provider,
                    "srid": obs.source_record_id,
                    "et": obs.entity_type.value,
                    "rv": obs.raw_value,
                    "rp": _jdump(safe_payload),
                    "er": obs.evidence_ref,
                    "es": obs.evidence_sha256,
                    "oc": obs.original_confidence,
                    "ca": obs.collected_at,
                    "oa": obs.observed_at,
                    "ia": obs.ingested_at,
                },
            )

    def save_normalized_identity(self, norm: NormalizedRepresentation) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT OR REPLACE INTO dedup_normalized_identities
                    (norm_id, raw_obs_id, entity_type, original_value, normalized_value,
                     canonical_key, comparison_key, content_hash, normalizer_version,
                     norm_status, norm_confidence, error_reason, distinguishing_attrs_json, normalized_at)
                    VALUES (:id, :oid, :et, :ov, :nv, :ck, :cmpk, :ch, :ver, :st, :cf, :er, :da, :na)
                """),
                {
                    "id": norm.norm_id,
                    "oid": norm.raw_obs_id,
                    "et": norm.entity_type.value,
                    "ov": norm.original_value,
                    "nv": norm.normalized_value,
                    "ck": norm.canonical_key,
                    "cmpk": norm.comparison_key,
                    "ch": norm.content_hash,
                    "ver": norm.normalizer_version,
                    "st": norm.norm_status.value,
                    "cf": norm.norm_confidence,
                    "er": norm.error_reason,
                    "da": _jdump(norm.distinguishing_attrs),
                    "na": norm.normalized_at,
                },
            )

    def upsert_canonical_entity(self, ent: CanonicalEntityRecord) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO dedup_canonical_entities
                    (canonical_id, workspace_id, target_scope, entity_type, canonical_key,
                     canonical_value, display_value, normalized_attributes_json,
                     identity_confidence, distinct_source_count, observation_count, evidence_count,
                     agreement_state, has_conflicts, normalizer_version, status, survivor_of_id,
                     first_observed_at, last_observed_at, updated_at)
                    VALUES (:id, :ws, :ts, :et, :ck, :cv, :dv, :na, :ic, :dsc, :oc, :ec, :ag, :hc, :nv, :st, :sv, :fo, :lo, :ua)
                    ON CONFLICT(canonical_id) DO UPDATE SET
                        normalized_attributes_json=excluded.normalized_attributes_json,
                        identity_confidence=excluded.identity_confidence,
                        distinct_source_count=excluded.distinct_source_count,
                        observation_count=excluded.observation_count,
                        evidence_count=excluded.evidence_count,
                        agreement_state=excluded.agreement_state,
                        has_conflicts=excluded.has_conflicts,
                        status=excluded.status,
                        survivor_of_id=excluded.survivor_of_id,
                        first_observed_at=excluded.first_observed_at,
                        last_observed_at=excluded.last_observed_at,
                        updated_at=excluded.updated_at
                """),
                {
                    "id": ent.canonical_id,
                    "ws": sanitize_workspace_id(ent.workspace_id),
                    "ts": ent.target_scope,
                    "et": ent.entity_type.value,
                    "ck": ent.canonical_key,
                    "cv": ent.canonical_value,
                    "dv": ent.display_value,
                    "na": _jdump(ent.normalized_attributes),
                    "ic": ent.identity_confidence,
                    "dsc": ent.distinct_source_count,
                    "oc": ent.observation_count,
                    "ec": ent.evidence_count,
                    "ag": ent.agreement_state.value,
                    "hc": 1 if ent.has_conflicts else 0,
                    "nv": ent.normalizer_version,
                    "st": ent.status,
                    "sv": ent.survivor_of_id,
                    "fo": ent.first_observed_at,
                    "lo": ent.last_observed_at,
                    "ua": ent.updated_at,
                },
            )

    def add_alias(self, alias: IdentityAliasRecord) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT OR IGNORE INTO dedup_identity_aliases
                    (alias_id, canonical_id, workspace_id, entity_type, alias_key, alias_value, alias_kind, is_active, created_at)
                    VALUES (:id, :cid, :ws, :et, :ak, :av, :kind, :act, :ca)
                """),
                {
                    "id": alias.alias_id,
                    "cid": alias.canonical_id,
                    "ws": sanitize_workspace_id(alias.workspace_id),
                    "et": alias.entity_type.value,
                    "ak": alias.alias_key,
                    "av": alias.alias_value,
                    "kind": alias.alias_kind,
                    "act": 1 if alias.is_active else 0,
                    "ca": alias.created_at,
                },
            )

    def save_association_and_history(
        self,
        assoc: EntityAssociationRecord,
        hist: AssociationHistoryRecord,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text("UPDATE dedup_entity_associations SET is_current = 0, updated_at = :ts WHERE raw_obs_id = :oid AND is_current = 1"),
                {"oid": assoc.raw_obs_id, "ts": datetime.now(timezone.utc)},
            )
            conn.execute(
                text("""
                    INSERT INTO dedup_entity_associations
                    (assoc_id, workspace_id, raw_obs_id, canonical_id, association_state,
                     match_category, confidence_score, decision_id, is_current, created_at, updated_at)
                    VALUES (:id, :ws, :oid, :cid, :st, :mc, :cf, :did, 1, :ca, :ua)
                """),
                {
                    "id": assoc.assoc_id,
                    "ws": sanitize_workspace_id(assoc.workspace_id),
                    "oid": assoc.raw_obs_id,
                    "cid": assoc.canonical_id,
                    "st": assoc.association_state.value,
                    "mc": assoc.match_category.value,
                    "cf": assoc.confidence_score,
                    "did": assoc.decision_id,
                    "ca": assoc.created_at,
                    "ua": assoc.updated_at,
                },
            )
            conn.execute(
                text("""
                    INSERT INTO dedup_association_history
                    (hist_id, workspace_id, assoc_id, raw_obs_id, from_canonical_id, to_canonical_id,
                     action, actor, reason, reversible_payload_json, recorded_at)
                    VALUES (:id, :ws, :aid, :oid, :fc, :tc, :act, :actor, :rs, :rp, :ts)
                """),
                {
                    "id": hist.hist_id,
                    "ws": sanitize_workspace_id(hist.workspace_id),
                    "aid": hist.assoc_id,
                    "oid": hist.raw_obs_id,
                    "fc": hist.from_canonical_id,
                    "tc": hist.to_canonical_id,
                    "act": hist.action,
                    "actor": hist.actor,
                    "rs": hist.reason,
                    "rp": _jdump(hist.reversible_payload),
                    "ts": hist.recorded_at,
                },
            )

    def save_evaluation_and_decision(
        self,
        ev: MatchEvaluationRecord,
        dec: DedupDecisionRecord,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO dedup_match_evaluations
                    (eval_id, workspace_id, raw_obs_id, candidate_canonical_id, match_strategy, match_category,
                     compared_fields_json, matching_fields_json, differing_fields_json, missing_fields_json,
                     rules_applied_json, normalizer_version, confidence_score, reason, evaluated_at)
                    VALUES (:id, :ws, :oid, :cid, :ms, :mc, :cf, :mf, :df, :msf, :ra, :nv, :cs, :rs, :ea)
                """),
                {
                    "id": ev.eval_id,
                    "ws": sanitize_workspace_id(ev.workspace_id),
                    "oid": ev.raw_obs_id,
                    "cid": ev.candidate_canonical_id,
                    "ms": ev.match_strategy.value,
                    "mc": ev.match_category.value,
                    "cf": _jdump(ev.compared_fields),
                    "mf": _jdump(ev.matching_fields),
                    "df": _jdump(ev.differing_fields),
                    "msf": _jdump(ev.missing_fields),
                    "ra": _jdump(ev.rules_applied),
                    "nv": ev.normalizer_version,
                    "cs": ev.confidence_score,
                    "rs": ev.reason,
                    "ea": ev.evaluated_at,
                },
            )
            conn.execute(
                text("""
                    INSERT INTO dedup_decisions
                    (decision_id, workspace_id, raw_obs_id, canonical_id, decision_type, match_category,
                     confidence_score, reason, confirmation_required, confirmed_by, reversible, rollback_payload_json, decided_at)
                    VALUES (:id, :ws, :oid, :cid, :dt, :mc, :cs, :rs, :cr, :cb, :rv, :rp, :da)
                """),
                {
                    "id": dec.decision_id,
                    "ws": sanitize_workspace_id(dec.workspace_id),
                    "oid": dec.raw_obs_id,
                    "cid": dec.canonical_id,
                    "dt": dec.decision_type.value,
                    "mc": dec.match_category.value,
                    "cs": dec.confidence_score,
                    "rs": dec.reason,
                    "cr": 1 if dec.confirmation_required else 0,
                    "cb": dec.confirmed_by,
                    "rv": 1 if dec.reversible else 0,
                    "rp": _jdump(dec.rollback_payload),
                    "da": dec.decided_at,
                },
            )

    def save_candidate(self, cand: DuplicateCandidateRecord) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT OR IGNORE INTO dedup_duplicate_candidates
                    (cand_id, workspace_id, entity_type, left_canonical_id, right_canonical_id,
                     match_category, confidence_score, matching_fields_json, differing_fields_json,
                     evidence_summary_json, recommended_action, explanation, review_status,
                     reviewed_by, reviewed_at, created_at)
                    VALUES (:id, :ws, :et, :lc, :rc, :mc, :cs, :mf, :df, :es, :ra, :ex, :rs, :rb, :ra_at, :ca)
                """),
                {
                    "id": cand.cand_id,
                    "ws": sanitize_workspace_id(cand.workspace_id),
                    "et": cand.entity_type.value,
                    "lc": cand.left_canonical_id,
                    "rc": cand.right_canonical_id,
                    "mc": cand.match_category.value,
                    "cs": cand.confidence_score,
                    "mf": _jdump(cand.matching_fields),
                    "df": _jdump(cand.differing_fields),
                    "es": _jdump(cand.evidence_summary),
                    "ra": cand.recommended_action,
                    "ex": cand.explanation,
                    "rs": cand.review_status,
                    "rb": cand.reviewed_by,
                    "ra_at": cand.reviewed_at,
                    "ca": cand.created_at,
                },
            )

    def save_conflict(self, cf: IdentityConflictRecord) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO dedup_identity_conflicts
                    (conflict_id, workspace_id, entity_type, canonical_id, raw_obs_id_a, raw_obs_id_b,
                     conflicting_field, value_a, value_b, source_a, source_b, resolution_status, explanation, detected_at)
                    VALUES (:id, :ws, :et, :cid, :oa, :ob, :cf, :va, :vb, :sa, :sb, :rs, :ex, :da)
                """),
                {
                    "id": cf.conflict_id,
                    "ws": sanitize_workspace_id(cf.workspace_id),
                    "et": cf.entity_type.value,
                    "cid": cf.canonical_id,
                    "oa": cf.raw_obs_id_a,
                    "ob": cf.raw_obs_id_b,
                    "cf": cf.conflicting_field,
                    "va": cf.value_a,
                    "vb": cf.value_b,
                    "sa": cf.source_a,
                    "sb": cf.source_b,
                    "rs": cf.resolution_status,
                    "ex": cf.explanation,
                    "da": cf.detected_at,
                },
            )
            if cf.canonical_id:
                conn.execute(
                    text("UPDATE dedup_canonical_entities SET has_conflicts = 1, updated_at = :ts WHERE canonical_id = :cid"),
                    {"cid": cf.canonical_id, "ts": datetime.now(timezone.utc)},
                )

    def _row_to_entity(self, r) -> CanonicalEntityRecord:
        m = dict(r._mapping)
        return CanonicalEntityRecord(
            canonical_id=m["canonical_id"],
            workspace_id=m["workspace_id"],
            target_scope=m["target_scope"],
            entity_type=DedupEntityType(m["entity_type"]),
            canonical_key=m["canonical_key"],
            canonical_value=m["canonical_value"],
            display_value=m["display_value"],
            normalized_attributes=_jload(m["normalized_attributes_json"], {}),
            identity_confidence=float(m["identity_confidence"]),
            distinct_source_count=int(m["distinct_source_count"]),
            observation_count=int(m["observation_count"]),
            evidence_count=int(m["evidence_count"]),
            agreement_state=AgreementState(m["agreement_state"]),
            has_conflicts=bool(m["has_conflicts"]),
            normalizer_version=m["normalizer_version"],
            status=m["status"],
            survivor_of_id=m.get("survivor_of_id"),
            first_observed_at=_dt(m["first_observed_at"]),
            last_observed_at=_dt(m["last_observed_at"]),
            updated_at=_dt(m["updated_at"]),
        )

    def _row_to_obs(self, r) -> RawObservationRecord:
        m = dict(r._mapping)
        return RawObservationRecord(
            raw_obs_id=m["raw_obs_id"],
            workspace_id=m["workspace_id"],
            target_scope=m["target_scope"],
            source_stage=m["source_stage"],
            source_tool=m["source_tool"],
            source_provider=m.get("source_provider"),
            source_record_id=m.get("source_record_id"),
            entity_type=DedupEntityType(m["entity_type"]),
            raw_value=m["raw_value"],
            raw_payload=_jload(m["raw_payload_json"], {}),
            evidence_ref=m.get("evidence_ref"),
            evidence_sha256=m.get("evidence_sha256"),
            original_confidence=float(m["original_confidence"]),
            is_immutable=bool(m["is_immutable"]),
            collected_at=_dt(m["collected_at"]),
            observed_at=_dt(m["observed_at"]),
            ingested_at=_dt(m["ingested_at"]),
        )

    def get_entity_by_key_or_alias(self, workspace_id: str, canonical_key: str) -> Tuple[Optional[CanonicalEntityRecord], Dict[str, str]]:
        """Fast O(1) indexed lookup by canonical_key or active alias_key."""
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            row = conn.execute(
                text("SELECT * FROM dedup_canonical_entities WHERE workspace_id = :ws AND canonical_key = :ck AND status = 'active' LIMIT 1"),
                {"ws": ws, "ck": canonical_key},
            ).fetchone()
            if row:
                return self._row_to_entity(row), {}
            arow = conn.execute(
                text("SELECT alias_key, canonical_id FROM dedup_identity_aliases WHERE workspace_id = :ws AND alias_key = :ck AND is_active = 1 LIMIT 1"),
                {"ws": ws, "ck": canonical_key},
            ).fetchone()
            if arow:
                crow = conn.execute(
                    text("SELECT * FROM dedup_canonical_entities WHERE workspace_id = :ws AND canonical_id = :cid AND status = 'active' LIMIT 1"),
                    {"ws": ws, "cid": arow[1]},
                ).fetchone()
                if crow:
                    return self._row_to_entity(crow), {arow[0]: arow[1]}
        return None, {}

    def list_entities(
        self,
        *,
        workspace_id: str = "default",
        entity_type: Optional[str] = None,
        entity_types: Optional[List[str]] = None,
        status: Optional[str] = "active",
        limit: int = 200,
    ) -> List[CanonicalEntityRecord]:
        ws = sanitize_workspace_id(workspace_id)
        conds = ["workspace_id = :ws"]
        params: Dict[str, Any] = {"ws": ws, "lim": max(1, min(limit, 5000))}
        if entity_type:
            conds.append("entity_type = :et")
            params["et"] = entity_type
        elif entity_types:
            ph = ",".join(f":et{i}" for i in range(len(entity_types)))
            conds.append(f"entity_type IN ({ph})")
            for i, et_val in enumerate(entity_types):
                params[f"et{i}"] = et_val
        if status:
            conds.append("status = :st")
            params["st"] = status
        sql = f"SELECT * FROM dedup_canonical_entities WHERE {' AND '.join(conds)} ORDER BY last_observed_at DESC LIMIT :lim"
        with self._engine.begin() as conn:
            return [self._row_to_entity(r) for r in conn.execute(text(sql), params).fetchall()]

    def list_aliases_map(self, workspace_id: str = "default") -> Dict[str, str]:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            rows = conn.execute(
                text("SELECT alias_key, canonical_id FROM dedup_identity_aliases WHERE workspace_id = :ws AND is_active = 1"),
                {"ws": ws},
            ).fetchall()
            return {r[0]: r[1] for r in rows}

    def get_entity(self, canonical_id: str, *, workspace_id: Optional[str] = None) -> Optional[CanonicalEntityRecord]:
        with self._engine.begin() as conn:
            if workspace_id:
                row = conn.execute(
                    text("SELECT * FROM dedup_canonical_entities WHERE canonical_id = :cid AND workspace_id = :ws"),
                    {"cid": canonical_id, "ws": sanitize_workspace_id(workspace_id)},
                ).fetchone()
            else:
                row = conn.execute(
                    text("SELECT * FROM dedup_canonical_entities WHERE canonical_id = :cid"),
                    {"cid": canonical_id},
                ).fetchone()
            return self._row_to_entity(row) if row else None

    def get_observations_for_entity(self, canonical_id: str, *, workspace_id: str = "default") -> List[RawObservationRecord]:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            rows = conn.execute(
                text("""
                    SELECT o.* FROM dedup_raw_observations o
                    JOIN dedup_entity_associations a ON o.raw_obs_id = a.raw_obs_id
                    WHERE a.workspace_id = :ws AND a.canonical_id = :cid AND a.is_current = 1
                    ORDER BY o.observed_at ASC
                """),
                {"ws": ws, "cid": canonical_id},
            ).fetchall()
            return [self._row_to_obs(r) for r in rows]

    def get_entity_bundle(self, canonical_id: str, *, workspace_id: str = "default") -> Optional[EntityDetailBundle]:
        ws = sanitize_workspace_id(workspace_id)
        ent = self.get_entity(canonical_id, workspace_id=ws)
        if not ent:
            return None
        obs_list = self.get_observations_for_entity(canonical_id, workspace_id=ws)
        obs_ids = [o.raw_obs_id for o in obs_list]
        with self._engine.begin() as conn:
            alias_rows = conn.execute(
                text("SELECT * FROM dedup_identity_aliases WHERE workspace_id = :ws AND canonical_id = :cid"),
                {"ws": ws, "cid": canonical_id},
            ).fetchall()
            assoc_rows = conn.execute(
                text("SELECT * FROM dedup_entity_associations WHERE workspace_id = :ws AND canonical_id = :cid ORDER BY created_at DESC"),
                {"ws": ws, "cid": canonical_id},
            ).fetchall()
            hist_rows = conn.execute(
                text("SELECT * FROM dedup_association_history WHERE workspace_id = :ws AND (from_canonical_id = :cid OR to_canonical_id = :cid) ORDER BY recorded_at DESC"),
                {"ws": ws, "cid": canonical_id},
            ).fetchall()
            dec_rows = conn.execute(
                text("SELECT * FROM dedup_decisions WHERE workspace_id = :ws AND canonical_id = :cid ORDER BY decided_at DESC"),
                {"ws": ws, "cid": canonical_id},
            ).fetchall()
            conf_rows = conn.execute(
                text("SELECT * FROM dedup_identity_conflicts WHERE workspace_id = :ws AND canonical_id = :cid ORDER BY detected_at DESC"),
                {"ws": ws, "cid": canonical_id},
            ).fetchall()
            gref_rows = conn.execute(
                text("SELECT * FROM dedup_graph_references WHERE workspace_id = :ws AND (canonical_id = :cid OR source_canonical_id = :cid OR target_canonical_id = :cid)"),
                {"ws": ws, "cid": canonical_id},
            ).fetchall()
            nrm_rows = []
            mev_rows = []
            if obs_ids:
                ph = ",".join(f":o{i}" for i in range(len(obs_ids)))
                pdict = {f"o{i}": oid for i, oid in enumerate(obs_ids)}
                nrm_rows = conn.execute(text(f"SELECT * FROM dedup_normalized_identities WHERE raw_obs_id IN ({ph})"), pdict).fetchall()
                mev_rows = conn.execute(text(f"SELECT * FROM dedup_match_evaluations WHERE raw_obs_id IN ({ph}) ORDER BY evaluated_at DESC"), pdict).fetchall()

        aliases = [IdentityAliasRecord(**{**dict(r._mapping), "entity_type": DedupEntityType(r._mapping["entity_type"]), "is_active": bool(r._mapping["is_active"]), "created_at": _dt(r._mapping["created_at"])}) for r in alias_rows]
        assocs = [EntityAssociationRecord(**{**dict(r._mapping), "association_state": AssociationState(r._mapping["association_state"]), "match_category": MatchCategory(r._mapping["match_category"]), "is_current": bool(r._mapping["is_current"]), "created_at": _dt(r._mapping["created_at"]), "updated_at": _dt(r._mapping["updated_at"])}) for r in assoc_rows]
        hist = [AssociationHistoryRecord(**{**dict(r._mapping), "reversible_payload": _jload(r._mapping["reversible_payload_json"], {}), "recorded_at": _dt(r._mapping["recorded_at"])}) for r in hist_rows]
        decs = [DedupDecisionRecord(**{**dict(r._mapping), "decision_type": DecisionType(r._mapping["decision_type"]), "match_category": MatchCategory(r._mapping["match_category"]), "confirmation_required": bool(r._mapping["confirmation_required"]), "reversible": bool(r._mapping["reversible"]), "rollback_payload": _jload(r._mapping["rollback_payload_json"], {}), "decided_at": _dt(r._mapping["decided_at"])}) for r in dec_rows]
        confs = [IdentityConflictRecord(**{**dict(r._mapping), "entity_type": DedupEntityType(r._mapping["entity_type"]), "detected_at": _dt(r._mapping["detected_at"])}) for r in conf_rows]
        grefs = [GraphReconcileReference(**{**dict(r._mapping), "evidence_refs": _jload(r._mapping["evidence_refs_json"], []), "last_reconciled_at": _dt(r._mapping["last_reconciled_at"])}) for r in gref_rows]
        norms = [NormalizedRepresentation(**{**dict(r._mapping), "entity_type": DedupEntityType(r._mapping["entity_type"]), "norm_status": NormalizationStatus(r._mapping["norm_status"]), "distinguishing_attrs": _jload(r._mapping["distinguishing_attrs_json"], {}), "normalized_at": _dt(r._mapping["normalized_at"])}) for r in nrm_rows]
        mevs = [MatchEvaluationRecord(**{**dict(r._mapping), "match_strategy": MatchStrategy(r._mapping["match_strategy"]), "match_category": MatchCategory(r._mapping["match_category"]), "compared_fields": _jload(r._mapping["compared_fields_json"], []), "matching_fields": _jload(r._mapping["matching_fields_json"], []), "differing_fields": _jload(r._mapping["differing_fields_json"], []), "missing_fields": _jload(r._mapping["missing_fields_json"], []), "rules_applied": _jload(r._mapping["rules_applied_json"], []), "evaluated_at": _dt(r._mapping["evaluated_at"])}) for r in mev_rows]

        return EntityDetailBundle(
            entity=ent, aliases=aliases, observations=obs_list, normalized_forms=norms,
            associations=assocs, history=hist, decisions=decs, match_evaluations=mevs,
            conflicts=confs, graph_references=grefs,
        )

    def apply_merge_transaction(
        self,
        survivor: CanonicalEntityRecord,
        absorbed: CanonicalEntityRecord,
        alias: IdentityAliasRecord,
        decision: DedupDecisionRecord,
        actor: str,
    ) -> int:
        ws = sanitize_workspace_id(survivor.workspace_id)
        now = datetime.now(timezone.utc)
        with self._engine.begin() as conn:
            obs_rows = conn.execute(
                text("SELECT assoc_id, raw_obs_id FROM dedup_entity_associations WHERE workspace_id = :ws AND canonical_id = :cid AND is_current = 1"),
                {"ws": ws, "cid": absorbed.canonical_id},
            ).fetchall()
            reassigned = [r[1] for r in obs_rows]
            decision.rollback_payload["reassigned_raw_obs_ids"] = reassigned
            decision.rollback_payload["alias_id"] = alias.alias_id

            for aid_old, oid in obs_rows:
                conn.execute(
                    text("UPDATE dedup_entity_associations SET canonical_id = :newc, association_state = 'active', decision_id = :did, updated_at = :ts WHERE assoc_id = :aid"),
                    {"newc": survivor.canonical_id, "did": decision.decision_id, "ts": now, "aid": aid_old},
                )
                conn.execute(
                    text("""
                        INSERT INTO dedup_association_history
                        (hist_id, workspace_id, assoc_id, raw_obs_id, from_canonical_id, to_canonical_id,
                         action, actor, reason, reversible_payload_json, recorded_at)
                        VALUES (:id, :ws, :aid, :oid, :fc, :tc, 'manual_merge', :actor, :rs, :rp, :ts)
                    """),
                    {
                        "id": f"ahs_{decision.decision_id}_{oid[:8]}",
                        "ws": ws,
                        "aid": aid_old,
                        "oid": oid,
                        "fc": absorbed.canonical_id,
                        "tc": survivor.canonical_id,
                        "actor": actor,
                        "rs": decision.reason,
                        "rp": _jdump({"decision_id": decision.decision_id, "previous_canonical_id": absorbed.canonical_id}),
                        "ts": now,
                    },
                )

            # Update graph refs pointing to absorbed entity
            conn.execute(
                text("UPDATE dedup_graph_references SET canonical_id = :sv WHERE workspace_id = :ws AND canonical_id = :ab"),
                {"sv": survivor.canonical_id, "ws": ws, "ab": absorbed.canonical_id},
            )

        self.upsert_canonical_entity(survivor)
        self.upsert_canonical_entity(absorbed)
        self.add_alias(alias)
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO dedup_decisions
                    (decision_id, workspace_id, raw_obs_id, canonical_id, decision_type, match_category,
                     confidence_score, reason, confirmation_required, confirmed_by, reversible, rollback_payload_json, decided_at)
                    VALUES (:id, :ws, NULL, :cid, :dt, :mc, :cs, :rs, 1, :cb, 1, :rp, :da)
                """),
                {
                    "id": decision.decision_id,
                    "ws": ws,
                    "cid": survivor.canonical_id,
                    "dt": decision.decision_type.value,
                    "mc": decision.match_category.value,
                    "cs": decision.confidence_score,
                    "rs": decision.reason,
                    "cb": actor,
                    "rp": _jdump(decision.rollback_payload),
                    "da": decision.decided_at,
                },
            )
        return len(reassigned)

    def reverse_merge_decision(self, decision_id: str, *, workspace_id: str = "default", actor: str = "operator", reason: str = "manual_rollback") -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        now = datetime.now(timezone.utc)
        with self._engine.begin() as conn:
            row = conn.execute(
                text("SELECT * FROM dedup_decisions WHERE decision_id = :id AND workspace_id = :ws"),
                {"id": decision_id, "ws": ws},
            ).fetchone()
            if not row:
                raise KeyError(f"Decision '{decision_id}' not found in workspace '{ws}'.")
            dec = dict(row._mapping)
            if dec["decision_type"] != DecisionType.MANUAL_MERGE_CONFIRMED.value:
                raise ValueError("Only merge decisions with rollback payload can be split/reversed.")
            rp = _jload(dec["rollback_payload_json"], {})
            sv_before = CanonicalEntityRecord(**rp["survivor_before"])
            ab_before = CanonicalEntityRecord(**rp["absorbed_before"])
            reassigned_ids = rp.get("reassigned_raw_obs_ids", [])
            alias_id = rp.get("alias_id")

            for oid in reassigned_ids:
                conn.execute(
                    text("UPDATE dedup_entity_associations SET canonical_id = :oldc, updated_at = :ts WHERE workspace_id = :ws AND raw_obs_id = :oid AND is_current = 1"),
                    {"oldc": ab_before.canonical_id, "ts": now, "ws": ws, "oid": oid},
                )
                conn.execute(
                    text("""
                        INSERT INTO dedup_association_history
                        (hist_id, workspace_id, assoc_id, raw_obs_id, from_canonical_id, to_canonical_id,
                         action, actor, reason, reversible_payload_json, recorded_at)
                        VALUES (:id, :ws, :aid, :oid, :fc, :tc, 'split_rollback', :actor, :rs, :rp, :ts)
                    """),
                    {
                        "id": f"ahs_rb_{decision_id[:8]}_{oid[:8]}",
                        "ws": ws,
                        "aid": oid,
                        "oid": oid,
                        "fc": sv_before.canonical_id,
                        "tc": ab_before.canonical_id,
                        "actor": actor,
                        "rs": reason,
                        "rp": _jdump({"rolled_back_decision_id": decision_id}),
                        "ts": now,
                    },
                )
            if alias_id:
                conn.execute(
                    text("UPDATE dedup_identity_aliases SET is_active = 0 WHERE alias_id = :id"),
                    {"id": alias_id},
                )
            conn.execute(
                text("""
                    INSERT INTO dedup_decisions
                    (decision_id, workspace_id, raw_obs_id, canonical_id, decision_type, match_category,
                     confidence_score, reason, confirmation_required, confirmed_by, reversible, rollback_payload_json, decided_at)
                    VALUES (:id, :ws, NULL, :cid, 'reversed_split_rollback', 'unresolved', 1.0, :rs, 1, :cb, 0, :rp, :da)
                """),
                {
                    "id": f"dec_rb_{decision_id}",
                    "ws": ws,
                    "cid": ab_before.canonical_id,
                    "rs": reason,
                    "cb": actor,
                    "rp": _jdump({"reversed_decision_id": decision_id}),
                    "da": now,
                },
            )
        self.upsert_canonical_entity(sv_before)
        self.upsert_canonical_entity(ab_before)
        return {
            "reversed_decision_id": decision_id,
            "restored_survivor_id": sv_before.canonical_id,
            "restored_absorbed_id": ab_before.canonical_id,
            "restored_observations_count": len(reassigned_ids),
        }

    def list_candidates(self, *, workspace_id: str = "default", status: Optional[str] = "pending", limit: int = 200) -> List[DuplicateCandidateRecord]:
        ws = sanitize_workspace_id(workspace_id)
        conds = ["workspace_id = :ws"]
        params: Dict[str, Any] = {"ws": ws, "lim": max(1, min(limit, 2000))}
        if status:
            conds.append("review_status = :st")
            params["st"] = status
        sql = f"SELECT * FROM dedup_duplicate_candidates WHERE {' AND '.join(conds)} ORDER BY confidence_score DESC, created_at DESC LIMIT :lim"
        with self._engine.begin() as conn:
            rows = conn.execute(text(sql), params).fetchall()
            out = []
            for r in rows:
                m = dict(r._mapping)
                out.append(
                    DuplicateCandidateRecord(
                        cand_id=m["cand_id"],
                        workspace_id=m["workspace_id"],
                        entity_type=DedupEntityType(m["entity_type"]),
                        left_canonical_id=m["left_canonical_id"],
                        right_canonical_id=m["right_canonical_id"],
                        match_category=MatchCategory(m["match_category"]),
                        confidence_score=float(m["confidence_score"]),
                        matching_fields=_jload(m["matching_fields_json"], []),
                        differing_fields=_jload(m["differing_fields_json"], []),
                        evidence_summary=_jload(m["evidence_summary_json"], {}),
                        recommended_action=m["recommended_action"],
                        explanation=m["explanation"],
                        review_status=m["review_status"],
                        reviewed_by=m.get("reviewed_by"),
                        reviewed_at=_dt(m["reviewed_at"]) if m.get("reviewed_at") else None,
                        created_at=_dt(m["created_at"]),
                    )
                )
            return out

    def update_candidate_status(self, cand_id: str, status: str, actor: str, *, workspace_id: str = "default") -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text("UPDATE dedup_duplicate_candidates SET review_status = :st, reviewed_by = :rb, reviewed_at = :ts WHERE cand_id = :id AND workspace_id = :ws"),
                {"st": status, "rb": actor, "ts": datetime.now(timezone.utc), "id": cand_id, "ws": sanitize_workspace_id(workspace_id)},
            )

    def list_conflicts(self, *, workspace_id: str = "default", resolution_status: Optional[str] = None, limit: int = 200) -> List[IdentityConflictRecord]:
        ws = sanitize_workspace_id(workspace_id)
        conds = ["workspace_id = :ws"]
        params: Dict[str, Any] = {"ws": ws, "lim": max(1, min(limit, 2000))}
        if resolution_status:
            conds.append("resolution_status = :st")
            params["st"] = resolution_status
        sql = f"SELECT * FROM dedup_identity_conflicts WHERE {' AND '.join(conds)} ORDER BY detected_at DESC LIMIT :lim"
        with self._engine.begin() as conn:
            return [
                IdentityConflictRecord(**{**dict(r._mapping), "entity_type": DedupEntityType(r._mapping["entity_type"]), "detected_at": _dt(r._mapping["detected_at"])})
                for r in conn.execute(text(sql), params).fetchall()
            ]

    def list_unresolved_observations(self, *, workspace_id: str = "default", limit: int = 200) -> List[Dict[str, Any]]:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            rows = conn.execute(
                text("""
                    SELECT o.raw_obs_id, o.source_stage, o.source_tool, o.entity_type, o.raw_value,
                           n.norm_status, n.error_reason, a.association_state, a.match_category
                    FROM dedup_raw_observations o
                    LEFT JOIN dedup_normalized_identities n ON o.raw_obs_id = n.raw_obs_id
                    LEFT JOIN dedup_entity_associations a ON o.raw_obs_id = a.raw_obs_id AND a.is_current = 1
                    WHERE o.workspace_id = :ws AND (a.association_state IN ('unresolved', 'provisional', 'conflicting') OR n.norm_status IN ('failed', 'rejected', 'ambiguous'))
                    ORDER BY o.ingested_at DESC LIMIT :lim
                """),
                {"ws": ws, "lim": max(1, min(limit, 2000))},
            ).fetchall()
            return [dict(r._mapping) for r in rows]

    def search_entities(
        self,
        *,
        workspace_id: str = "default",
        query: Optional[str] = None,
        entity_type: Optional[str] = None,
        min_confidence: Optional[float] = None,
        source_tool: Optional[str] = None,
        duplicate_only: bool = False,
        unresolved_only: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """Multi-form search by canonical, original observed, normalized, alias & source_record_id."""
        ws = sanitize_workspace_id(workspace_id)
        if unresolved_only:
            items = self.list_unresolved_observations(workspace_id=ws, limit=limit)
            return {"total": len(items), "limit": limit, "offset": offset, "items": items, "kind": "unresolved_observations"}

        conds = ["e.workspace_id = :ws", "e.status = 'active'"]
        params: Dict[str, Any] = {"ws": ws, "lim": max(1, min(limit, 1000)), "off": max(0, offset)}
        if entity_type:
            conds.append("e.entity_type = :et")
            params["et"] = entity_type
        if min_confidence is not None:
            conds.append("e.identity_confidence >= :mc")
            params["mc"] = float(min_confidence)
        if duplicate_only:
            conds.append("e.observation_count > 1")
        if source_tool:
            conds.append("EXISTS (SELECT 1 FROM dedup_entity_associations a JOIN dedup_raw_observations o ON a.raw_obs_id = o.raw_obs_id WHERE a.canonical_id = e.canonical_id AND a.is_current = 1 AND o.source_tool = :st)")
            params["st"] = source_tool
        if query:
            q_pat = f"%{query.strip().lower()}%"
            params["qp"] = q_pat
            conds.append("""(
                LOWER(e.canonical_id) LIKE :qp
                OR LOWER(e.canonical_value) LIKE :qp
                OR LOWER(e.canonical_key) LIKE :qp
                OR EXISTS (SELECT 1 FROM dedup_identity_aliases al WHERE al.canonical_id = e.canonical_id AND (LOWER(al.alias_value) LIKE :qp OR LOWER(al.alias_key) LIKE :qp))
                OR EXISTS (
                    SELECT 1 FROM dedup_entity_associations a2
                    JOIN dedup_raw_observations o2 ON a2.raw_obs_id = o2.raw_obs_id
                    LEFT JOIN dedup_normalized_identities n2 ON o2.raw_obs_id = n2.raw_obs_id
                    WHERE a2.canonical_id = e.canonical_id AND (
                        LOWER(o2.raw_value) LIKE :qp
                        OR LOWER(COALESCE(o2.source_record_id, '')) LIKE :qp
                        OR LOWER(COALESCE(n2.normalized_value, '')) LIKE :qp
                    )
                )
            )""")

        where_sql = " AND ".join(conds)
        with self._engine.begin() as conn:
            total = conn.execute(text(f"SELECT COUNT(*) FROM dedup_canonical_entities e WHERE {where_sql}"), params).scalar() or 0
            rows = conn.execute(
                text(f"SELECT e.* FROM dedup_canonical_entities e WHERE {where_sql} ORDER BY e.last_observed_at DESC LIMIT :lim OFFSET :off"),
                params,
            ).fetchall()
            entities = [self._row_to_entity(r).model_dump(mode="json") for r in rows]
        return {"total": int(total), "limit": limit, "offset": offset, "items": entities, "kind": "canonical_entities"}

    def upsert_graph_references(self, refs: List[GraphReconcileReference]) -> int:
        with self._engine.begin() as conn:
            for ref in refs:
                conn.execute(
                    text("""
                        INSERT INTO dedup_graph_references
                        (ref_id, workspace_id, canonical_id, graph_node_id, source_canonical_id,
                         target_canonical_id, relationship_type, direction, context_key, evidence_refs_json, last_reconciled_at)
                        VALUES (:id, :ws, :cid, :gn, :sc, :tc, :rt, :dr, :ck, :ev, :ts)
                        ON CONFLICT(workspace_id, source_canonical_id, target_canonical_id, relationship_type, direction, context_key)
                        DO UPDATE SET canonical_id=excluded.canonical_id, evidence_refs_json=excluded.evidence_refs_json, last_reconciled_at=excluded.last_reconciled_at
                    """),
                    {
                        "id": ref.ref_id,
                        "ws": sanitize_workspace_id(ref.workspace_id),
                        "cid": ref.canonical_id,
                        "gn": ref.graph_node_id,
                        "sc": ref.source_canonical_id,
                        "tc": ref.target_canonical_id,
                        "rt": ref.relationship_type,
                        "dr": ref.direction,
                        "ck": ref.context_key,
                        "ev": _jdump(ref.evidence_refs),
                        "ts": ref.last_reconciled_at,
                    },
                )
        return len(refs)

    def save_job(self, job: ReconciliationJobRecord) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO dedup_reconciliation_jobs
                    (job_id, workspace_id, profile, status, dry_run, config_json, total_scanned, exact_merged,
                     structured_merged, candidates_created, conflicts_flagged, failed_normalizations, errors_count,
                     before_snapshot_json, after_snapshot_json, cancelled, started_at, completed_at)
                    VALUES (:id, :ws, :pr, :st, :dr, :cfg, :ts, :em, :sm, :cc, :cf, :fn, :ec, :bs, :as_, :cn, :sa, :ca)
                    ON CONFLICT(job_id) DO UPDATE SET
                        status=excluded.status, total_scanned=excluded.total_scanned, exact_merged=excluded.exact_merged,
                        structured_merged=excluded.structured_merged, candidates_created=excluded.candidates_created,
                        conflicts_flagged=excluded.conflicts_flagged, failed_normalizations=excluded.failed_normalizations,
                        errors_count=excluded.errors_count, after_snapshot_json=excluded.after_snapshot_json,
                        cancelled=excluded.cancelled, completed_at=excluded.completed_at
                """),
                {
                    "id": job.job_id,
                    "ws": sanitize_workspace_id(job.workspace_id),
                    "pr": job.profile,
                    "st": job.status,
                    "dr": 1 if job.dry_run else 0,
                    "cfg": _jdump(job.config),
                    "ts": job.total_scanned,
                    "em": job.exact_merged,
                    "sm": job.structured_merged,
                    "cc": job.candidates_created,
                    "cf": job.conflicts_flagged,
                    "fn": job.failed_normalizations,
                    "ec": job.errors_count,
                    "bs": _jdump(job.before_snapshot),
                    "as_": _jdump(job.after_snapshot),
                    "cn": 1 if job.cancelled else 0,
                    "sa": job.started_at,
                    "ca": job.completed_at,
                },
            )
            for ck in job.checkpoints:
                conn.execute(
                    text("""
                        INSERT OR REPLACE INTO dedup_reconciliation_checkpoints
                        (ckpt_id, job_id, source_stage, batch_index, last_cursor, processed_count, updated_at)
                        VALUES (:id, :jid, :ss, :bi, :lc, :pc, :ua)
                    """),
                    {"id": ck.ckpt_id, "jid": job.job_id, "ss": ck.source_stage, "bi": ck.batch_index, "lc": ck.last_cursor, "pc": ck.processed_count, "ua": ck.updated_at},
                )
            for err in job.errors:
                conn.execute(
                    text("""
                        INSERT OR REPLACE INTO dedup_reconciliation_errors
                        (err_id, job_id, raw_obs_id, source_stage, error_type, error_message, recorded_at)
                        VALUES (:id, :jid, :oid, :ss, :et, :em, :ra)
                    """),
                    {"id": err.err_id, "jid": job.job_id, "oid": err.raw_obs_id, "ss": err.source_stage, "et": err.error_type, "em": err.error_message, "ra": err.recorded_at},
                )

    def get_job(self, job_id: str) -> Optional[ReconciliationJobRecord]:
        with self._engine.begin() as conn:
            row = conn.execute(text("SELECT * FROM dedup_reconciliation_jobs WHERE job_id = :id"), {"id": job_id}).fetchone()
            if not row:
                return None
            m = dict(row._mapping)
            ck_rows = conn.execute(text("SELECT * FROM dedup_reconciliation_checkpoints WHERE job_id = :id ORDER BY updated_at ASC"), {"id": job_id}).fetchall()
            er_rows = conn.execute(text("SELECT * FROM dedup_reconciliation_errors WHERE job_id = :id"), {"id": job_id}).fetchall()
        return ReconciliationJobRecord(
            job_id=m["job_id"], workspace_id=m["workspace_id"], profile=m["profile"], status=m["status"],
            dry_run=bool(m["dry_run"]), config=_jload(m["config_json"], {}), total_scanned=int(m["total_scanned"]),
            exact_merged=int(m["exact_merged"]), structured_merged=int(m["structured_merged"]),
            candidates_created=int(m["candidates_created"]), conflicts_flagged=int(m["conflicts_flagged"]),
            failed_normalizations=int(m["failed_normalizations"]), errors_count=int(m["errors_count"]),
            before_snapshot=_jload(m["before_snapshot_json"], {}), after_snapshot=_jload(m["after_snapshot_json"], {}),
            cancelled=bool(m["cancelled"]), started_at=_dt(m["started_at"]),
            completed_at=_dt(m["completed_at"]) if m.get("completed_at") else None,
            checkpoints=[ReconciliationCheckpointRecord(**{**dict(c._mapping), "updated_at": _dt(c._mapping["updated_at"])}) for c in ck_rows],
            errors=[ReconciliationErrorRecord(**{**dict(e._mapping), "recorded_at": _dt(e._mapping["recorded_at"])}) for e in er_rows],
        )

    def list_jobs(self, *, workspace_id: str = "default", limit: int = 50) -> List[ReconciliationJobRecord]:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            rows = conn.execute(
                text("SELECT job_id FROM dedup_reconciliation_jobs WHERE workspace_id = :ws ORDER BY started_at DESC LIMIT :lim"),
                {"ws": ws, "lim": max(1, min(limit, 500))},
            ).fetchall()
        return [j for r in rows if (j := self.get_job(r[0])) is not None]

    def delete_job(self, job_id: str) -> bool:
        with self._engine.begin() as conn:
            cur = conn.execute(text("DELETE FROM dedup_reconciliation_jobs WHERE job_id = :id"), {"id": job_id})
            return cur.rowcount > 0

    def delete_canonical_entity(self, canonical_id: str) -> bool:
        with self._engine.begin() as conn:
            cur = conn.execute(text("DELETE FROM dedup_canonical_entities WHERE canonical_id = :id"), {"id": canonical_id})
            return cur.rowcount > 0

    def get_overview_metrics(self, workspace_id: str = "default") -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        with self._engine.begin() as conn:
            ce_cnt = conn.execute(text("SELECT COUNT(*) FROM dedup_canonical_entities WHERE workspace_id = :ws AND status = 'active'"), {"ws": ws}).scalar() or 0
            obs_cnt = conn.execute(text("SELECT COUNT(*) FROM dedup_raw_observations WHERE workspace_id = :ws"), {"ws": ws}).scalar() or 0
            dup_assoc = conn.execute(text("SELECT COUNT(*) FROM dedup_entity_associations WHERE workspace_id = :ws AND is_current = 1 AND association_state = 'active'"), {"ws": ws}).scalar() or 0
            cand_cnt = conn.execute(text("SELECT COUNT(*) FROM dedup_duplicate_candidates WHERE workspace_id = :ws AND review_status = 'pending'"), {"ws": ws}).scalar() or 0
            unres_cnt = conn.execute(text("SELECT COUNT(*) FROM dedup_entity_associations WHERE workspace_id = :ws AND is_current = 1 AND association_state IN ('unresolved', 'provisional')"), {"ws": ws}).scalar() or 0
            conf_cnt = conn.execute(text("SELECT COUNT(*) FROM dedup_identity_conflicts WHERE workspace_id = :ws AND resolution_status = 'open'"), {"ws": ws}).scalar() or 0
            fail_norm = conn.execute(text("SELECT COUNT(*) FROM dedup_normalized_identities n JOIN dedup_raw_observations o ON n.raw_obs_id = o.raw_obs_id WHERE o.workspace_id = :ws AND n.norm_status IN ('failed', 'rejected')"), {"ws": ws}).scalar() or 0
            last_job = conn.execute(text("SELECT job_id, status, completed_at, total_scanned FROM dedup_reconciliation_jobs WHERE workspace_id = :ws ORDER BY started_at DESC LIMIT 1"), {"ws": ws}).fetchone()
        return {
            "workspace_id": ws,
            "canonical_entities": int(ce_cnt),
            "raw_observations": int(obs_cnt),
            "duplicate_observations_associated": max(0, int(dup_assoc) - int(ce_cnt)),
            "duplicate_candidates_pending": int(cand_cnt),
            "unresolved_identities": int(unres_cnt),
            "conflicting_records": int(conf_cnt),
            "failed_normalizations": int(fail_norm),
            "last_reconciliation": dict(last_job._mapping) if last_job else None,
        }
