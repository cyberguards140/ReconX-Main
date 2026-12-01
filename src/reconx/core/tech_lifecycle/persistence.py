"""
ReconX Stage 41 — SQLite FK-Safe Persistence Across All 12 `tl_*` Tables.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional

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
from reconx.core.tech_lifecycle.models import (
    ConflictKind,
    DataFreshnessClass,
    DateConfidenceLevel,
    LifecycleChangeRecord,
    LifecycleChangeType,
    LifecycleConflictRecord,
    LifecycleEvaluation,
    LifecyclePolicyBranch,
    LifecycleSnapshot,
    LifecycleStatus,
    NormalizedVersionDetail,
    RefreshHistoryRecord,
    ReleaseChannel,
    ReleaseHistoryRecord,
    SourceProvenanceRecord,
    TechLifecycleCategory,
    TechLifecycleConfig,
    TechLifecycleSession,
    VendorProductRecord,
    VersionComparisonOutcome,
    VersionFormat,
    VersionIdentificationConfidence,
    VersionObservationRecord,
)


TL_METADATA = MetaData()

t_tl_sessions = Table(
    "tl_sessions",
    TL_METADATA,
    Column("session_id", String(64), primary_key=True),
    Column("target", String(512), nullable=False),
    Column("profile", String(64), nullable=False),
    Column("status", String(32), nullable=False),
    Column("cancelled", Boolean, nullable=False),
    Column("dry_run", Boolean, nullable=False),
    Column("as_of_date", String(32), nullable=True),
    Column("config_json", Text, nullable=True),
    Column("metrics_json", Text, nullable=True),
    Column("warnings_json", Text, nullable=True),
    Column("refreshed_sources_json", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("completed_at", DateTime(timezone=True), nullable=True),
)

t_tl_vp = Table(
    "tl_vendors_products",
    TL_METADATA,
    Column("product_id", String(128), primary_key=True),
    Column("canonical_name", String(256), nullable=False),
    Column("product_name", String(256), nullable=False),
    Column("vendor_name", String(256), nullable=False),
    Column("product_family", String(128), nullable=True),
    Column("category", String(64), nullable=False),
    Column("aliases_json", Text, nullable=True),
    Column("website", String(512), nullable=True),
    Column("docs_url", String(512), nullable=True),
    Column("release_notes_url", String(512), nullable=True),
    Column("lifecycle_policy_url", String(512), nullable=True),
    Column("advisory_url", String(512), nullable=True),
    Column("versioning_scheme", String(64), nullable=False),
    Column("channels_json", Text, nullable=True),
    Column("provider_ids_json", Text, nullable=True),
    Column("catalogue_source", String(128), nullable=False),
    Column("last_verified_at", DateTime(timezone=True), nullable=False),
)

t_tl_rel = Table(
    "tl_release_records",
    TL_METADATA,
    Column("release_rec_id", String(64), primary_key=True),
    Column("product_id", String(128), ForeignKey("tl_vendors_products.product_id", ondelete="CASCADE"), nullable=False),
    Column("version_str", String(128), nullable=False),
    Column("channel", String(64), nullable=False),
    Column("release_date", String(32), nullable=True),
    Column("is_maintenance", Boolean, nullable=False),
    Column("is_security_only", Boolean, nullable=False),
    Column("branch", String(64), nullable=True),
    Column("deprecated_branch", Boolean, nullable=False),
    Column("release_notes_summary", Text, nullable=True),
    Column("source_name", String(128), nullable=False),
    Column("source_url", String(512), nullable=True),
    Column("confidence_level", String(64), nullable=False),
    Column("collected_at", DateTime(timezone=True), nullable=False),
)

t_tl_pol = Table(
    "tl_lifecycle_policies",
    TL_METADATA,
    Column("policy_id", String(128), primary_key=True),
    Column("product_id", String(128), ForeignKey("tl_vendors_products.product_id", ondelete="CASCADE"), nullable=False),
    Column("branch_cycle", String(64), nullable=False),
    Column("lifecycle_status", String(64), nullable=False),
    Column("initial_release_date", String(32), nullable=True),
    Column("ga_date", String(32), nullable=True),
    Column("standard_support_start", String(32), nullable=True),
    Column("standard_support_end", String(32), nullable=True),
    Column("maintenance_support_end", String(32), nullable=True),
    Column("security_support_end", String(32), nullable=True),
    Column("extended_support_end", String(32), nullable=True),
    Column("eol_announced_date", String(32), nullable=True),
    Column("eol_effective_date", String(32), nullable=True),
    Column("extended_maintenance_available", Boolean, nullable=False),
    Column("latest_branch_release", String(128), nullable=True),
    Column("latest_release_date", String(32), nullable=True),
    Column("date_confidence", String(64), nullable=False),
    Column("date_source", String(128), nullable=False),
    Column("vendor_terminology", String(128), nullable=True),
    Column("collected_at", DateTime(timezone=True), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=True),
)

t_tl_obs = Table(
    "tl_version_observations",
    TL_METADATA,
    Column("obs_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("tl_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("application", String(512), nullable=False),
    Column("raw_tech_name", String(256), nullable=False),
    Column("product_id", String(128), nullable=True),
    Column("canonical_name", String(256), nullable=False),
    Column("category", String(64), nullable=False),
    Column("raw_version", String(256), nullable=True),
    Column("normalized_version", String(256), nullable=True),
    Column("major", Integer, nullable=True),
    Column("minor", Integer, nullable=True),
    Column("patch", Integer, nullable=True),
    Column("build_or_revision", String(128), nullable=True),
    Column("release_channel", String(64), nullable=False),
    Column("version_format", String(64), nullable=False),
    Column("parsing_result", String(64), nullable=False),
    Column("parsing_confidence", Float, nullable=False),
    Column("version_id_confidence", String(64), nullable=False),
    Column("normalization_method", String(128), nullable=False),
    Column("source_stage", String(64), nullable=False),
    Column("source_location", String(512), nullable=True),
    Column("observed_at", DateTime(timezone=True), nullable=False),
)

t_tl_eval = Table(
    "tl_lifecycle_evaluations",
    TL_METADATA,
    Column("eval_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("tl_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("obs_id", String(64), ForeignKey("tl_version_observations.obs_id", ondelete="CASCADE"), nullable=False),
    Column("product_id", String(128), nullable=True),
    Column("policy_id", String(128), nullable=True),
    Column("lifecycle_status", String(64), nullable=False),
    Column("tech_confidence", Float, nullable=False),
    Column("version_confidence", Float, nullable=False),
    Column("lifecycle_confidence", Float, nullable=False),
    Column("freshness_state", String(32), nullable=False),
    Column("comparison_result", String(64), nullable=False),
    Column("latest_known_release", String(128), nullable=True),
    Column("latest_supported_release", String(128), nullable=True),
    Column("latest_security_release", String(128), nullable=True),
    Column("eol_date", String(32), nullable=True),
    Column("support_end_date", String(32), nullable=True),
    Column("advisory_present", Boolean, nullable=False),
    Column("advisory_refs_json", Text, nullable=True),
    Column("vulnerability_status", String(64), nullable=False),
    Column("explanation", Text, nullable=False),
    Column("unknown_fields_json", Text, nullable=True),
    Column("has_conflict", Boolean, nullable=False),
    Column("evaluated_at", DateTime(timezone=True), nullable=False),
)

t_tl_prov = Table(
    "tl_source_provenance",
    TL_METADATA,
    Column("prov_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("tl_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("eval_id", String(64), ForeignKey("tl_lifecycle_evaluations.eval_id", ondelete="CASCADE"), nullable=False),
    Column("source_type", String(64), nullable=False),
    Column("source_name", String(128), nullable=False),
    Column("source_url", String(512), nullable=True),
    Column("external_provider_id", String(64), nullable=True),
    Column("confidence_level", String(64), nullable=False),
    Column("date_confidence", String(64), nullable=True),
    Column("raw_excerpt", Text, nullable=True),
    Column("fetched_at", DateTime(timezone=True), nullable=False),
)

t_tl_conf = Table(
    "tl_conflicts",
    TL_METADATA,
    Column("conflict_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("tl_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("eval_id", String(64), nullable=True),
    Column("product_id", String(128), nullable=False),
    Column("conflict_kind", String(64), nullable=False),
    Column("source_a", String(128), nullable=False),
    Column("detail_a", Text, nullable=False),
    Column("source_b", String(128), nullable=False),
    Column("detail_b", Text, nullable=False),
    Column("resolution_note", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_tl_snap = Table(
    "tl_snapshots",
    TL_METADATA,
    Column("snapshot_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("tl_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("target", String(512), nullable=False),
    Column("canonical_key", String(128), nullable=False),
    Column("schema_version", String(32), nullable=False),
    Column("content_sha256", String(64), nullable=False),
    Column("total_evaluated", Integer, nullable=False),
    Column("digest_json", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_tl_chg = Table(
    "tl_historical_changes",
    TL_METADATA,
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

t_tl_ref = Table(
    "tl_refresh_history",
    TL_METADATA,
    Column("refresh_id", String(64), primary_key=True),
    Column("source_id", String(128), nullable=False),
    Column("scope", String(256), nullable=False),
    Column("status", String(32), nullable=False),
    Column("items_updated", Integer, nullable=False),
    Column("freshness_ttl_seconds", Integer, nullable=False),
    Column("cache_hit", Boolean, nullable=False),
    Column("error_message", Text, nullable=True),
    Column("refreshed_at", DateTime(timezone=True), nullable=False),
    Column("next_refresh_due_at", DateTime(timezone=True), nullable=True),
)

t_tl_imp = Table(
    "tl_dataset_imports",
    TL_METADATA,
    Column("import_id", String(64), primary_key=True),
    Column("source_label", String(256), nullable=False),
    Column("file_hash_sha256", String(64), nullable=False),
    Column("products_count", Integer, nullable=False),
    Column("policies_count", Integer, nullable=False),
    Column("imported_at", DateTime(timezone=True), nullable=False),
)


def _utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _enable_sqlite_fk(engine: Engine) -> None:
    if engine.dialect.name != "sqlite":
        return

    @event.listens_for(engine, "connect")
    def _fk(dbapi_connection, _rec) -> None:
        cur = dbapi_connection.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()


class TechLifecycleRepository:
    """FK-safe batched SQLite repository across all 12 `tl_*` tables."""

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
            TL_METADATA.create_all(self._engine, checkfirst=True)
            self._ready = True

    def sync_catalogue(
        self,
        products: List[VendorProductRecord],
        policies: List[LifecyclePolicyBranch],
        releases: List[ReleaseHistoryRecord],
    ) -> None:
        self._ensure_tables()
        with self._engine.begin() as conn:
            existing_p = {r[0] for r in conn.execute(select(t_tl_vp.c.product_id)).fetchall()}
            to_ins_p = []
            for p in products:
                vals = dict(
                    canonical_name=p.canonical_name,
                    product_name=p.product_name,
                    vendor_name=p.vendor_name,
                    product_family=p.product_family,
                    category=p.category.value,
                    aliases_json=json.dumps(p.aliases),
                    website=p.official_website,
                    docs_url=p.official_docs_url,
                    release_notes_url=p.release_notes_url,
                    lifecycle_policy_url=p.lifecycle_policy_url,
                    advisory_url=p.security_advisory_url,
                    versioning_scheme=p.versioning_scheme,
                    channels_json=json.dumps([c.value for c in p.supported_channels]),
                    provider_ids_json=json.dumps(p.provider_identifiers),
                    catalogue_source=p.catalogue_source,
                    last_verified_at=p.last_verified_at,
                )
                if p.product_id in existing_p:
                    conn.execute(t_tl_vp.update().where(t_tl_vp.c.product_id == p.product_id).values(**vals))
                else:
                    vals["product_id"] = p.product_id
                    to_ins_p.append(vals)
            if to_ins_p:
                conn.execute(t_tl_vp.insert(), to_ins_p)

            valid_pids = existing_p | {v["product_id"] for v in to_ins_p}
            existing_pol = {
                (r[0], r[1], r[2])
                for r in conn.execute(select(t_tl_pol.c.product_id, t_tl_pol.c.branch_cycle, t_tl_pol.c.date_source)).fetchall()
            }
            for pol in policies:
                if pol.product_id not in valid_pids:
                    continue
                k = (pol.product_id, pol.branch_cycle, pol.date_source)
                if k in existing_pol:
                    conn.execute(
                        t_tl_pol.delete().where(
                            (t_tl_pol.c.product_id == pol.product_id)
                            & (t_tl_pol.c.branch_cycle == pol.branch_cycle)
                            & (t_tl_pol.c.date_source == pol.date_source)
                        )
                    )
                conn.execute(
                    t_tl_pol.insert(),
                    dict(
                        policy_id=pol.policy_id,
                        product_id=pol.product_id,
                        branch_cycle=pol.branch_cycle,
                        lifecycle_status=pol.lifecycle_status.value,
                        initial_release_date=pol.initial_release_date,
                        ga_date=pol.ga_date,
                        standard_support_start=pol.standard_support_start,
                        standard_support_end=pol.standard_support_end,
                        maintenance_support_end=pol.maintenance_support_end,
                        security_support_end=pol.security_support_end,
                        extended_support_end=pol.extended_support_end,
                        eol_announced_date=pol.eol_announced_date,
                        eol_effective_date=pol.eol_effective_date,
                        extended_maintenance_available=bool(pol.extended_maintenance_available),
                        latest_branch_release=pol.latest_branch_release,
                        latest_release_date=pol.latest_release_date,
                        date_confidence=pol.date_confidence.value,
                        date_source=pol.date_source,
                        vendor_terminology=pol.vendor_terminology,
                        collected_at=pol.collected_at,
                        expires_at=pol.expires_at,
                    ),
                )

            existing_rel = {
                (r[0], r[1], r[2])
                for r in conn.execute(select(t_tl_rel.c.product_id, t_tl_rel.c.version_str, t_tl_rel.c.source_name)).fetchall()
            }
            new_rels = [
                dict(
                    release_rec_id=rel.release_rec_id,
                    product_id=rel.product_id,
                    version_str=rel.version_str,
                    channel=rel.channel.value,
                    release_date=rel.release_date,
                    is_maintenance=bool(rel.is_maintenance),
                    is_security_only=bool(rel.is_security_only),
                    branch=rel.branch,
                    deprecated_branch=bool(rel.deprecated_branch),
                    release_notes_summary=rel.release_notes_summary,
                    source_name=rel.source_name,
                    source_url=rel.source_url,
                    confidence_level=rel.confidence_level.value,
                    collected_at=rel.collected_at,
                )
                for rel in releases
                if rel.product_id in valid_pids and (rel.product_id, rel.version_str, rel.source_name) not in existing_rel
            ]
            if new_rels:
                conn.execute(t_tl_rel.insert(), new_rels)

    def save_session(self, session: TechLifecycleSession) -> None:
        self._ensure_tables()
        with self._engine.begin() as conn:
            for tbl in (t_tl_snap, t_tl_conf, t_tl_prov, t_tl_eval, t_tl_obs):
                conn.execute(delete(tbl).where(tbl.c.session_id == session.session_id))
            conn.execute(delete(t_tl_sessions).where(t_tl_sessions.c.session_id == session.session_id))

            conn.execute(
                t_tl_sessions.insert(),
                dict(
                    session_id=session.session_id,
                    target=session.target,
                    profile=session.profile,
                    status=session.status,
                    cancelled=bool(session.cancelled),
                    dry_run=bool(session.dry_run),
                    as_of_date=session.as_of_date,
                    config_json=session.config.model_dump_json(),
                    metrics_json=json.dumps(session.summary_counts),
                    warnings_json=json.dumps(session.warnings),
                    refreshed_sources_json=json.dumps(session.refreshed_sources),
                    created_at=session.created_at,
                    completed_at=session.completed_at,
                ),
            )

            if session.observations:
                conn.execute(
                    t_tl_obs.insert(),
                    [
                        dict(
                            obs_id=o.obs_id,
                            session_id=session.session_id,
                            application=o.application,
                            raw_tech_name=o.raw_tech_name,
                            product_id=o.product_id,
                            canonical_name=o.canonical_name,
                            category=o.category.value,
                            raw_version=o.detail.original_version,
                            normalized_version=o.detail.normalized_version,
                            major=o.detail.major,
                            minor=o.detail.minor,
                            patch=o.detail.patch,
                            build_or_revision=o.detail.build_or_revision,
                            release_channel=o.detail.release_channel.value,
                            version_format=o.detail.version_format.value,
                            parsing_result=o.detail.parsing_result,
                            parsing_confidence=o.detail.parsing_confidence,
                            version_id_confidence=o.detail.version_id_confidence.value,
                            normalization_method=o.detail.normalization_method,
                            source_stage=o.source_stage,
                            source_location=o.source_location,
                            observed_at=o.observed_at,
                        )
                        for o in session.observations
                    ],
                )

            obs_ids = {o.obs_id for o in session.observations}
            valid_evals = [e for e in session.evaluations if e.obs_id in obs_ids]
            if valid_evals:
                conn.execute(
                    t_tl_eval.insert(),
                    [
                        dict(
                            eval_id=e.eval_id,
                            session_id=session.session_id,
                            obs_id=e.obs_id,
                            product_id=e.product_id,
                            policy_id=e.policy_id,
                            lifecycle_status=e.lifecycle_status.value,
                            tech_confidence=e.tech_detection_confidence,
                            version_confidence=e.version_identification_confidence,
                            lifecycle_confidence=e.lifecycle_data_confidence,
                            freshness_state=e.freshness_state,
                            comparison_result=e.comparison_result.value,
                            latest_known_release=e.latest_known_release,
                            latest_supported_release=e.latest_supported_release,
                            latest_security_release=e.latest_security_release,
                            eol_date=e.eol_date,
                            support_end_date=e.standard_support_end,
                            advisory_present=bool(e.advisory_present),
                            advisory_refs_json=json.dumps(e.advisory_refs),
                            vulnerability_status=e.vulnerability_status,
                            explanation=e.explanation,
                            unknown_fields_json=json.dumps(e.unknown_fields),
                            has_conflict=bool(e.has_conflict),
                            evaluated_at=e.evaluated_at,
                        )
                        for e in valid_evals
                    ],
                )

            eval_ids = {e.eval_id for e in valid_evals}
            valid_provs = [p for p in session.provenance if p.eval_id in eval_ids]
            if valid_provs:
                conn.execute(
                    t_tl_prov.insert(),
                    [
                        dict(
                            prov_id=p.prov_id,
                            session_id=session.session_id,
                            eval_id=p.eval_id,
                            source_type=p.source_type,
                            source_name=p.source_name,
                            source_url=p.source_url,
                            external_provider_id=p.external_provider_id,
                            confidence_level=p.confidence_level,
                            date_confidence=p.date_confidence,
                            raw_excerpt=p.raw_excerpt,
                            fetched_at=p.fetched_at,
                        )
                        for p in valid_provs
                    ],
                )

            if session.conflicts:
                conn.execute(
                    t_tl_conf.insert(),
                    [
                        dict(
                            conflict_id=c.conflict_id,
                            session_id=session.session_id,
                            eval_id=c.eval_id,
                            product_id=c.product_id,
                            conflict_kind=c.conflict_kind.value,
                            source_a=c.source_a,
                            detail_a=c.detail_a,
                            source_b=c.source_b,
                            detail_b=c.detail_b,
                            resolution_note=c.resolution_note,
                            created_at=c.created_at,
                        )
                        for c in session.conflicts
                    ],
                )

            if session.snapshots:
                conn.execute(
                    t_tl_snap.insert(),
                    [
                        dict(
                            snapshot_id=sn.snapshot_id,
                            session_id=session.session_id,
                            target=sn.target,
                            canonical_key=sn.canonical_key,
                            schema_version=sn.schema_version,
                            content_sha256=sn.content_sha256,
                            total_evaluated=sn.total_evaluated,
                            digest_json=json.dumps(sn.digest, default=str),
                            created_at=sn.created_at,
                        )
                        for sn in session.snapshots
                    ],
                )

    def load_session(self, session_id: str) -> Optional[TechLifecycleSession]:
        self._ensure_tables()
        with self._engine.begin() as conn:
            sr = conn.execute(select(t_tl_sessions).where(t_tl_sessions.c.session_id == session_id)).mappings().first()
            if sr is None:
                return None

            obs = [
                VersionObservationRecord(
                    obs_id=r["obs_id"],
                    session_id=r["session_id"],
                    application=r["application"],
                    raw_tech_name=r["raw_tech_name"],
                    product_id=r["product_id"],
                    canonical_name=r["canonical_name"],
                    category=TechLifecycleCategory(r["category"]),
                    detail=NormalizedVersionDetail(
                        original_version=r["raw_version"],
                        normalized_version=r["normalized_version"],
                        major=r["major"],
                        minor=r["minor"],
                        patch=r["patch"],
                        build_or_revision=r["build_or_revision"],
                        release_channel=ReleaseChannel(r["release_channel"]),
                        version_format=VersionFormat(r["version_format"]),
                        parsing_result=r["parsing_result"],
                        parsing_confidence=float(r["parsing_confidence"]),
                        version_id_confidence=VersionIdentificationConfidence(r["version_id_confidence"]),
                        normalization_method=r["normalization_method"],
                    ),
                    source_stage=r["source_stage"],
                    source_location=r["source_location"],
                    observed_at=_utc(r["observed_at"]) or datetime.now(timezone.utc),
                )
                for r in conn.execute(select(t_tl_obs).where(t_tl_obs.c.session_id == session_id)).mappings()
            ]
            obs_by_id = {o.obs_id: o for o in obs}

            provs = [
                SourceProvenanceRecord(
                    prov_id=r["prov_id"],
                    session_id=r["session_id"],
                    eval_id=r["eval_id"],
                    source_type=r["source_type"],
                    source_name=r["source_name"],
                    source_url=r["source_url"],
                    external_provider_id=r["external_provider_id"],
                    confidence_level=r["confidence_level"],
                    date_confidence=r["date_confidence"],
                    raw_excerpt=r["raw_excerpt"],
                    fetched_at=_utc(r["fetched_at"]) or datetime.now(timezone.utc),
                )
                for r in conn.execute(select(t_tl_prov).where(t_tl_prov.c.session_id == session_id)).mappings()
            ]
            prov_cnt_by_eval: Dict[str, int] = {}
            for p in provs:
                prov_cnt_by_eval[p.eval_id] = prov_cnt_by_eval.get(p.eval_id, 0) + 1

            evals = [
                LifecycleEvaluation(
                    eval_id=r["eval_id"],
                    session_id=r["session_id"],
                    obs_id=r["obs_id"],
                    product_id=r["product_id"],
                    product_name=obs_by_id[r["obs_id"]].canonical_name if r["obs_id"] in obs_by_id else (r["product_id"] or "Unknown"),
                    category=obs_by_id[r["obs_id"]].category if r["obs_id"] in obs_by_id else TechLifecycleCategory.OTHER_FINGERPRINTABLE,
                    application=obs_by_id[r["obs_id"]].application if r["obs_id"] in obs_by_id else "",
                    detected_version_raw=obs_by_id[r["obs_id"]].detail.original_version if r["obs_id"] in obs_by_id else None,
                    normalized_version=obs_by_id[r["obs_id"]].detail.normalized_version if r["obs_id"] in obs_by_id else None,
                    policy_id=r["policy_id"],
                    lifecycle_status=LifecycleStatus(r["lifecycle_status"]),
                    tech_detection_confidence=float(r["tech_confidence"]),
                    version_identification_confidence=float(r["version_confidence"]),
                    lifecycle_data_confidence=float(r["lifecycle_confidence"]),
                    freshness_state=r["freshness_state"],
                    comparison_result=VersionComparisonOutcome(r["comparison_result"]),
                    latest_known_release=r["latest_known_release"],
                    latest_supported_release=r["latest_supported_release"],
                    latest_security_release=r["latest_security_release"],
                    eol_date=r["eol_date"],
                    standard_support_end=r["support_end_date"],
                    advisory_present=bool(r["advisory_present"]),
                    advisory_refs=json.loads(r["advisory_refs_json"]) if r["advisory_refs_json"] else [],
                    vulnerability_status=r["vulnerability_status"],
                    explanation=r["explanation"],
                    unknown_fields=json.loads(r["unknown_fields_json"]) if r["unknown_fields_json"] else [],
                    has_conflict=bool(r["has_conflict"]),
                    provenance_count=prov_cnt_by_eval.get(r["eval_id"], 0),
                    evaluated_at=_utc(r["evaluated_at"]) or datetime.now(timezone.utc),
                )
                for r in conn.execute(select(t_tl_eval).where(t_tl_eval.c.session_id == session_id)).mappings()
            ]

            confs = [
                LifecycleConflictRecord(
                    conflict_id=r["conflict_id"],
                    session_id=r["session_id"],
                    eval_id=r["eval_id"] or "",
                    product_id=r["product_id"],
                    conflict_kind=ConflictKind(r["conflict_kind"]),
                    source_a=r["source_a"],
                    detail_a=r["detail_a"],
                    source_b=r["source_b"],
                    detail_b=r["detail_b"],
                    resolution_note=r["resolution_note"],
                    created_at=_utc(r["created_at"]) or datetime.now(timezone.utc),
                )
                for r in conn.execute(select(t_tl_conf).where(t_tl_conf.c.session_id == session_id)).mappings()
            ]

            snaps = [
                LifecycleSnapshot(
                    snapshot_id=r["snapshot_id"],
                    session_id=r["session_id"],
                    target=r["target"],
                    canonical_key=r["canonical_key"],
                    schema_version=r["schema_version"],
                    content_sha256=r["content_sha256"],
                    total_evaluated=r["total_evaluated"],
                    digest=json.loads(r["digest_json"]) if r["digest_json"] else {},
                    created_at=_utc(r["created_at"]) or datetime.now(timezone.utc),
                )
                for r in conn.execute(select(t_tl_snap).where(t_tl_snap.c.session_id == session_id)).mappings()
            ]

        return TechLifecycleSession(
            session_id=sr["session_id"],
            target=sr["target"],
            profile=sr["profile"],
            status=sr["status"],
            cancelled=bool(sr["cancelled"]),
            dry_run=bool(sr["dry_run"]),
            as_of_date=sr["as_of_date"],
            config=TechLifecycleConfig.model_validate_json(sr["config_json"]) if sr["config_json"] else TechLifecycleConfig(),
            observations=obs,
            evaluations=evals,
            provenance=provs,
            conflicts=confs,
            snapshots=snaps,
            refreshed_sources=json.loads(sr["refreshed_sources_json"]) if sr["refreshed_sources_json"] else [],
            warnings=json.loads(sr["warnings_json"]) if sr["warnings_json"] else [],
            created_at=_utc(sr["created_at"]) or datetime.now(timezone.utc),
            completed_at=_utc(sr["completed_at"]),
        )

    def list_sessions(self, *, target: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        self._ensure_tables()
        stmt = select(t_tl_sessions).order_by(desc(t_tl_sessions.c.created_at)).limit(limit)
        if target:
            stmt = stmt.where(t_tl_sessions.c.target == target.strip().lower())
        with self._engine.begin() as conn:
            rows = conn.execute(stmt).mappings().all()
        return [
            {
                "session_id": r["session_id"],
                "target": r["target"],
                "profile": r["profile"],
                "status": r["status"],
                "cancelled": bool(r["cancelled"]),
                "metrics": json.loads(r["metrics_json"]) if r["metrics_json"] else {},
                "created_at": (_utc(r["created_at"]) or datetime.now(timezone.utc)).isoformat(),
                "completed_at": _utc(r["completed_at"]).isoformat() if r["completed_at"] else None,
            }
            for r in rows
        ]

    def delete_session(self, session_id: str) -> bool:
        self._ensure_tables()
        with self._engine.begin() as conn:
            res = conn.execute(delete(t_tl_sessions).where(t_tl_sessions.c.session_id == session_id))
            return int(res.rowcount or 0) > 0

    def get_latest_snapshot(self, target: str, *, exclude_session_id: Optional[str] = None) -> Optional[LifecycleSnapshot]:
        self._ensure_tables()
        stmt = select(t_tl_snap).where(t_tl_snap.c.target == target.strip().lower()).order_by(desc(t_tl_snap.c.created_at))
        if exclude_session_id:
            stmt = stmt.where(t_tl_snap.c.session_id != exclude_session_id)
        with self._engine.begin() as conn:
            r = conn.execute(stmt.limit(1)).mappings().first()
        if r is None:
            return None
        return LifecycleSnapshot(
            snapshot_id=r["snapshot_id"],
            session_id=r["session_id"],
            target=r["target"],
            canonical_key=r["canonical_key"],
            schema_version=r["schema_version"],
            content_sha256=r["content_sha256"],
            total_evaluated=r["total_evaluated"],
            digest=json.loads(r["digest_json"]) if r["digest_json"] else {},
            created_at=_utc(r["created_at"]) or datetime.now(timezone.utc),
        )

    def save_changes(self, changes: List[LifecycleChangeRecord]) -> None:
        if not changes:
            return
        self._ensure_tables()
        with self._engine.begin() as conn:
            conn.execute(
                t_tl_chg.insert(),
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

    def save_refresh(self, rec: RefreshHistoryRecord) -> None:
        self._ensure_tables()
        with self._engine.begin() as conn:
            conn.execute(
                t_tl_ref.insert(),
                dict(
                    refresh_id=rec.refresh_id,
                    source_id=rec.source_id,
                    scope=rec.scope,
                    status=rec.status,
                    items_updated=rec.items_updated,
                    freshness_ttl_seconds=rec.freshness_ttl_seconds,
                    cache_hit=bool(rec.cache_hit),
                    error_message=rec.error_message,
                    refreshed_at=rec.refreshed_at,
                    next_refresh_due_at=rec.next_refresh_due_at,
                ),
            )

    def list_refreshes(self, limit: int = 30) -> List[Dict[str, Any]]:
        self._ensure_tables()
        with self._engine.begin() as conn:
            rows = conn.execute(select(t_tl_ref).order_by(desc(t_tl_ref.c.refreshed_at)).limit(limit)).mappings().all()
        return [
            {
                "refresh_id": r["refresh_id"],
                "source_id": r["source_id"],
                "scope": r["scope"],
                "status": r["status"],
                "items_updated": r["items_updated"],
                "freshness_ttl_seconds": r["freshness_ttl_seconds"],
                "error_message": r["error_message"],
                "refreshed_at": (_utc(r["refreshed_at"]) or datetime.now(timezone.utc)).isoformat(),
            }
            for r in rows
        ]

    def record_dataset_import(self, label: str, sha256_hex: str, products_cnt: int, policies_cnt: int) -> None:
        self._ensure_tables()
        with self._engine.begin() as conn:
            conn.execute(
                t_tl_imp.insert(),
                dict(
                    import_id=f"tlimp-{sha256_hex[:12]}",
                    source_label=label,
                    file_hash_sha256=sha256_hex,
                    products_count=products_cnt,
                    policies_count=policies_cnt,
                    imported_at=datetime.now(timezone.utc),
                ),
            )
