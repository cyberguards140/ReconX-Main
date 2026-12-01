"""
ReconX Stage 39 — SQLite FK-Safe Persistence Across All 12 `infra_intel_*` Tables.
"""

from __future__ import annotations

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
    select,
)
from sqlalchemy.engine import Engine

from reconx.core.database.session import sync_engine
from reconx.core.infra_intel.models import (
    AsnIpAssociationRecord,
    ConflictKind,
    DnsCnameChainRecord,
    InfraCategory,
    InfraChangeRecord,
    InfraClassificationRecord,
    InfraConfidenceBand,
    InfraConflictRecord,
    InfraEvidenceRecord,
    InfraEvidenceSource,
    InfraIntelConfig,
    InfraIntelSession,
    InfraMatchingMethod,
    InfraOverrideRecord,
    InfraProviderIdentity,
    InfraProviderRule,
    InfraSnapshot,
    OriginEdgeState,
    OverrideAction,
    ProxyConfidenceState,
    TlsCorrelationRecord,
    WafDetectionState,
)


INFRA_METADATA = MetaData()

t_sessions = Table(
    "infra_intel_sessions",
    INFRA_METADATA,
    Column("session_id", String(64), primary_key=True),
    Column("target", String(512), nullable=False),
    Column("profile", String(64), nullable=False),
    Column("status", String(32), nullable=False),
    Column("ruleset_version", String(32), nullable=False),
    Column("total_classifications", Integer, nullable=False),
    Column("cdn_count", Integer, nullable=False),
    Column("waf_count", Integer, nullable=False),
    Column("proxy_count", Integer, nullable=False),
    Column("hosting_count", Integer, nullable=False),
    Column("lb_count", Integer, nullable=False),
    Column("conflict_count", Integer, nullable=False),
    Column("evidence_count", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("completed_at", DateTime(timezone=True), nullable=True),
    Column("config_json", Text, nullable=True),
    Column("metrics_json", Text, nullable=True),
)

t_providers = Table(
    "infra_provider_catalogue",
    INFRA_METADATA,
    Column("provider_id", String(128), primary_key=True),
    Column("canonical_name", String(256), nullable=False),
    Column("category", String(64), nullable=False),
    Column("website", String(512), nullable=True),
    Column("asns_json", Text, nullable=True),
    Column("aliases_json", Text, nullable=True),
    Column("is_builtin", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_rules = Table(
    "infra_provider_rules",
    INFRA_METADATA,
    Column("rule_id", String(128), primary_key=True),
    Column("provider_id", String(128), nullable=False),
    Column("provider_name", String(256), nullable=False),
    Column("category", String(64), nullable=False),
    Column("waf_product", String(256), nullable=True),
    Column("evidence_source", String(64), nullable=False),
    Column("matching_method", String(64), nullable=False),
    Column("header_name", String(128), nullable=True),
    Column("pattern", Text, nullable=False),
    Column("confidence_weight", Float, nullable=False),
    Column("spoofable", Boolean, nullable=False),
    Column("rule_version", String(32), nullable=False),
    Column("enabled", Boolean, nullable=False),
    Column("is_builtin", Boolean, nullable=False),
    Column("documentation", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_cls = Table(
    "infra_intel_classifications",
    INFRA_METADATA,
    Column("classification_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("infra_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("domain", String(512), nullable=False),
    Column("application", String(512), nullable=True),
    Column("provider_id", String(128), nullable=False),
    Column("provider_name", String(256), nullable=False),
    Column("product_name", String(256), nullable=True),
    Column("infra_role", String(64), nullable=False),
    Column("waf_state", String(64), nullable=False),
    Column("origin_edge_state", String(64), nullable=False),
    Column("confidence", Float, nullable=False),
    Column("confidence_band", String(64), nullable=False),
    Column("confidence_explanation", Text, nullable=True),
    Column("has_conflict", Boolean, nullable=False),
    Column("is_shared_infra", Boolean, nullable=False),
    Column("is_false_positive", Boolean, nullable=False),
    Column("rule_version", String(32), nullable=False),
    Column("first_seen", DateTime(timezone=True), nullable=False),
    Column("last_seen", DateTime(timezone=True), nullable=False),
)

t_evidence = Table(
    "infra_intel_evidence",
    INFRA_METADATA,
    Column("evidence_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("infra_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("classification_id", String(64), ForeignKey("infra_intel_classifications.classification_id", ondelete="CASCADE"), nullable=False),
    Column("rule_id", String(128), nullable=False),
    Column("rule_version", String(32), nullable=False),
    Column("source_stage", String(64), nullable=False),
    Column("evidence_source", String(64), nullable=False),
    Column("matching_method", String(64), nullable=False),
    Column("source_location", Text, nullable=False),
    Column("matched_pattern", Text, nullable=False),
    Column("raw_excerpt_redacted", Text, nullable=True),
    Column("confidence_contribution", Float, nullable=False),
    Column("is_spoofable", Boolean, nullable=False),
    Column("observed_at", DateTime(timezone=True), nullable=False),
)

t_dns = Table(
    "infra_intel_dns_chains",
    INFRA_METADATA,
    Column("chain_rec_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("infra_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("domain", String(512), nullable=False),
    Column("initial_hostname", String(512), nullable=False),
    Column("final_target", String(512), nullable=True),
    Column("hop_count", Integer, nullable=False),
    Column("chain_json", Text, nullable=True),
    Column("nameservers_json", Text, nullable=True),
    Column("dns_provider", String(128), nullable=True),
    Column("traffic_distribution", String(64), nullable=True),
    Column("min_ttl", Integer, nullable=True),
    Column("has_loop", Boolean, nullable=False),
    Column("observed_at", DateTime(timezone=True), nullable=False),
)

t_asn_ip = Table(
    "infra_intel_asn_ip",
    INFRA_METADATA,
    Column("ip_rec_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("infra_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("domain", String(512), nullable=False),
    Column("ip_address", String(128), nullable=False),
    Column("ip_version", Integer, nullable=False),
    Column("ip_scope", String(64), nullable=False),
    Column("asn", Integer, nullable=True),
    Column("as_org", String(256), nullable=True),
    Column("cidr", String(128), nullable=True),
    Column("rdap_org", String(256), nullable=True),
    Column("cloud_dataset_provider", String(128), nullable=True),
    Column("cloud_dataset_service", String(128), nullable=True),
    Column("origin_edge_state", String(64), nullable=False),
    Column("is_anycast", Boolean, nullable=False),
    Column("observed_at", DateTime(timezone=True), nullable=False),
)

t_tls = Table(
    "infra_intel_tls_correlations",
    INFRA_METADATA,
    Column("tls_corr_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("infra_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("domain", String(512), nullable=False),
    Column("port", Integer, nullable=False),
    Column("issuer_org", String(256), nullable=True),
    Column("subject_cn", String(512), nullable=True),
    Column("san_count", Integer, nullable=False),
    Column("cert_sha256", String(128), nullable=True),
    Column("tls_version", String(64), nullable=True),
    Column("alpn", String(64), nullable=True),
    Column("shared_edge_cert", Boolean, nullable=False),
    Column("matched_provider_id", String(128), nullable=True),
    Column("consistent_with_edge", Boolean, nullable=False),
    Column("observed_at", DateTime(timezone=True), nullable=False),
)

t_conflicts = Table(
    "infra_intel_conflicts",
    INFRA_METADATA,
    Column("conflict_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("infra_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("classification_id", String(64), ForeignKey("infra_intel_classifications.classification_id", ondelete="CASCADE"), nullable=False),
    Column("domain", String(512), nullable=False),
    Column("conflict_kind", String(64), nullable=False),
    Column("detail_a", Text, nullable=False),
    Column("detail_b", Text, nullable=False),
    Column("resolution_note", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_overrides = Table(
    "infra_intel_overrides",
    INFRA_METADATA,
    Column("override_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("infra_intel_sessions.session_id", ondelete="CASCADE"), nullable=True),
    Column("classification_id", String(64), nullable=True),
    Column("provider_id", String(128), nullable=True),
    Column("action", String(64), nullable=False),
    Column("corrected_provider", String(256), nullable=True),
    Column("corrected_role", String(64), nullable=True),
    Column("adjusted_confidence", Float, nullable=True),
    Column("reason", Text, nullable=False),
    Column("reviewer_note", Text, nullable=True),
    Column("created_by", String(128), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_snapshots = Table(
    "infra_intel_snapshots",
    INFRA_METADATA,
    Column("snapshot_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("infra_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("target", String(512), nullable=False),
    Column("canonical_key", String(128), nullable=False),
    Column("ruleset_version", String(32), nullable=False),
    Column("content_sha256", String(64), nullable=False),
    Column("total_classifications", Integer, nullable=False),
    Column("digest_json", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_changes = Table(
    "infra_intel_changes",
    INFRA_METADATA,
    Column("change_id", String(64), primary_key=True),
    Column("baseline_snapshot_id", String(64), nullable=False),
    Column("current_snapshot_id", String(64), nullable=False),
    Column("target", String(512), nullable=False),
    Column("subject_identity", String(512), nullable=False),
    Column("change_type", String(64), nullable=False),
    Column("field_changed", String(128), nullable=False),
    Column("before_summary", Text, nullable=True),
    Column("after_summary", Text, nullable=True),
    Column("rule_version_changed", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)


class InfraIntelRepository:
    """FK-safe batched SQLite repository across all 12 `infra_intel_*` tables."""

    def __init__(self, db_url: Optional[str] = None, engine: Optional[Engine] = None) -> None:
        if engine is not None:
            self._engine = engine
        elif db_url:
            from sqlalchemy import create_engine

            self._engine = create_engine(db_url)
        else:
            self._engine = sync_engine
        self._ready = False

    def _ensure_tables(self) -> None:
        if not self._ready:
            INFRA_METADATA.create_all(self._engine, checkfirst=True)
            self._ready = True

    def save_session(self, session: InfraIntelSession) -> None:
        self._ensure_tables()
        c = session.summary_counts
        with self._engine.begin() as conn:
            for tbl in (t_snapshots, t_overrides, t_conflicts, t_tls, t_asn_ip, t_dns, t_evidence, t_cls):
                conn.execute(delete(tbl).where(tbl.c.session_id == session.session_id))
            conn.execute(delete(t_sessions).where(t_sessions.c.session_id == session.session_id))

            conn.execute(
                t_sessions.insert(),
                dict(
                    session_id=session.session_id,
                    target=session.target,
                    profile=session.profile,
                    status=session.status,
                    ruleset_version=session.ruleset_version,
                    total_classifications=c["total_classifications"],
                    cdn_count=c["cdn_count"],
                    waf_count=c["waf_count"],
                    proxy_count=c["proxy_count"],
                    hosting_count=c["hosting_count"],
                    lb_count=c["lb_count"],
                    conflict_count=c["conflict_count"],
                    evidence_count=c["evidence_count"],
                    created_at=session.created_at,
                    completed_at=session.completed_at,
                    config_json=session.config.model_dump_json(),
                    metrics_json=json.dumps(session.graph_metrics),
                ),
            )

            if session.provider_catalogue:
                existing_p = {r[0] for r in conn.execute(select(t_providers.c.provider_id)).fetchall()}
                new_p = [
                    dict(
                        provider_id=p.provider_id,
                        canonical_name=p.canonical_name,
                        category=p.category.value,
                        website=p.website,
                        asns_json=json.dumps(p.asns),
                        aliases_json=json.dumps(p.aliases),
                        is_builtin=p.is_builtin,
                        created_at=p.created_at,
                    )
                    for p in session.provider_catalogue
                    if p.provider_id not in existing_p
                ]
                if new_p:
                    conn.execute(t_providers.insert(), new_p)

            cids = {x.classification_id for x in session.classifications}
            if session.classifications:
                conn.execute(
                    t_cls.insert(),
                    [
                        dict(
                            classification_id=cl.classification_id,
                            session_id=session.session_id,
                            domain=cl.domain,
                            application=cl.application,
                            provider_id=cl.provider_id,
                            provider_name=cl.provider_name,
                            product_name=cl.product_name,
                            infra_role=cl.infra_role.value,
                            waf_state=cl.waf_state.value,
                            origin_edge_state=cl.origin_edge_state.value,
                            confidence=cl.confidence,
                            confidence_band=cl.confidence_band.value,
                            confidence_explanation=cl.confidence_explanation,
                            has_conflict=cl.has_conflict,
                            is_shared_infra=cl.is_shared_infra,
                            is_false_positive=cl.is_false_positive,
                            rule_version=cl.rule_version,
                            first_seen=cl.first_seen,
                            last_seen=cl.last_seen,
                        )
                        for cl in session.classifications
                    ],
                )

            ev_rows = [
                dict(
                    evidence_id=e.evidence_id,
                    session_id=session.session_id,
                    classification_id=cl.classification_id,
                    rule_id=e.rule_id,
                    rule_version=e.rule_version,
                    source_stage=e.source_stage,
                    evidence_source=e.evidence_source.value,
                    matching_method=e.matching_method.value,
                    source_location=e.source_location,
                    matched_pattern=e.matched_pattern,
                    raw_excerpt_redacted=e.raw_excerpt_redacted,
                    confidence_contribution=e.confidence_contribution,
                    is_spoofable=e.is_spoofable,
                    observed_at=e.observed_at,
                )
                for cl in session.classifications
                for e in cl.evidence_records
            ]
            if ev_rows:
                conn.execute(t_evidence.insert(), ev_rows)

            if session.dns_chains:
                conn.execute(
                    t_dns.insert(),
                    [
                        dict(
                            chain_rec_id=ch.chain_rec_id,
                            session_id=session.session_id,
                            domain=ch.domain,
                            initial_hostname=ch.initial_hostname,
                            final_target=ch.final_target,
                            hop_count=ch.hop_count,
                            chain_json=json.dumps(ch.chain_hops),
                            nameservers_json=json.dumps(ch.nameservers),
                            dns_provider=ch.dns_provider,
                            traffic_distribution=ch.traffic_distribution,
                            min_ttl=ch.min_ttl,
                            has_loop=ch.has_loop,
                            observed_at=ch.observed_at,
                        )
                        for ch in session.dns_chains
                    ],
                )

            if session.asn_ip_records:
                conn.execute(
                    t_asn_ip.insert(),
                    [
                        dict(
                            ip_rec_id=ar.ip_rec_id,
                            session_id=session.session_id,
                            domain=ar.domain,
                            ip_address=ar.ip_address,
                            ip_version=ar.ip_version,
                            ip_scope=ar.ip_scope,
                            asn=ar.asn,
                            as_org=ar.as_org,
                            cidr=ar.cidr,
                            rdap_org=ar.rdap_org,
                            cloud_dataset_provider=ar.cloud_dataset_provider,
                            cloud_dataset_service=ar.cloud_dataset_service,
                            origin_edge_state=ar.origin_edge_state.value,
                            is_anycast=ar.is_anycast,
                            observed_at=ar.observed_at,
                        )
                        for ar in session.asn_ip_records
                    ],
                )

            if session.tls_correlations:
                conn.execute(
                    t_tls.insert(),
                    [
                        dict(
                            tls_corr_id=tr.tls_corr_id,
                            session_id=session.session_id,
                            domain=tr.domain,
                            port=tr.port,
                            issuer_org=tr.issuer_org,
                            subject_cn=tr.subject_cn,
                            san_count=tr.san_count,
                            cert_sha256=tr.cert_sha256,
                            tls_version=tr.tls_version,
                            alpn=tr.alpn,
                            shared_edge_cert=tr.shared_edge_cert,
                            matched_provider_id=tr.matched_provider_id,
                            consistent_with_edge=tr.consistent_with_edge,
                            observed_at=tr.observed_at,
                        )
                        for tr in session.tls_correlations
                    ],
                )

            conf_rows = [
                dict(
                    conflict_id=cf.conflict_id,
                    session_id=session.session_id,
                    classification_id=cf.classification_id,
                    domain=cf.domain,
                    conflict_kind=cf.conflict_kind.value,
                    detail_a=cf.detail_a,
                    detail_b=cf.detail_b,
                    resolution_note=cf.resolution_note,
                    created_at=cf.created_at,
                )
                for cf in session.conflicts
                if cf.classification_id in cids
            ]
            if conf_rows:
                conn.execute(t_conflicts.insert(), conf_rows)

            if session.overrides:
                conn.execute(
                    t_overrides.insert(),
                    [
                        dict(
                            override_id=ov.override_id,
                            session_id=session.session_id,
                            classification_id=ov.classification_id,
                            provider_id=ov.provider_id,
                            action=ov.action.value,
                            corrected_provider=ov.corrected_provider,
                            corrected_role=ov.corrected_role.value if ov.corrected_role else None,
                            adjusted_confidence=ov.adjusted_confidence,
                            reason=ov.reason,
                            reviewer_note=ov.reviewer_note,
                            created_by=ov.created_by,
                            created_at=ov.created_at,
                        )
                        for ov in session.overrides
                    ],
                )

            if session.snapshots:
                conn.execute(
                    t_snapshots.insert(),
                    [
                        dict(
                            snapshot_id=sn.snapshot_id,
                            session_id=session.session_id,
                            target=sn.target,
                            canonical_key=sn.canonical_key,
                            ruleset_version=sn.ruleset_version,
                            content_sha256=sn.content_sha256,
                            total_classifications=sn.total_classifications,
                            digest_json=json.dumps(sn.digest),
                            created_at=sn.created_at,
                        )
                        for sn in session.snapshots
                    ],
                )

    def save_rules(self, rules: List[InfraProviderRule]) -> None:
        if not rules:
            return
        self._ensure_tables()
        from datetime import datetime, timezone

        with self._engine.begin() as conn:
            existing = {r[0] for r in conn.execute(select(t_rules.c.rule_id)).fetchall()}
            rows = [
                dict(
                    rule_id=r.rule_id,
                    provider_id=r.provider_id,
                    provider_name=r.provider_name,
                    category=r.category.value,
                    waf_product=r.waf_product,
                    evidence_source=r.evidence_source.value,
                    matching_method=r.matching_method.value,
                    header_name=r.header_name,
                    pattern=r.pattern,
                    confidence_weight=r.confidence_weight,
                    spoofable=r.spoofable,
                    rule_version=r.rule_version,
                    enabled=r.enabled,
                    is_builtin=r.is_builtin,
                    documentation=r.documentation,
                    created_at=datetime.now(timezone.utc),
                )
                for r in rules
                if r.rule_id not in existing
            ]
            if rows:
                conn.execute(t_rules.insert(), rows)

    def save_changes(self, changes: List[InfraChangeRecord]) -> None:
        if not changes:
            return
        self._ensure_tables()
        with self._engine.begin() as conn:
            conn.execute(
                t_changes.insert(),
                [
                    dict(
                        change_id=ch.change_id,
                        baseline_snapshot_id=ch.baseline_snapshot_id,
                        current_snapshot_id=ch.current_snapshot_id,
                        target=ch.target,
                        subject_identity=ch.subject_identity,
                        change_type=ch.change_type.value,
                        field_changed=ch.field_changed,
                        before_summary=ch.before_summary,
                        after_summary=ch.after_summary,
                        rule_version_changed=ch.rule_version_changed,
                        created_at=ch.created_at,
                    )
                    for ch in changes
                ],
            )

    def list_sessions_rows(self, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        self._ensure_tables()
        with self._engine.connect() as conn:
            rows = conn.execute(
                select(t_sessions).order_by(desc(t_sessions.c.created_at)).limit(limit).offset(offset)
            ).mappings()
            return [dict(r) for r in rows]

    def load_session(self, session_id: str) -> Optional[InfraIntelSession]:
        self._ensure_tables()
        with self._engine.connect() as conn:
            sr = conn.execute(select(t_sessions).where(t_sessions.c.session_id == session_id)).mappings().first()
            if not sr:
                return None
            cls_rows = conn.execute(select(t_cls).where(t_cls.c.session_id == session_id)).mappings().all()
            ev_rows = conn.execute(select(t_evidence).where(t_evidence.c.session_id == session_id)).mappings().all()
            dns_rows = conn.execute(select(t_dns).where(t_dns.c.session_id == session_id)).mappings().all()
            ip_rows = conn.execute(select(t_asn_ip).where(t_asn_ip.c.session_id == session_id)).mappings().all()
            tls_rows = conn.execute(select(t_tls).where(t_tls.c.session_id == session_id)).mappings().all()
            cf_rows = conn.execute(select(t_conflicts).where(t_conflicts.c.session_id == session_id)).mappings().all()
            ov_rows = conn.execute(select(t_overrides).where(t_overrides.c.session_id == session_id)).mappings().all()
            sn_rows = conn.execute(select(t_snapshots).where(t_snapshots.c.session_id == session_id)).mappings().all()

        ev_by_cls: Dict[str, List[InfraEvidenceRecord]] = {}
        for er in ev_rows:
            ev_by_cls.setdefault(er["classification_id"], []).append(
                InfraEvidenceRecord(
                    evidence_id=er["evidence_id"],
                    session_id=er["session_id"],
                    classification_id=er["classification_id"],
                    rule_id=er["rule_id"],
                    rule_version=er["rule_version"],
                    source_stage=er["source_stage"],
                    evidence_source=InfraEvidenceSource(er["evidence_source"]),
                    matching_method=InfraMatchingMethod(er["matching_method"]),
                    source_location=er["source_location"],
                    matched_pattern=er["matched_pattern"],
                    raw_excerpt_redacted=er["raw_excerpt_redacted"],
                    confidence_contribution=float(er["confidence_contribution"]),
                    is_spoofable=bool(er["is_spoofable"]),
                    observed_at=er["observed_at"],
                )
            )

        conflicts = [
            InfraConflictRecord(
                conflict_id=cr["conflict_id"],
                session_id=cr["session_id"],
                classification_id=cr["classification_id"],
                domain=cr["domain"],
                conflict_kind=ConflictKind(cr["conflict_kind"]),
                detail_a=cr["detail_a"],
                detail_b=cr["detail_b"],
                resolution_note=cr["resolution_note"],
                created_at=cr["created_at"],
            )
            for cr in cf_rows
        ]
        cf_by_cls: Dict[str, List[InfraConflictRecord]] = {}
        for cf in conflicts:
            cf_by_cls.setdefault(cf.classification_id, []).append(cf)

        overrides = [
            InfraOverrideRecord(
                override_id=orow["override_id"],
                session_id=orow["session_id"],
                classification_id=orow["classification_id"],
                provider_id=orow["provider_id"],
                action=OverrideAction(orow["action"]),
                corrected_provider=orow["corrected_provider"],
                corrected_role=InfraCategory(orow["corrected_role"]) if orow["corrected_role"] else None,
                adjusted_confidence=orow["adjusted_confidence"],
                reason=orow["reason"],
                reviewer_note=orow["reviewer_note"],
                created_by=orow["created_by"],
                created_at=orow["created_at"],
            )
            for orow in ov_rows
        ]

        classifications = [
            InfraClassificationRecord(
                classification_id=cr["classification_id"],
                session_id=cr["session_id"],
                domain=cr["domain"],
                application=cr["application"],
                provider_id=cr["provider_id"],
                provider_name=cr["provider_name"],
                product_name=cr["product_name"],
                infra_role=InfraCategory(cr["infra_role"]),
                waf_state=WafDetectionState(cr["waf_state"]),
                origin_edge_state=OriginEdgeState(cr["origin_edge_state"]),
                confidence=float(cr["confidence"]),
                confidence_band=InfraConfidenceBand(cr["confidence_band"]),
                confidence_explanation=cr["confidence_explanation"] or "",
                evidence_records=ev_by_cls.get(cr["classification_id"], []),
                evidence_sources=sorted({e.evidence_source.value for e in ev_by_cls.get(cr["classification_id"], [])}),
                matching_rules=sorted({e.rule_id for e in ev_by_cls.get(cr["classification_id"], [])}),
                conflicts=cf_by_cls.get(cr["classification_id"], []),
                has_conflict=bool(cr["has_conflict"]),
                is_shared_infra=bool(cr["is_shared_infra"]),
                is_false_positive=bool(cr["is_false_positive"]),
                rule_version=cr["rule_version"],
                first_seen=cr["first_seen"],
                last_seen=cr["last_seen"],
            )
            for cr in cls_rows
        ]

        dns_chains = [
            DnsCnameChainRecord(
                chain_rec_id=dr["chain_rec_id"],
                session_id=dr["session_id"],
                domain=dr["domain"],
                initial_hostname=dr["initial_hostname"],
                final_target=dr["final_target"],
                hop_count=int(dr["hop_count"]),
                chain_hops=json.loads(dr["chain_json"] or "[]"),
                nameservers=json.loads(dr["nameservers_json"] or "[]"),
                dns_provider=dr["dns_provider"],
                traffic_distribution=dr["traffic_distribution"] or "single_endpoint",
                min_ttl=dr["min_ttl"],
                has_loop=bool(dr["has_loop"]),
                observed_at=dr["observed_at"],
            )
            for dr in dns_rows
        ]

        asn_ips = [
            AsnIpAssociationRecord(
                ip_rec_id=ir["ip_rec_id"],
                session_id=ir["session_id"],
                domain=ir["domain"],
                ip_address=ir["ip_address"],
                ip_version=int(ir["ip_version"]),
                ip_scope=ir["ip_scope"],
                asn=ir["asn"],
                as_org=ir["as_org"],
                cidr=ir["cidr"],
                rdap_org=ir["rdap_org"],
                cloud_dataset_provider=ir["cloud_dataset_provider"],
                cloud_dataset_service=ir["cloud_dataset_service"],
                origin_edge_state=OriginEdgeState(ir["origin_edge_state"]),
                is_anycast=bool(ir["is_anycast"]),
                observed_at=ir["observed_at"],
            )
            for ir in ip_rows
        ]

        tls_corrs = [
            TlsCorrelationRecord(
                tls_corr_id=tr["tls_corr_id"],
                session_id=tr["session_id"],
                domain=tr["domain"],
                port=int(tr["port"]),
                issuer_org=tr["issuer_org"],
                subject_cn=tr["subject_cn"],
                san_count=int(tr["san_count"]),
                cert_sha256=tr["cert_sha256"],
                tls_version=tr["tls_version"],
                alpn=tr["alpn"],
                shared_edge_cert=bool(tr["shared_edge_cert"]),
                matched_provider_id=tr["matched_provider_id"],
                consistent_with_edge=bool(tr["consistent_with_edge"]),
                observed_at=tr["observed_at"],
            )
            for tr in tls_rows
        ]

        snapshots = [
            InfraSnapshot(
                snapshot_id=sr2["snapshot_id"],
                session_id=sr2["session_id"],
                target=sr2["target"],
                canonical_key=sr2["canonical_key"],
                ruleset_version=sr2["ruleset_version"],
                content_sha256=sr2["content_sha256"],
                total_classifications=int(sr2["total_classifications"]),
                digest=json.loads(sr2["digest_json"] or "{}"),
                created_at=sr2["created_at"],
            )
            for sr2 in sn_rows
        ]

        cfg = InfraIntelConfig.model_validate_json(sr["config_json"]) if sr["config_json"] else InfraIntelConfig(profile=sr["profile"])
        return InfraIntelSession(
            session_id=sr["session_id"],
            target=sr["target"],
            profile=sr["profile"],
            status=sr["status"],
            cancelled=(sr["status"] == "cancelled"),
            ruleset_version=sr["ruleset_version"],
            config=cfg,
            classifications=classifications,
            dns_chains=dns_chains,
            asn_ip_records=asn_ips,
            tls_correlations=tls_corrs,
            conflicts=conflicts,
            overrides=overrides,
            snapshots=snapshots,
            graph_metrics=json.loads(sr["metrics_json"] or "{}"),
            created_at=sr["created_at"],
            completed_at=sr["completed_at"],
        )

    def load_snapshot(self, snapshot_id: str) -> Optional[InfraSnapshot]:
        self._ensure_tables()
        with self._engine.connect() as conn:
            sr = conn.execute(select(t_snapshots).where(t_snapshots.c.snapshot_id == snapshot_id)).mappings().first()
            if not sr:
                return None
            return InfraSnapshot(
                snapshot_id=sr["snapshot_id"],
                session_id=sr["session_id"],
                target=sr["target"],
                canonical_key=sr["canonical_key"],
                ruleset_version=sr["ruleset_version"],
                content_sha256=sr["content_sha256"],
                total_classifications=int(sr["total_classifications"]),
                digest=json.loads(sr["digest_json"] or "{}"),
                created_at=sr["created_at"],
            )
