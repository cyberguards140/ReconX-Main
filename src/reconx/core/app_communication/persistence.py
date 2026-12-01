"""
ReconX Stage 37 — Batched SQLite Persistence Repository Across 12 `app_comm_*` Tables.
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
    create_engine,
    delete,
    desc,
    select,
)
from sqlalchemy.engine import Engine

from reconx.core.app_communication.models import (
    AppCommSession,
    CommunicationChangeRecord,
)
from reconx.core.database.session import sync_engine


COMM_METADATA = MetaData()

t_sessions = Table(
    "app_comm_sessions",
    COMM_METADATA,
    Column("session_id", String(64), primary_key=True),
    Column("target", String(512), nullable=False),
    Column("profile", String(64), nullable=False),
    Column("status", String(32), nullable=False),
    Column("total_applications", Integer, nullable=False),
    Column("total_pages", Integer, nullable=False),
    Column("total_assets", Integer, nullable=False),
    Column("total_clients", Integer, nullable=False),
    Column("total_call_sites", Integer, nullable=False),
    Column("total_relationships", Integer, nullable=False),
    Column("third_party_count", Integer, nullable=False),
    Column("unmatched_count", Integer, nullable=False),
    Column("orphaned_count", Integer, nullable=False),
    Column("parameter_flow_count", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("completed_at", DateTime(timezone=True), nullable=True),
    Column("config_json", Text, nullable=True),
    Column("metrics_json", Text, nullable=True),
)

t_applications = Table(
    "app_comm_applications",
    COMM_METADATA,
    Column("app_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("app_comm_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("name", String(256), nullable=False),
    Column("origin", String(512), nullable=False),
    Column("host", String(256), nullable=False),
    Column("port", Integer, nullable=True),
    Column("base_url", String(512), nullable=False),
    Column("environment", String(64), nullable=False),
    Column("source_stage", String(64), nullable=False),
    Column("first_seen", DateTime(timezone=True), nullable=False),
    Column("last_seen", DateTime(timezone=True), nullable=False),
)

t_pages = Table(
    "app_comm_pages",
    COMM_METADATA,
    Column("page_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("app_comm_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("app_id", String(64), ForeignKey("app_comm_applications.app_id", ondelete="CASCADE"), nullable=False),
    Column("original_url", Text, nullable=False),
    Column("normalized_url", Text, nullable=False),
    Column("page_path", Text, nullable=False),
    Column("classification", String(64), nullable=False),
    Column("title", String(512), nullable=True),
    Column("discovery_source", String(64), nullable=False),
    Column("referenced_assets_json", Text, nullable=True),
    Column("first_seen", DateTime(timezone=True), nullable=False),
    Column("last_seen", DateTime(timezone=True), nullable=False),
)

t_assets = Table(
    "app_comm_assets",
    COMM_METADATA,
    Column("asset_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("app_comm_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("app_id", String(64), ForeignKey("app_comm_applications.app_id", ondelete="CASCADE"), nullable=False),
    Column("original_url", Text, nullable=False),
    Column("normalized_url", Text, nullable=False),
    Column("asset_type", String(64), nullable=False),
    Column("content_hash", String(128), nullable=True),
    Column("framework", String(64), nullable=True),
    Column("chunk_type", String(64), nullable=True),
    Column("sourcemap_url", Text, nullable=True),
    Column("hosting_classification", String(64), nullable=False),
    Column("is_third_party", Boolean, nullable=False),
    Column("page_ids_json", Text, nullable=True),
    Column("first_seen", DateTime(timezone=True), nullable=False),
    Column("last_seen", DateTime(timezone=True), nullable=False),
)

t_clients = Table(
    "app_comm_clients",
    COMM_METADATA,
    Column("client_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("app_comm_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("app_id", String(64), ForeignKey("app_comm_applications.app_id", ondelete="CASCADE"), nullable=False),
    Column("asset_id", String(64), ForeignKey("app_comm_assets.asset_id", ondelete="CASCADE"), nullable=False),
    Column("library", String(64), nullable=False),
    Column("client_name", String(128), nullable=False),
    Column("configured_base_url", Text, nullable=True),
    Column("default_header_names_json", Text, nullable=True),
    Column("default_content_type", String(128), nullable=True),
    Column("evidence_state", String(64), nullable=False),
    Column("source_location", Text, nullable=False),
    Column("source_line", Integer, nullable=True),
    Column("is_redacted", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_call_sites = Table(
    "app_comm_call_sites",
    COMM_METADATA,
    Column("call_site_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("app_comm_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("app_id", String(64), ForeignKey("app_comm_applications.app_id", ondelete="CASCADE"), nullable=False),
    Column("asset_id", String(64), ForeignKey("app_comm_assets.asset_id", ondelete="CASCADE"), nullable=False),
    Column("client_id", String(64), nullable=True),
    Column("library", String(64), nullable=False),
    Column("static_pattern", String(128), nullable=False),
    Column("raw_expression_redacted", Text, nullable=False),
    Column("referenced_endpoint", Text, nullable=False),
    Column("http_method", String(16), nullable=True),
    Column("resolution_classification", String(64), nullable=False),
    Column("confidence", Float, nullable=False),
    Column("evidence_state", String(64), nullable=False),
    Column("source_location", Text, nullable=False),
    Column("source_line", Integer, nullable=True),
    Column("parameter_names_json", Text, nullable=True),
    Column("first_seen", DateTime(timezone=True), nullable=False),
    Column("last_seen", DateTime(timezone=True), nullable=False),
)

t_relationships = Table(
    "app_comm_relationships",
    COMM_METADATA,
    Column("relationship_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("app_comm_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("app_id", String(64), ForeignKey("app_comm_applications.app_id", ondelete="CASCADE"), nullable=False),
    Column("page_id", String(64), nullable=True),
    Column("asset_id", String(64), nullable=True),
    Column("client_id", String(64), nullable=True),
    Column("call_site_id", String(64), nullable=True),
    Column("endpoint_id", String(64), nullable=True),
    Column("endpoint_url", Text, nullable=False),
    Column("endpoint_host", String(256), nullable=False),
    Column("endpoint_path", Text, nullable=False),
    Column("http_method", String(16), nullable=False),
    Column("api_group", String(128), nullable=True),
    Column("spec_operation_id", String(256), nullable=True),
    Column("classification", String(64), nullable=False),
    Column("protocol", String(32), nullable=False),
    Column("direction", String(64), nullable=False),
    Column("service_category", String(64), nullable=False),
    Column("evidence_state", String(64), nullable=False),
    Column("relationship_state", String(32), nullable=False),
    Column("is_third_party", Boolean, nullable=False),
    Column("confidence", Float, nullable=False),
    Column("rules_json", Text, nullable=True),
    Column("supporting_evidence_json", Text, nullable=True),
    Column("conflicting_evidence_json", Text, nullable=True),
    Column("algorithm_version", String(32), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_group_assocs = Table(
    "app_comm_group_associations",
    COMM_METADATA,
    Column("assoc_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("app_comm_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("app_id", String(64), nullable=False),
    Column("api_group_name", String(128), nullable=False),
    Column("backend_host", String(256), nullable=False),
    Column("base_url", String(512), nullable=False),
    Column("service_category", String(64), nullable=False),
    Column("protocol", String(32), nullable=False),
    Column("is_third_party", Boolean, nullable=False),
    Column("endpoint_count", Integer, nullable=False),
    Column("relationship_count", Integer, nullable=False),
    Column("evidence_state", String(64), nullable=False),
    Column("confidence", Float, nullable=False),
)

t_param_flows = Table(
    "app_comm_parameter_flows",
    COMM_METADATA,
    Column("flow_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("app_comm_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("relationship_id", String(64), ForeignKey("app_comm_relationships.relationship_id", ondelete="CASCADE"), nullable=False),
    Column("app_id", String(64), nullable=False),
    Column("asset_id", String(64), nullable=True),
    Column("call_site_id", String(64), nullable=True),
    Column("endpoint_path", Text, nullable=False),
    Column("param_key_id", String(64), nullable=True),
    Column("param_name", String(256), nullable=False),
    Column("location", String(32), nullable=False),
    Column("structural_path", Text, nullable=False),
    Column("declared_type", String(64), nullable=True),
    Column("requiredness", String(32), nullable=False),
    Column("sensitivity_label", String(64), nullable=False),
    Column("source_evidence", String(64), nullable=False),
    Column("confidence", Float, nullable=False),
    Column("is_redacted", Boolean, nullable=False),
)

t_unmatched_orphans = Table(
    "app_comm_unmatched_orphans",
    COMM_METADATA,
    Column("item_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("app_comm_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("kind", String(64), nullable=False),
    Column("app_id", String(64), nullable=True),
    Column("asset_id", String(64), nullable=True),
    Column("endpoint_id", String(64), nullable=True),
    Column("subject", Text, nullable=False),
    Column("http_method", String(16), nullable=True),
    Column("possible_explanation", String(64), nullable=False),
    Column("evidence_state", String(64), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_snapshots = Table(
    "app_comm_snapshots",
    COMM_METADATA,
    Column("snapshot_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("app_comm_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("target", String(512), nullable=False),
    Column("canonical_key", String(256), nullable=False),
    Column("content_sha256", String(64), nullable=False),
    Column("total_relationships", Integer, nullable=False),
    Column("digest_json", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_changes = Table(
    "app_comm_changes",
    COMM_METADATA,
    Column("change_id", String(64), primary_key=True),
    Column("baseline_snapshot_id", String(64), nullable=False),
    Column("current_snapshot_id", String(64), nullable=False),
    Column("target", String(512), nullable=False),
    Column("subject_identity", Text, nullable=False),
    Column("change_type", String(64), nullable=False),
    Column("field_changed", String(128), nullable=False),
    Column("before_summary", Text, nullable=True),
    Column("after_summary", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)


class AppCommunicationRepository:
    """Parameterized batched SQLite storage repository for Stage 37."""

    def __init__(self, db_url: Optional[str] = None, engine: Optional[Engine] = None) -> None:
        if engine is not None:
            self._engine = engine
        elif db_url is not None:
            self._engine = create_engine(db_url, future=True)
        else:
            self._engine = sync_engine
        self._ensured = False

    def _ensure_tables(self) -> None:
        if not self._ensured:
            COMM_METADATA.create_all(self._engine, checkfirst=True)
            self._ensured = True

    def save_session(self, session: AppCommSession) -> None:
        self._ensure_tables()
        c = session.summary_counts
        with self._engine.begin() as conn:
            for child in (
                t_snapshots,
                t_unmatched_orphans,
                t_param_flows,
                t_group_assocs,
                t_relationships,
                t_call_sites,
                t_clients,
                t_assets,
                t_pages,
                t_applications,
            ):
                conn.execute(delete(child).where(child.c.session_id == session.session_id))
            conn.execute(delete(t_sessions).where(t_sessions.c.session_id == session.session_id))

            conn.execute(
                t_sessions.insert().values(
                    session_id=session.session_id,
                    target=session.target,
                    profile=session.profile,
                    status=session.status,
                    total_applications=c["total_applications"],
                    total_pages=c["total_pages"],
                    total_assets=c["total_assets"],
                    total_clients=c["total_clients"],
                    total_call_sites=c["total_call_sites"],
                    total_relationships=c["total_relationships"],
                    third_party_count=c["third_party_count"],
                    unmatched_count=c["unmatched_count"],
                    orphaned_count=c["orphaned_count"],
                    parameter_flow_count=c["parameter_flow_count"],
                    created_at=session.created_at,
                    completed_at=session.completed_at,
                    config_json=session.config.model_dump_json(),
                    metrics_json=json.dumps(c),
                )
            )

            app_ids = {a.app_id for a in session.applications}
            asset_ids = {a.asset_id for a in session.assets}
            rel_ids = {r.relationship_id for r in session.relationships}

            if session.applications:
                conn.execute(
                    t_applications.insert(),
                    [
                        dict(
                            app_id=a.app_id,
                            session_id=session.session_id,
                            name=a.name,
                            origin=a.origin,
                            host=a.host,
                            port=a.port,
                            base_url=a.base_url,
                            environment=a.environment,
                            source_stage=a.source_stage,
                            first_seen=a.first_seen,
                            last_seen=a.last_seen,
                        )
                        for a in session.applications
                    ],
                )
            if session.pages:
                conn.execute(
                    t_pages.insert(),
                    [
                        dict(
                            page_id=p.page_id,
                            session_id=session.session_id,
                            app_id=p.app_id,
                            original_url=p.original_url,
                            normalized_url=p.normalized_url,
                            page_path=p.page_path,
                            classification=p.classification,
                            title=p.title,
                            discovery_source=p.discovery_source,
                            referenced_assets_json=json.dumps(p.referenced_assets),
                            first_seen=p.first_seen,
                            last_seen=p.last_seen,
                        )
                        for p in session.pages
                        if p.app_id in app_ids
                    ],
                )
            if session.assets:
                conn.execute(
                    t_assets.insert(),
                    [
                        dict(
                            asset_id=a.asset_id,
                            session_id=session.session_id,
                            app_id=a.app_id,
                            original_url=a.original_url,
                            normalized_url=a.normalized_url,
                            asset_type=a.asset_type,
                            content_hash=a.content_hash,
                            framework=a.framework,
                            chunk_type=a.chunk_type,
                            sourcemap_url=a.sourcemap_url,
                            hosting_classification=a.hosting_classification,
                            is_third_party=a.is_third_party,
                            page_ids_json=json.dumps(a.page_ids),
                            first_seen=a.first_seen,
                            last_seen=a.last_seen,
                        )
                        for a in session.assets
                        if a.app_id in app_ids
                    ],
                )
            if session.clients:
                client_rows = [
                    dict(
                        client_id=cl.client_id,
                        session_id=session.session_id,
                        app_id=cl.app_id,
                        asset_id=cl.asset_id,
                        library=cl.library,
                        client_name=cl.client_name,
                        configured_base_url=cl.configured_base_url,
                        default_header_names_json=json.dumps(cl.default_header_names),
                        default_content_type=cl.default_content_type,
                        evidence_state=cl.evidence_state.value,
                        source_location=cl.source_location,
                        source_line=cl.source_line,
                        is_redacted=True,
                        created_at=cl.created_at,
                    )
                    for cl in session.clients
                    if cl.app_id in app_ids and cl.asset_id in asset_ids
                ]
                if client_rows:
                    conn.execute(t_clients.insert(), client_rows)

            if session.call_sites:
                cs_rows = [
                    dict(
                        call_site_id=cs.call_site_id,
                        session_id=session.session_id,
                        app_id=cs.app_id,
                        asset_id=cs.asset_id,
                        client_id=cs.client_id,
                        library=cs.library,
                        static_pattern=cs.static_pattern,
                        raw_expression_redacted=cs.raw_expression_redacted,
                        referenced_endpoint=cs.referenced_endpoint,
                        http_method=cs.http_method,
                        resolution_classification=cs.resolution_classification.value,
                        confidence=cs.confidence,
                        evidence_state=cs.evidence_state.value,
                        source_location=cs.source_location,
                        source_line=cs.source_line,
                        parameter_names_json=json.dumps(cs.parameter_names),
                        first_seen=cs.first_seen,
                        last_seen=cs.last_seen,
                    )
                    for cs in session.call_sites
                    if cs.app_id in app_ids and cs.asset_id in asset_ids
                ]
                if cs_rows:
                    conn.execute(t_call_sites.insert(), cs_rows)

            if session.relationships:
                rel_rows = [
                    dict(
                        relationship_id=r.relationship_id,
                        session_id=session.session_id,
                        app_id=r.app_id,
                        page_id=r.page_id,
                        asset_id=r.asset_id,
                        client_id=r.client_id,
                        call_site_id=r.call_site_id,
                        endpoint_id=r.endpoint_id,
                        endpoint_url=r.endpoint_url,
                        endpoint_host=r.endpoint_host,
                        endpoint_path=r.endpoint_path,
                        http_method=r.http_method,
                        api_group=r.api_group,
                        spec_operation_id=r.spec_operation_id,
                        classification=r.classification.value,
                        protocol=r.protocol.value,
                        direction=r.direction.value,
                        service_category=r.service_category.value,
                        evidence_state=r.evidence_state.value,
                        relationship_state=r.relationship_state.value,
                        is_third_party=r.is_third_party,
                        confidence=r.confidence,
                        rules_json=json.dumps(r.rules_applied),
                        supporting_evidence_json=json.dumps(r.supporting_evidence),
                        conflicting_evidence_json=json.dumps(r.conflicting_evidence),
                        algorithm_version=r.algorithm_version,
                        created_at=r.created_at,
                    )
                    for r in session.relationships
                    if r.app_id in app_ids
                ]
                if rel_rows:
                    conn.execute(t_relationships.insert(), rel_rows)

            if session.group_associations:
                conn.execute(
                    t_group_assocs.insert(),
                    [
                        dict(
                            assoc_id=g.assoc_id,
                            session_id=session.session_id,
                            app_id=g.app_id,
                            api_group_name=g.api_group_name,
                            backend_host=g.backend_host,
                            base_url=g.base_url,
                            service_category=g.service_category.value,
                            protocol=g.protocol.value,
                            is_third_party=g.is_third_party,
                            endpoint_count=g.endpoint_count,
                            relationship_count=g.relationship_count,
                            evidence_state=g.evidence_state.value,
                            confidence=g.confidence,
                        )
                        for g in session.group_associations
                    ],
                )

            if session.parameter_flows:
                flow_rows = [
                    dict(
                        flow_id=f.flow_id,
                        session_id=session.session_id,
                        relationship_id=f.relationship_id,
                        app_id=f.app_id,
                        asset_id=f.asset_id,
                        call_site_id=f.call_site_id,
                        endpoint_path=f.endpoint_path,
                        param_key_id=f.param_key_id,
                        param_name=f.param_name,
                        location=f.location,
                        structural_path=f.structural_path,
                        declared_type=f.declared_type,
                        requiredness=f.requiredness,
                        sensitivity_label=f.sensitivity_label,
                        source_evidence=f.source_evidence,
                        confidence=f.confidence,
                        is_redacted=True,
                    )
                    for f in session.parameter_flows
                    if f.relationship_id in rel_ids
                ]
                if flow_rows:
                    conn.execute(t_param_flows.insert(), flow_rows)

            if session.unmatched_orphans:
                conn.execute(
                    t_unmatched_orphans.insert(),
                    [
                        dict(
                            item_id=u.item_id,
                            session_id=session.session_id,
                            kind=u.kind.value,
                            app_id=u.app_id,
                            asset_id=u.asset_id,
                            endpoint_id=u.endpoint_id,
                            subject=u.subject,
                            http_method=u.http_method,
                            possible_explanation=u.possible_explanation.value,
                            evidence_state=u.evidence_state.value,
                            created_at=u.created_at,
                        )
                        for u in session.unmatched_orphans
                    ],
                )

            if session.snapshots:
                conn.execute(
                    t_snapshots.insert(),
                    [
                        dict(
                            snapshot_id=s.snapshot_id,
                            session_id=session.session_id,
                            target=s.target,
                            canonical_key=s.canonical_key,
                            content_sha256=s.content_sha256,
                            total_relationships=s.total_relationships,
                            digest_json=json.dumps(s.digest),
                            created_at=s.created_at,
                        )
                        for s in session.snapshots
                    ],
                )

    def save_changes(self, changes: List[CommunicationChangeRecord]) -> None:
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
