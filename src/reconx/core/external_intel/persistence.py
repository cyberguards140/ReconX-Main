"""
ReconX Stage 40 — SQLite FK-Safe Persistence Across All 14 `ext_*` Tables.

Strictly enforces:
- Zero plaintext secret storage in `ext_provider_credential_refs` or any other table.
- SQLite `PRAGMA foreign_keys=ON` connection handling so cascades delete dependent rows reliably.
- Timezone-aware UTC normalization on every datetime reloaded from SQLite.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    delete,
    desc,
    event,
    select,
)
from sqlalchemy.engine import Engine

from reconx.core.database.session import sync_engine
from reconx.core.external_intel.models import (
    AuthScheme,
    CacheEntry,
    CacheRetentionPolicy,
    CircuitState,
    ConflictKind,
    CredentialRef,
    ExtChangeType,
    ExternalChangeRecord,
    ExternalConflictRecord,
    ExternalCorrelationRecord,
    ExternalEvidenceRecord,
    ExternalIntelConfig,
    ExternalIntelResult,
    ExternalIntelSession,
    ExternalSnapshot,
    PrivacyDisclosureRecord,
    ProviderCategory,
    ProviderHealthState,
    ProviderProfile,
    QueryExecutionRecord,
    QueryPlan,
    QueryPlanItem,
    QueryType,
    QuotaSourceType,
    QuotaStatus,
)


EXT_METADATA = MetaData()

t_ext_sessions = Table(
    "ext_intel_sessions",
    EXT_METADATA,
    Column("session_id", String(64), primary_key=True),
    Column("target", String(512), nullable=False),
    Column("profile", String(64), nullable=False),
    Column("status", String(32), nullable=False),
    Column("cancelled", Boolean, nullable=False),
    Column("dry_run", Boolean, nullable=False),
    Column("config_json", Text, nullable=True),
    Column("metrics_json", Text, nullable=True),
    Column("warnings_json", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("completed_at", DateTime(timezone=True), nullable=True),
)

t_ext_providers = Table(
    "ext_provider_registry",
    EXT_METADATA,
    Column("provider_id", String(64), primary_key=True),
    Column("display_name", String(256), nullable=False),
    Column("vendor", String(256), nullable=False),
    Column("category", String(64), nullable=False),
    Column("api_version", String(64), nullable=False),
    Column("base_url", String(512), nullable=False),
    Column("enabled", Boolean, nullable=False),
    Column("auth_type", String(64), nullable=False),
    Column("requires_credentials", Boolean, nullable=False),
    Column("requires_subscription", Boolean, nullable=False),
    Column("suitability", String(64), nullable=False),
    Column("health_status", String(64), nullable=False),
    Column("last_success_at", DateTime(timezone=True), nullable=True),
    Column("last_failure_at", DateTime(timezone=True), nullable=True),
    Column("last_error", Text, nullable=True),
    Column("config_json", Text, nullable=True),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)

t_ext_cred_refs = Table(
    "ext_provider_credential_refs",
    EXT_METADATA,
    Column("cred_ref_id", String(64), primary_key=True),
    Column(
        "provider_id",
        String(64),
        ForeignKey("ext_provider_registry.provider_id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("credential_label", String(128), nullable=False),
    Column("auth_scheme", String(64), nullable=False),
    Column("source_kind", String(32), nullable=False),
    Column("masked_preview", String(64), nullable=False),
    Column("ciphertext_b64", Text, nullable=True),
    Column("nonce_b64", String(64), nullable=True),
    Column("salt_b64", String(64), nullable=True),
    Column("key_version", String(32), nullable=False),
    Column("env_var_name", String(128), nullable=True),
    Column("is_active", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("rotated_at", DateTime(timezone=True), nullable=True),
)

t_ext_quotas = Table(
    "ext_provider_quotas",
    EXT_METADATA,
    Column(
        "provider_id",
        String(64),
        ForeignKey("ext_provider_registry.provider_id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("quota_source", String(32), nullable=False),
    Column("requests_made_total", Integer, nullable=False),
    Column("requests_made_day", Integer, nullable=False),
    Column("requests_made_month", Integer, nullable=False),
    Column("daily_limit", Integer, nullable=True),
    Column("monthly_limit", Integer, nullable=True),
    Column("rpm_limit", Integer, nullable=True),
    Column("remaining_reported", Integer, nullable=True),
    Column("reset_at", DateTime(timezone=True), nullable=True),
    Column("cooldown_until", DateTime(timezone=True), nullable=True),
    Column("circuit_state", String(32), nullable=False),
    Column("failure_streak", Integer, nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)

t_ext_plans = Table(
    "ext_query_plans",
    EXT_METADATA,
    Column("plan_id", String(64), primary_key=True),
    Column(
        "session_id",
        String(64),
        ForeignKey("ext_intel_sessions.session_id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("target", String(512), nullable=False),
    Column("query_type", String(64), nullable=False),
    Column("dry_run", Boolean, nullable=False),
    Column("expected_calls", Integer, nullable=False),
    Column("cache_hits", Integer, nullable=False),
    Column("selected_providers_json", Text, nullable=True),
    Column("skipped_providers_json", Text, nullable=True),
    Column("disclosure_warnings_json", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_ext_executions = Table(
    "ext_query_executions",
    EXT_METADATA,
    Column("exec_id", String(64), primary_key=True),
    Column(
        "session_id",
        String(64),
        ForeignKey("ext_intel_sessions.session_id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("provider_id", String(64), nullable=False),
    Column("query_type", String(64), nullable=False),
    Column("query_value", String(512), nullable=False),
    Column("status", String(32), nullable=False),
    Column("cache_hit", Boolean, nullable=False),
    Column("http_status", Integer, nullable=True),
    Column("latency_ms", Float, nullable=False),
    Column("attempts", Integer, nullable=False),
    Column("error_message", Text, nullable=True),
    Column("executed_at", DateTime(timezone=True), nullable=False),
)

t_ext_records = Table(
    "ext_intel_records",
    EXT_METADATA,
    Column("result_id", String(64), primary_key=True),
    Column(
        "session_id",
        String(64),
        ForeignKey("ext_intel_sessions.session_id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("provider_id", String(64), nullable=False),
    Column("provider_name", String(256), nullable=False),
    Column("api_version", String(64), nullable=False),
    Column("query_type", String(64), nullable=False),
    Column("query_identifier", String(512), nullable=False),
    Column("data_category", String(64), nullable=False),
    Column("normalized_entity", String(512), nullable=False),
    Column("original_entity_ref", String(512), nullable=True),
    Column("attributes_json", Text, nullable=True),
    Column("provider_confidence_raw", String(64), nullable=True),
    Column("provider_confidence_semantics", String(256), nullable=True),
    Column("source_url", String(512), nullable=True),
    Column("cache_status", String(32), nullable=False),
    Column("transformation_version", String(32), nullable=False),
    Column("limitations", Text, nullable=True),
    Column("observed_at", DateTime(timezone=True), nullable=True),
    Column("retrieved_at", DateTime(timezone=True), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=True),
)

t_ext_evidence = Table(
    "ext_provider_evidence",
    EXT_METADATA,
    Column("evidence_id", String(64), primary_key=True),
    Column(
        "session_id",
        String(64),
        ForeignKey("ext_intel_sessions.session_id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column(
        "result_id",
        String(64),
        ForeignKey("ext_intel_records.result_id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("provider_id", String(64), nullable=False),
    Column("source_category", String(64), nullable=False),
    Column("query_summary", String(512), nullable=False),
    Column("raw_reference", String(512), nullable=True),
    Column("raw_retained_excerpt", Text, nullable=True),
    Column("retention_policy", String(64), nullable=False),
    Column("authorization_context", String(256), nullable=False),
    Column("recorded_at", DateTime(timezone=True), nullable=False),
)

t_ext_correlations = Table(
    "ext_intel_correlations",
    EXT_METADATA,
    Column("corr_id", String(64), primary_key=True),
    Column(
        "session_id",
        String(64),
        ForeignKey("ext_intel_sessions.session_id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("target", String(512), nullable=False),
    Column("correlation_domain", String(64), nullable=False),
    Column("entity_value", String(512), nullable=False),
    Column("native_stage", String(64), nullable=True),
    Column("native_summary", String(512), nullable=True),
    Column("external_provider_id", String(64), nullable=False),
    Column("result_id", String(64), nullable=False),
    Column("agreement_state", String(32), nullable=False),
    Column("notes", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_ext_conflicts = Table(
    "ext_intel_conflicts",
    EXT_METADATA,
    Column("conflict_id", String(64), primary_key=True),
    Column(
        "session_id",
        String(64),
        ForeignKey("ext_intel_sessions.session_id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("entity_key", String(512), nullable=False),
    Column("conflict_kind", String(64), nullable=False),
    Column("source_a", String(128), nullable=False),
    Column("detail_a", Text, nullable=False),
    Column("source_b", String(128), nullable=False),
    Column("detail_b", Text, nullable=False),
    Column("resolution_note", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_ext_cache = Table(
    "ext_intel_cache",
    EXT_METADATA,
    Column("cache_key", String(128), primary_key=True),
    Column("provider_id", String(64), nullable=False),
    Column("query_type", String(64), nullable=False),
    Column("normalized_query", String(512), nullable=False),
    Column("data_category", String(64), nullable=False),
    Column("payload_json", Text, nullable=False),
    Column("retention_class", String(64), nullable=False),
    Column("hit_count", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column("purge_after", DateTime(timezone=True), nullable=True),
)

t_ext_disclosures = Table(
    "ext_privacy_disclosures",
    EXT_METADATA,
    Column("disclosure_id", String(64), primary_key=True),
    Column(
        "session_id",
        String(64),
        ForeignKey("ext_intel_sessions.session_id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("provider_id", String(64), nullable=False),
    Column("submitted_identifier", String(512), nullable=False),
    Column("identifier_kind", String(64), nullable=False),
    Column("confirmed_by_operator", Boolean, nullable=False),
    Column("retention_warning", Text, nullable=False),
    Column("quota_impact_note", String(256), nullable=True),
    Column("blocked", Boolean, nullable=False),
    Column("block_reason", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_ext_snapshots = Table(
    "ext_intel_snapshots",
    EXT_METADATA,
    Column("snapshot_id", String(64), primary_key=True),
    Column(
        "session_id",
        String(64),
        ForeignKey("ext_intel_sessions.session_id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("target", String(512), nullable=False),
    Column("canonical_key", String(128), nullable=False),
    Column("schema_version", String(32), nullable=False),
    Column("content_sha256", String(64), nullable=False),
    Column("total_results", Integer, nullable=False),
    Column("digest_json", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_ext_changes = Table(
    "ext_intel_changes",
    EXT_METADATA,
    Column("change_id", String(64), primary_key=True),
    Column("baseline_snapshot_id", String(64), nullable=False),
    Column("current_snapshot_id", String(64), nullable=False),
    Column("target", String(512), nullable=False),
    Column("subject_identity", String(512), nullable=False),
    Column("change_type", String(64), nullable=False),
    Column("field_changed", String(128), nullable=False),
    Column("before_summary", Text, nullable=True),
    Column("after_summary", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _enable_sqlite_fk(engine: Engine) -> None:
    if engine.dialect.name != "sqlite":
        return

    @event.listens_for(engine, "connect")
    def _set_fk_pragma(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


class ExternalIntelRepository:
    """FK-safe batched SQLite repository across all 14 `ext_*` tables."""

    def __init__(self, db_url: Optional[str] = None, engine: Optional[Engine] = None) -> None:
        if engine is not None:
            self._engine = engine
        elif db_url:
            from sqlalchemy import create_engine

            self._engine = create_engine(db_url)
        else:
            self._engine = sync_engine
        _enable_sqlite_fk(self._engine)
        self._ready = False

    def _ensure_tables(self) -> None:
        if not self._ready:
            EXT_METADATA.create_all(self._engine, checkfirst=True)
            self._ready = True

    def sync_provider_profiles(self, profiles: List[ProviderProfile]) -> None:
        if not profiles:
            return
        self._ensure_tables()
        now = datetime.now(timezone.utc)
        with self._engine.begin() as conn:
            existing = {r[0] for r in conn.execute(select(t_ext_providers.c.provider_id)).fetchall()}
            to_insert = []
            for p in profiles:
                row_vals = dict(
                    display_name=p.display_name,
                    vendor=p.vendor,
                    category=p.primary_category.value,
                    api_version=p.api_version,
                    base_url=p.base_url,
                    enabled=bool(p.enabled),
                    auth_type=p.auth_scheme.value,
                    requires_credentials=bool(p.requires_credentials),
                    requires_subscription=bool(p.requires_subscription),
                    suitability=p.suitability.value,
                    health_status=p.health_status.value,
                    last_success_at=p.last_success_at,
                    last_failure_at=p.last_failure_at,
                    last_error=p.last_error,
                    config_json=json.dumps(
                        {
                            "default_cache_ttl_seconds": p.default_cache_ttl_seconds,
                            "config_version": p.config_version,
                            "config_overrides": p.config_overrides,
                        }
                    ),
                    updated_at=now,
                )
                if p.provider_id in existing:
                    conn.execute(
                        t_ext_providers.update()
                        .where(t_ext_providers.c.provider_id == p.provider_id)
                        .values(**row_vals)
                    )
                else:
                    row_vals["provider_id"] = p.provider_id
                    to_insert.append(row_vals)
            if to_insert:
                conn.execute(t_ext_providers.insert(), to_insert)

    def load_provider_states(self) -> Dict[str, Dict[str, Any]]:
        self._ensure_tables()
        with self._engine.begin() as conn:
            rows = conn.execute(select(t_ext_providers)).mappings().all()
        out: Dict[str, Dict[str, Any]] = {}
        for r in rows:
            cfg = json.loads(r["config_json"]) if r["config_json"] else {}
            out[r["provider_id"]] = {
                "enabled": bool(r["enabled"]),
                "api_version": r["api_version"],
                "health_status": r["health_status"],
                "last_success_at": _ensure_utc(r["last_success_at"]),
                "last_failure_at": _ensure_utc(r["last_failure_at"]),
                "last_error": r["last_error"],
                "config": cfg,
            }
        return out

    def save_credential_ref(
        self,
        cred_ref: CredentialRef,
        envelope: Dict[str, str],
        provider_profile: Optional[ProviderProfile] = None,
    ) -> None:
        self._ensure_tables()
        if provider_profile is not None:
            self.sync_provider_profiles([provider_profile])
        with self._engine.begin() as conn:
            conn.execute(delete(t_ext_cred_refs).where(t_ext_cred_refs.c.provider_id == cred_ref.provider_id))
            conn.execute(
                t_ext_cred_refs.insert(),
                dict(
                    cred_ref_id=cred_ref.cred_ref_id,
                    provider_id=cred_ref.provider_id,
                    credential_label=cred_ref.credential_label,
                    auth_scheme=cred_ref.auth_scheme.value,
                    source_kind=cred_ref.source_kind,
                    masked_preview=cred_ref.masked_preview,
                    ciphertext_b64=envelope.get("ciphertext_b64"),
                    nonce_b64=envelope.get("nonce_b64"),
                    salt_b64=envelope.get("salt_b64"),
                    key_version=cred_ref.key_version,
                    env_var_name=cred_ref.env_var_name,
                    is_active=bool(cred_ref.is_active),
                    created_at=cred_ref.created_at,
                    rotated_at=cred_ref.rotated_at,
                ),
            )

    def load_credential_envelopes(self) -> List[Tuple[CredentialRef, Dict[str, str]]]:
        self._ensure_tables()
        with self._engine.begin() as conn:
            rows = conn.execute(select(t_ext_cred_refs)).mappings().all()
        out: List[Tuple[CredentialRef, Dict[str, str]]] = []
        for r in rows:
            ref = CredentialRef(
                cred_ref_id=r["cred_ref_id"],
                provider_id=r["provider_id"],
                credential_label=r["credential_label"],
                auth_scheme=AuthScheme(r["auth_scheme"]),
                source_kind=r["source_kind"],
                masked_preview=r["masked_preview"],
                key_version=r["key_version"],
                env_var_name=r["env_var_name"],
                is_active=bool(r["is_active"]),
                created_at=_ensure_utc(r["created_at"]) or datetime.now(timezone.utc),
                rotated_at=_ensure_utc(r["rotated_at"]),
            )
            env = {
                "ciphertext_b64": r["ciphertext_b64"] or "",
                "nonce_b64": r["nonce_b64"] or "",
                "salt_b64": r["salt_b64"] or "",
                "key_version": r["key_version"],
            }
            out.append((ref, env))
        return out

    def delete_credential_ref(self, provider_id: str) -> bool:
        self._ensure_tables()
        with self._engine.begin() as conn:
            res = conn.execute(delete(t_ext_cred_refs).where(t_ext_cred_refs.c.provider_id == provider_id))
            return res.rowcount > 0

    def save_quota_status(self, q: QuotaStatus) -> None:
        self._ensure_tables()
        with self._engine.begin() as conn:
            conn.execute(delete(t_ext_quotas).where(t_ext_quotas.c.provider_id == q.provider_id))
            conn.execute(
                t_ext_quotas.insert(),
                dict(
                    provider_id=q.provider_id,
                    quota_source=q.quota_source.value,
                    requests_made_total=q.requests_made_total,
                    requests_made_day=q.requests_made_day,
                    requests_made_month=q.requests_made_month,
                    daily_limit=q.daily_limit,
                    monthly_limit=q.monthly_limit,
                    rpm_limit=q.rpm_limit,
                    remaining_reported=q.remaining_reported,
                    reset_at=q.reset_at,
                    cooldown_until=q.cooldown_until,
                    circuit_state=q.circuit_state.value,
                    failure_streak=q.failure_streak,
                    updated_at=q.updated_at,
                ),
            )

    def load_quota_statuses(self) -> List[QuotaStatus]:
        self._ensure_tables()
        with self._engine.begin() as conn:
            rows = conn.execute(select(t_ext_quotas)).mappings().all()
        out: List[QuotaStatus] = []
        for r in rows:
            out.append(
                QuotaStatus(
                    provider_id=r["provider_id"],
                    quota_source=QuotaSourceType(r["quota_source"]),
                    requests_made_total=r["requests_made_total"],
                    requests_made_day=r["requests_made_day"],
                    requests_made_month=r["requests_made_month"],
                    daily_limit=r["daily_limit"],
                    monthly_limit=r["monthly_limit"],
                    rpm_limit=r["rpm_limit"],
                    remaining_reported=r["remaining_reported"],
                    reset_at=_ensure_utc(r["reset_at"]),
                    cooldown_until=_ensure_utc(r["cooldown_until"]),
                    circuit_state=CircuitState(r["circuit_state"]),
                    failure_streak=r["failure_streak"],
                    updated_at=_ensure_utc(r["updated_at"]) or datetime.now(timezone.utc),
                )
            )
        return out

    def save_cache_entry(self, entry: CacheEntry) -> None:
        self._ensure_tables()
        with self._engine.begin() as conn:
            conn.execute(delete(t_ext_cache).where(t_ext_cache.c.cache_key == entry.cache_key))
            conn.execute(
                t_ext_cache.insert(),
                dict(
                    cache_key=entry.cache_key,
                    provider_id=entry.provider_id,
                    query_type=entry.query_type.value,
                    normalized_query=entry.normalized_query,
                    data_category=entry.data_category.value,
                    payload_json=json.dumps(entry.payload, default=str),
                    retention_class=entry.retention_class.value,
                    hit_count=entry.hit_count,
                    created_at=entry.created_at,
                    expires_at=entry.expires_at,
                    purge_after=entry.purge_after,
                ),
            )

    def load_cache_entries(self) -> List[CacheEntry]:
        self._ensure_tables()
        with self._engine.begin() as conn:
            rows = conn.execute(select(t_ext_cache)).mappings().all()
        out: List[CacheEntry] = []
        for r in rows:
            out.append(
                CacheEntry(
                    cache_key=r["cache_key"],
                    provider_id=r["provider_id"],
                    query_type=QueryType(r["query_type"]),
                    normalized_query=r["normalized_query"],
                    data_category=ProviderCategory(r["data_category"]),
                    payload=json.loads(r["payload_json"]) if r["payload_json"] else {},
                    retention_class=CacheRetentionPolicy(r["retention_class"]),
                    hit_count=r["hit_count"],
                    created_at=_ensure_utc(r["created_at"]) or datetime.now(timezone.utc),
                    expires_at=_ensure_utc(r["expires_at"]) or datetime.now(timezone.utc),
                    purge_after=_ensure_utc(r["purge_after"]),
                )
            )
        return out

    def delete_cache_keys(self, keys: List[str]) -> int:
        if not keys:
            return 0
        self._ensure_tables()
        with self._engine.begin() as conn:
            res = conn.execute(delete(t_ext_cache).where(t_ext_cache.c.cache_key.in_(keys)))
            return int(res.rowcount or 0)

    def purge_cache_by_criteria(
        self,
        *,
        provider_id: Optional[str] = None,
        query_type: Optional[str] = None,
        normalized_query: Optional[str] = None,
    ) -> int:
        self._ensure_tables()
        stmt = delete(t_ext_cache)
        if provider_id:
            stmt = stmt.where(t_ext_cache.c.provider_id == provider_id)
        if query_type:
            stmt = stmt.where(t_ext_cache.c.query_type == query_type)
        if normalized_query:
            stmt = stmt.where(t_ext_cache.c.normalized_query == normalized_query.lower())
        with self._engine.begin() as conn:
            res = conn.execute(stmt)
            return int(res.rowcount or 0)

    def save_session(self, session: ExternalIntelSession) -> None:
        self._ensure_tables()
        with self._engine.begin() as conn:
            for tbl in (
                t_ext_snapshots,
                t_ext_disclosures,
                t_ext_conflicts,
                t_ext_correlations,
                t_ext_evidence,
                t_ext_records,
                t_ext_executions,
                t_ext_plans,
            ):
                conn.execute(delete(tbl).where(tbl.c.session_id == session.session_id))
            conn.execute(delete(t_ext_sessions).where(t_ext_sessions.c.session_id == session.session_id))

            conn.execute(
                t_ext_sessions.insert(),
                dict(
                    session_id=session.session_id,
                    target=session.target,
                    profile=session.profile,
                    status=session.status,
                    cancelled=bool(session.cancelled),
                    dry_run=bool(session.dry_run),
                    config_json=session.config.model_dump_json(),
                    metrics_json=json.dumps(session.summary_counts),
                    warnings_json=json.dumps(session.warnings),
                    created_at=session.created_at,
                    completed_at=session.completed_at,
                ),
            )

            if session.plan is not None:
                p = session.plan
                conn.execute(
                    t_ext_plans.insert(),
                    dict(
                        plan_id=p.plan_id,
                        session_id=session.session_id,
                        target=p.target,
                        query_type=p.query_type.value,
                        dry_run=bool(p.dry_run),
                        expected_calls=p.expected_calls,
                        cache_hits=p.cache_hits,
                        selected_providers_json=json.dumps([i.model_dump(mode="json") for i in p.items if i.selected]),
                        skipped_providers_json=json.dumps([i.model_dump(mode="json") for i in p.items if not i.selected]),
                        disclosure_warnings_json=json.dumps(p.disclosure_warnings),
                        created_at=p.created_at,
                    ),
                )

            if session.executions:
                conn.execute(
                    t_ext_executions.insert(),
                    [
                        dict(
                            exec_id=ex.exec_id,
                            session_id=session.session_id,
                            provider_id=ex.provider_id,
                            query_type=ex.query_type.value,
                            query_value=ex.query_value,
                            status=ex.status,
                            cache_hit=bool(ex.cache_hit),
                            http_status=ex.http_status,
                            latency_ms=ex.latency_ms,
                            attempts=ex.attempts,
                            error_message=ex.error_message,
                            executed_at=ex.executed_at,
                        )
                        for ex in session.executions
                    ],
                )

            rids = {r.result_id for r in session.results}
            if session.results:
                conn.execute(
                    t_ext_records.insert(),
                    [
                        dict(
                            result_id=r.result_id,
                            session_id=session.session_id,
                            provider_id=r.provider_id,
                            provider_name=r.provider_name,
                            api_version=r.api_version,
                            query_type=r.query_type.value,
                            query_identifier=r.query_identifier,
                            data_category=r.data_category.value,
                            normalized_entity=r.normalized_entity,
                            original_entity_ref=r.original_entity_ref,
                            attributes_json=json.dumps(r.attributes, default=str),
                            provider_confidence_raw=r.provider_confidence_raw,
                            provider_confidence_semantics=r.provider_confidence_semantics,
                            source_url=r.source_url,
                            cache_status=r.cache_status,
                            transformation_version=r.transformation_version,
                            limitations=r.limitations,
                            observed_at=r.observed_at,
                            retrieved_at=r.retrieved_at,
                            expires_at=r.expires_at,
                        )
                        for r in session.results
                    ],
                )

            valid_ev = [e for e in session.evidence if e.result_id in rids]
            if valid_ev:
                conn.execute(
                    t_ext_evidence.insert(),
                    [
                        dict(
                            evidence_id=e.evidence_id,
                            session_id=session.session_id,
                            result_id=e.result_id,
                            provider_id=e.provider_id,
                            source_category=e.source_category.value,
                            query_summary=e.query_summary,
                            raw_reference=e.raw_reference,
                            raw_retained_excerpt=e.raw_retained_excerpt,
                            retention_policy=e.retention_policy.value,
                            authorization_context=e.authorization_context,
                            recorded_at=e.recorded_at,
                        )
                        for e in valid_ev
                    ],
                )

            if session.correlations:
                conn.execute(
                    t_ext_correlations.insert(),
                    [
                        dict(
                            corr_id=c.corr_id,
                            session_id=session.session_id,
                            target=c.target,
                            correlation_domain=c.correlation_domain,
                            entity_value=c.entity_value,
                            native_stage=c.native_stage,
                            native_summary=c.native_summary,
                            external_provider_id=c.external_provider_id,
                            result_id=c.result_id,
                            agreement_state=c.agreement_state,
                            notes=c.notes,
                            created_at=c.created_at,
                        )
                        for c in session.correlations
                    ],
                )

            if session.conflicts:
                conn.execute(
                    t_ext_conflicts.insert(),
                    [
                        dict(
                            conflict_id=cf.conflict_id,
                            session_id=session.session_id,
                            entity_key=cf.entity_key,
                            conflict_kind=cf.conflict_kind.value,
                            source_a=cf.source_a,
                            detail_a=cf.detail_a,
                            source_b=cf.source_b,
                            detail_b=cf.detail_b,
                            resolution_note=cf.resolution_note,
                            created_at=cf.created_at,
                        )
                        for cf in session.conflicts
                    ],
                )

            if session.disclosures:
                conn.execute(
                    t_ext_disclosures.insert(),
                    [
                        dict(
                            disclosure_id=d.disclosure_id,
                            session_id=session.session_id,
                            provider_id=d.provider_id,
                            submitted_identifier=d.submitted_identifier,
                            identifier_kind=d.identifier_kind,
                            confirmed_by_operator=bool(d.confirmed_by_operator),
                            retention_warning=d.retention_warning,
                            quota_impact_note=d.quota_impact_note,
                            blocked=bool(d.blocked),
                            block_reason=d.block_reason,
                            created_at=d.created_at,
                        )
                        for d in session.disclosures
                    ],
                )

            if session.snapshots:
                conn.execute(
                    t_ext_snapshots.insert(),
                    [
                        dict(
                            snapshot_id=sn.snapshot_id,
                            session_id=session.session_id,
                            target=sn.target,
                            canonical_key=sn.canonical_key,
                            schema_version=sn.schema_version,
                            content_sha256=sn.content_sha256,
                            total_results=sn.total_results,
                            digest_json=json.dumps(sn.digest, default=str),
                            created_at=sn.created_at,
                        )
                        for sn in session.snapshots
                    ],
                )

    def load_session(self, session_id: str) -> Optional[ExternalIntelSession]:
        self._ensure_tables()
        with self._engine.begin() as conn:
            srow = conn.execute(select(t_ext_sessions).where(t_ext_sessions.c.session_id == session_id)).mappings().first()
            if srow is None:
                return None

            prow = conn.execute(select(t_ext_plans).where(t_ext_plans.c.session_id == session_id)).mappings().first()
            plan_obj: Optional[QueryPlan] = None
            if prow is not None:
                sel = json.loads(prow["selected_providers_json"]) if prow["selected_providers_json"] else []
                skp = json.loads(prow["skipped_providers_json"]) if prow["skipped_providers_json"] else []
                plan_obj = QueryPlan(
                    plan_id=prow["plan_id"],
                    session_id=prow["session_id"],
                    target=prow["target"],
                    query_type=QueryType(prow["query_type"]),
                    dry_run=bool(prow["dry_run"]),
                    expected_calls=prow["expected_calls"],
                    cache_hits=prow["cache_hits"],
                    items=[QueryPlanItem.model_validate(x) for x in sel + skp],
                    disclosure_warnings=json.loads(prow["disclosure_warnings_json"]) if prow["disclosure_warnings_json"] else [],
                    created_at=_ensure_utc(prow["created_at"]) or datetime.now(timezone.utc),
                )

            executions = [
                QueryExecutionRecord(
                    exec_id=r["exec_id"],
                    session_id=r["session_id"],
                    provider_id=r["provider_id"],
                    query_type=QueryType(r["query_type"]),
                    query_value=r["query_value"],
                    status=r["status"],
                    cache_hit=bool(r["cache_hit"]),
                    http_status=r["http_status"],
                    latency_ms=float(r["latency_ms"]),
                    attempts=r["attempts"],
                    error_message=r["error_message"],
                    executed_at=_ensure_utc(r["executed_at"]) or datetime.now(timezone.utc),
                )
                for r in conn.execute(select(t_ext_executions).where(t_ext_executions.c.session_id == session_id)).mappings()
            ]

            results = [
                ExternalIntelResult(
                    result_id=r["result_id"],
                    session_id=r["session_id"],
                    provider_id=r["provider_id"],
                    provider_name=r["provider_name"],
                    api_version=r["api_version"],
                    query_type=QueryType(r["query_type"]),
                    query_identifier=r["query_identifier"],
                    data_category=ProviderCategory(r["data_category"]),
                    normalized_entity=r["normalized_entity"],
                    original_entity_ref=r["original_entity_ref"],
                    attributes=json.loads(r["attributes_json"]) if r["attributes_json"] else {},
                    provider_confidence_raw=r["provider_confidence_raw"],
                    provider_confidence_semantics=r["provider_confidence_semantics"],
                    source_url=r["source_url"],
                    cache_status=r["cache_status"],
                    transformation_version=r["transformation_version"],
                    limitations=r["limitations"],
                    observed_at=_ensure_utc(r["observed_at"]),
                    retrieved_at=_ensure_utc(r["retrieved_at"]) or datetime.now(timezone.utc),
                    expires_at=_ensure_utc(r["expires_at"]),
                )
                for r in conn.execute(select(t_ext_records).where(t_ext_records.c.session_id == session_id)).mappings()
            ]

            evidence = [
                ExternalEvidenceRecord(
                    evidence_id=r["evidence_id"],
                    session_id=r["session_id"],
                    result_id=r["result_id"],
                    provider_id=r["provider_id"],
                    source_category=ProviderCategory(r["source_category"]),
                    query_summary=r["query_summary"],
                    raw_reference=r["raw_reference"],
                    raw_retained_excerpt=r["raw_retained_excerpt"],
                    retention_policy=CacheRetentionPolicy(r["retention_policy"]),
                    authorization_context=r["authorization_context"],
                    recorded_at=_ensure_utc(r["recorded_at"]) or datetime.now(timezone.utc),
                )
                for r in conn.execute(select(t_ext_evidence).where(t_ext_evidence.c.session_id == session_id)).mappings()
            ]

            correlations = [
                ExternalCorrelationRecord(
                    corr_id=r["corr_id"],
                    session_id=r["session_id"],
                    target=r["target"],
                    correlation_domain=r["correlation_domain"],
                    entity_value=r["entity_value"],
                    native_stage=r["native_stage"],
                    native_summary=r["native_summary"],
                    external_provider_id=r["external_provider_id"],
                    result_id=r["result_id"],
                    agreement_state=r["agreement_state"],
                    notes=r["notes"],
                    created_at=_ensure_utc(r["created_at"]) or datetime.now(timezone.utc),
                )
                for r in conn.execute(select(t_ext_correlations).where(t_ext_correlations.c.session_id == session_id)).mappings()
            ]

            conflicts = [
                ExternalConflictRecord(
                    conflict_id=r["conflict_id"],
                    session_id=r["session_id"],
                    entity_key=r["entity_key"],
                    conflict_kind=ConflictKind(r["conflict_kind"]),
                    source_a=r["source_a"],
                    detail_a=r["detail_a"],
                    source_b=r["source_b"],
                    detail_b=r["detail_b"],
                    resolution_note=r["resolution_note"],
                    created_at=_ensure_utc(r["created_at"]) or datetime.now(timezone.utc),
                )
                for r in conn.execute(select(t_ext_conflicts).where(t_ext_conflicts.c.session_id == session_id)).mappings()
            ]

            disclosures = [
                PrivacyDisclosureRecord(
                    disclosure_id=r["disclosure_id"],
                    session_id=r["session_id"],
                    provider_id=r["provider_id"],
                    submitted_identifier=r["submitted_identifier"],
                    identifier_kind=r["identifier_kind"],
                    confirmed_by_operator=bool(r["confirmed_by_operator"]),
                    retention_warning=r["retention_warning"],
                    quota_impact_note=r["quota_impact_note"],
                    blocked=bool(r["blocked"]),
                    block_reason=r["block_reason"],
                    created_at=_ensure_utc(r["created_at"]) or datetime.now(timezone.utc),
                )
                for r in conn.execute(select(t_ext_disclosures).where(t_ext_disclosures.c.session_id == session_id)).mappings()
            ]

            snapshots = [
                ExternalSnapshot(
                    snapshot_id=r["snapshot_id"],
                    session_id=r["session_id"],
                    target=r["target"],
                    canonical_key=r["canonical_key"],
                    schema_version=r["schema_version"],
                    content_sha256=r["content_sha256"],
                    total_results=r["total_results"],
                    digest=json.loads(r["digest_json"]) if r["digest_json"] else {},
                    created_at=_ensure_utc(r["created_at"]) or datetime.now(timezone.utc),
                )
                for r in conn.execute(select(t_ext_snapshots).where(t_ext_snapshots.c.session_id == session_id)).mappings()
            ]

        return ExternalIntelSession(
            session_id=srow["session_id"],
            target=srow["target"],
            profile=srow["profile"],
            status=srow["status"],
            cancelled=bool(srow["cancelled"]),
            dry_run=bool(srow["dry_run"]),
            config=ExternalIntelConfig.model_validate_json(srow["config_json"]) if srow["config_json"] else ExternalIntelConfig(),
            plan=plan_obj,
            executions=executions,
            results=results,
            evidence=evidence,
            correlations=correlations,
            conflicts=conflicts,
            disclosures=disclosures,
            snapshots=snapshots,
            warnings=json.loads(srow["warnings_json"]) if srow["warnings_json"] else [],
            created_at=_ensure_utc(srow["created_at"]) or datetime.now(timezone.utc),
            completed_at=_ensure_utc(srow["completed_at"]),
        )

    def list_sessions(self, *, target: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        self._ensure_tables()
        stmt = select(t_ext_sessions).order_by(desc(t_ext_sessions.c.created_at)).limit(limit)
        if target:
            stmt = stmt.where(t_ext_sessions.c.target == target.strip().lower())
        with self._engine.begin() as conn:
            rows = conn.execute(stmt).mappings().all()
        out: List[Dict[str, Any]] = []
        for r in rows:
            out.append(
                {
                    "session_id": r["session_id"],
                    "target": r["target"],
                    "profile": r["profile"],
                    "status": r["status"],
                    "cancelled": bool(r["cancelled"]),
                    "dry_run": bool(r["dry_run"]),
                    "metrics": json.loads(r["metrics_json"]) if r["metrics_json"] else {},
                    "created_at": (_ensure_utc(r["created_at"]) or datetime.now(timezone.utc)).isoformat(),
                    "completed_at": _ensure_utc(r["completed_at"]).isoformat() if r["completed_at"] else None,
                }
            )
        return out

    def delete_session(self, session_id: str) -> bool:
        self._ensure_tables()
        with self._engine.begin() as conn:
            res = conn.execute(delete(t_ext_sessions).where(t_ext_sessions.c.session_id == session_id))
            return int(res.rowcount or 0) > 0

    def load_snapshot(self, snapshot_id: str) -> Optional[ExternalSnapshot]:
        self._ensure_tables()
        with self._engine.begin() as conn:
            r = conn.execute(select(t_ext_snapshots).where(t_ext_snapshots.c.snapshot_id == snapshot_id)).mappings().first()
        if r is None:
            return None
        return ExternalSnapshot(
            snapshot_id=r["snapshot_id"],
            session_id=r["session_id"],
            target=r["target"],
            canonical_key=r["canonical_key"],
            schema_version=r["schema_version"],
            content_sha256=r["content_sha256"],
            total_results=r["total_results"],
            digest=json.loads(r["digest_json"]) if r["digest_json"] else {},
            created_at=_ensure_utc(r["created_at"]) or datetime.now(timezone.utc),
        )

    def get_latest_snapshot(self, target: str, *, exclude_session_id: Optional[str] = None) -> Optional[ExternalSnapshot]:
        self._ensure_tables()
        stmt = select(t_ext_snapshots).where(t_ext_snapshots.c.target == target.strip().lower()).order_by(desc(t_ext_snapshots.c.created_at))
        if exclude_session_id:
            stmt = stmt.where(t_ext_snapshots.c.session_id != exclude_session_id)
        with self._engine.begin() as conn:
            r = conn.execute(stmt.limit(1)).mappings().first()
        if r is None:
            return None
        return ExternalSnapshot(
            snapshot_id=r["snapshot_id"],
            session_id=r["session_id"],
            target=r["target"],
            canonical_key=r["canonical_key"],
            schema_version=r["schema_version"],
            content_sha256=r["content_sha256"],
            total_results=r["total_results"],
            digest=json.loads(r["digest_json"]) if r["digest_json"] else {},
            created_at=_ensure_utc(r["created_at"]) or datetime.now(timezone.utc),
        )

    def save_changes(self, changes: List[ExternalChangeRecord]) -> None:
        if not changes:
            return
        self._ensure_tables()
        with self._engine.begin() as conn:
            conn.execute(
                t_ext_changes.insert(),
                [
                    dict(
                        change_id=c.change_id,
                        baseline_snapshot_id=c.baseline_snapshot_id,
                        current_snapshot_id=c.current_snapshot_id,
                        target=c.target,
                        subject_identity=c.subject_identity,
                        change_type=c.change_type.value,
                        field_changed=c.field_changed,
                        before_summary=c.before_summary,
                        after_summary=c.after_summary,
                        created_at=c.created_at,
                    )
                    for c in changes
                ],
            )
