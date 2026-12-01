"""
ReconX Stage 36 — SQLite Persistence Repository across all 13 `api_param_*` Tables.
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

from reconx.core.api_parameters.models import (
    ParameterChangeRecord,
    ParameterSession,
)
from reconx.core.database.session import sync_engine


PARAM_METADATA = MetaData()

t_sessions = Table(
    "api_param_sessions",
    PARAM_METADATA,
    Column("session_id", String(64), primary_key=True),
    Column("target", String(512), nullable=False),
    Column("profile", String(64), nullable=False),
    Column("status", String(32), nullable=False),
    Column("total_parameters", Integer, nullable=False),
    Column("total_occurrences", Integer, nullable=False),
    Column("query_string_count", Integer, nullable=False),
    Column("body_property_count", Integer, nullable=False),
    Column("header_cookie_count", Integer, nullable=False),
    Column("graphql_param_count", Integer, nullable=False),
    Column("sensitive_candidates_count", Integer, nullable=False),
    Column("conflict_count", Integer, nullable=False),
    Column("shared_group_count", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("completed_at", DateTime(timezone=True), nullable=True),
    Column("config_json", Text, nullable=True),
    Column("metrics_json", Text, nullable=True),
)

t_records = Table(
    "api_param_records",
    PARAM_METADATA,
    Column("param_key_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("api_param_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("application", String(256), nullable=False),
    Column("host", String(256), nullable=False),
    Column("endpoint_id", String(64), nullable=True),
    Column("endpoint_path", Text, nullable=False),
    Column("http_method", String(16), nullable=False),
    Column("original_name", String(512), nullable=False),
    Column("normalized_name", String(512), nullable=False),
    Column("structural_path", Text, nullable=False),
    Column("location", String(32), nullable=False),
    Column("original_location", String(32), nullable=False),
    Column("structural_type", String(32), nullable=False),
    Column("declared_type", String(64), nullable=True),
    Column("declared_format", String(64), nullable=True),
    Column("requiredness", String(32), nullable=False),
    Column("evidence_types_json", Text, nullable=True),
    Column("primary_evidence", String(64), nullable=False),
    Column("confidence", Float, nullable=False),
    Column("sensitivity_label", String(64), nullable=False),
    Column("sensitivity_reasons_json", Text, nullable=True),
    Column("semantic_category", String(64), nullable=False),
    Column("enum_json", Text, nullable=True),
    Column("constraints_json", Text, nullable=True),
    Column("default_value_redacted", Text, nullable=True),
    Column("occurrence_count", Integer, nullable=False),
    Column("is_redacted", Boolean, nullable=False),
    Column("first_seen", DateTime(timezone=True), nullable=False),
    Column("last_seen", DateTime(timezone=True), nullable=False),
)

t_occurrences = Table(
    "api_param_occurrences",
    PARAM_METADATA,
    Column("occurrence_id", String(64), primary_key=True),
    Column("param_key_id", String(64), ForeignKey("api_param_records.param_key_id", ondelete="CASCADE"), nullable=False),
    Column("session_id", String(64), nullable=False),
    Column("source_stage", String(32), nullable=False),
    Column("source_type", String(32), nullable=False),
    Column("source_location", Text, nullable=False),
    Column("source_line", Integer, nullable=True),
    Column("expression_context", Text, nullable=True),
    Column("original_encoded_name", String(512), nullable=False),
    Column("decoded_name", String(512), nullable=False),
    Column("has_empty_value", Boolean, nullable=False),
    Column("occurrence_index", Integer, nullable=False),
    Column("value_redacted_summary", String(256), nullable=True),
    Column("confidence", Float, nullable=False),
    Column("observed_at", DateTime(timezone=True), nullable=False),
)

t_sources = Table(
    "api_param_sources",
    PARAM_METADATA,
    Column("source_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("api_param_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("source_stage", String(32), nullable=False),
    Column("source_ref", Text, nullable=False),
    Column("records_extracted", Integer, nullable=False),
    Column("status", String(32), nullable=False),
    Column("error_message", Text, nullable=True),
    Column("recorded_at", DateTime(timezone=True), nullable=False),
)

t_query_structures = Table(
    "api_param_query_structures",
    PARAM_METADATA,
    Column("qs_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("api_param_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("param_key_id", String(64), ForeignKey("api_param_records.param_key_id", ondelete="CASCADE"), nullable=False),
    Column("endpoint_path", Text, nullable=False),
    Column("source_url_redacted", Text, nullable=False),
    Column("raw_encoded_key", String(512), nullable=False),
    Column("normalized_key", String(512), nullable=False),
    Column("notation_style", String(32), nullable=False),
    Column("separator_used", String(8), nullable=False),
    Column("occurrence_position", Integer, nullable=False),
    Column("duplicate_count", Integer, nullable=False),
    Column("has_empty_value", Boolean, nullable=False),
    Column("associated_page", Text, nullable=True),
    Column("first_seen", DateTime(timezone=True), nullable=False),
    Column("last_seen", DateTime(timezone=True), nullable=False),
)

t_body_properties = Table(
    "api_param_body_properties",
    PARAM_METADATA,
    Column("prop_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("api_param_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("param_key_id", String(64), ForeignKey("api_param_records.param_key_id", ondelete="CASCADE"), nullable=False),
    Column("spec_id", String(64), nullable=True),
    Column("operation_id", String(256), nullable=True),
    Column("content_type", String(256), nullable=False),
    Column("parent_schema", String(256), nullable=True),
    Column("parent_path", Text, nullable=True),
    Column("property_name", String(256), nullable=False),
    Column("structural_path", Text, nullable=False),
    Column("array_depth", Integer, nullable=False),
    Column("is_additional_properties", Boolean, nullable=False),
    Column("composition_origin", String(32), nullable=False),
    Column("declared_type", String(64), nullable=True),
    Column("declared_format", String(64), nullable=True),
    Column("requiredness", String(32), nullable=False),
    Column("schema_version", String(64), nullable=True),
)

t_header_cookies = Table(
    "api_param_header_cookies",
    PARAM_METADATA,
    Column("hc_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("api_param_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("param_key_id", String(64), ForeignKey("api_param_records.param_key_id", ondelete="CASCADE"), nullable=False),
    Column("kind", String(16), nullable=False),
    Column("original_name", String(256), nullable=False),
    Column("normalized_name", String(256), nullable=False),
    Column("category", String(64), nullable=False),
    Column("cookie_secure", Boolean, nullable=True),
    Column("cookie_http_only", Boolean, nullable=True),
    Column("cookie_same_site", String(32), nullable=True),
    Column("cookie_domain", String(256), nullable=True),
    Column("cookie_path", String(512), nullable=True),
    Column("is_redacted", Boolean, nullable=False),
    Column("observed_count", Integer, nullable=False),
)

t_graphql_params = Table(
    "api_param_graphql_params",
    PARAM_METADATA,
    Column("gql_param_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("api_param_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("param_key_id", String(64), ForeignKey("api_param_records.param_key_id", ondelete="CASCADE"), nullable=False),
    Column("endpoint_url", Text, nullable=True),
    Column("operation_type", String(32), nullable=False),
    Column("operation_name", String(256), nullable=True),
    Column("param_kind", String(32), nullable=False),
    Column("param_name", String(256), nullable=False),
    Column("declared_type", String(128), nullable=True),
    Column("is_required", Boolean, nullable=False),
    Column("has_default", Boolean, nullable=False),
    Column("default_value_redacted", String(256), nullable=True),
    Column("source_script_url", Text, nullable=True),
    Column("source_line", Integer, nullable=True),
)

t_correlations = Table(
    "api_param_correlations",
    PARAM_METADATA,
    Column("correlation_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("api_param_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("endpoint_path", Text, nullable=False),
    Column("http_method", String(16), nullable=False),
    Column("param_name", String(512), nullable=False),
    Column("classification", String(64), nullable=False),
    Column("confidence", Float, nullable=False),
    Column("source_stages_json", Text, nullable=True),
    Column("doc_present", Boolean, nullable=False),
    Column("js_present", Boolean, nullable=False),
    Column("url_present", Boolean, nullable=False),
    Column("http_present", Boolean, nullable=False),
    Column("historical_present", Boolean, nullable=False),
    Column("candidate_ids_json", Text, nullable=True),
    Column("reasons_json", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_shared_groups = Table(
    "api_param_shared_groups",
    PARAM_METADATA,
    Column("group_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("api_param_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("normalized_name", String(512), nullable=False),
    Column("semantic_category", String(64), nullable=False),
    Column("endpoint_count", Integer, nullable=False),
    Column("application_count", Integer, nullable=False),
    Column("endpoints_json", Text, nullable=True),
    Column("api_groups_json", Text, nullable=True),
    Column("locations_json", Text, nullable=True),
    Column("evidence_confidence", Float, nullable=False),
)

t_conflicts = Table(
    "api_param_conflicts",
    PARAM_METADATA,
    Column("conflict_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("api_param_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("endpoint_path", Text, nullable=False),
    Column("http_method", String(16), nullable=False),
    Column("param_name", String(512), nullable=False),
    Column("conflict_kind", String(64), nullable=False),
    Column("source_a", String(64), nullable=False),
    Column("source_b", String(64), nullable=False),
    Column("detail_a", Text, nullable=True),
    Column("detail_b", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_snapshots = Table(
    "api_param_snapshots",
    PARAM_METADATA,
    Column("snapshot_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("api_param_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("target", String(512), nullable=False),
    Column("canonical_key", String(256), nullable=False),
    Column("content_sha256", String(64), nullable=False),
    Column("total_parameters", Integer, nullable=False),
    Column("digest_json", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_changes = Table(
    "api_param_changes",
    PARAM_METADATA,
    Column("change_id", String(64), primary_key=True),
    Column("baseline_snapshot_id", String(64), nullable=False),
    Column("current_snapshot_id", String(64), nullable=False),
    Column("target", String(512), nullable=False),
    Column("param_identity", Text, nullable=False),
    Column("change_type", String(64), nullable=False),
    Column("field_changed", String(128), nullable=False),
    Column("before_summary", Text, nullable=True),
    Column("after_summary", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)


class ApiParameterRepository:
    """Parameterized SQLite storage repository for Stage 36."""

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
            PARAM_METADATA.create_all(self._engine, checkfirst=True)
            self._ensured = True

    def save_session(self, session: ParameterSession) -> None:
        self._ensure_tables()
        c = session.summary_counts
        with self._engine.begin() as conn:
            for child_tbl in (
                t_snapshots,
                t_conflicts,
                t_shared_groups,
                t_correlations,
                t_graphql_params,
                t_header_cookies,
                t_body_properties,
                t_query_structures,
                t_occurrences,
                t_sources,
                t_records,
            ):
                conn.execute(delete(child_tbl).where(child_tbl.c.session_id == session.session_id))
            conn.execute(delete(t_sessions).where(t_sessions.c.session_id == session.session_id))
            conn.execute(
                t_sessions.insert().values(
                    session_id=session.session_id,
                    target=session.target,
                    profile=session.profile,
                    status=session.status,
                    total_parameters=c["total_parameters"],
                    total_occurrences=c["total_occurrences"],
                    query_string_count=c["query_string_count"],
                    body_property_count=c["body_property_count"],
                    header_cookie_count=c["header_cookie_count"],
                    graphql_param_count=c["graphql_param_count"],
                    sensitive_candidates_count=c["sensitive_candidates_count"],
                    conflict_count=c["conflict_count"],
                    shared_group_count=c["shared_group_count"],
                    created_at=session.created_at,
                    completed_at=session.completed_at,
                    config_json=session.config.model_dump_json(),
                    metrics_json=json.dumps(c),
                )
            )

            rec_rows = []
            occ_rows = []
            for r in session.parameters:
                rec_rows.append(
                    dict(
                        param_key_id=r.param_key_id,
                        session_id=session.session_id,
                        application=r.application,
                        host=r.host,
                        endpoint_id=r.endpoint_id,
                        endpoint_path=r.endpoint_path,
                        http_method=r.http_method,
                        original_name=r.original_name,
                        normalized_name=r.normalized_name,
                        structural_path=r.structural_path,
                        location=r.location.value,
                        original_location=r.original_location,
                        structural_type=r.structural_type.value,
                        declared_type=r.declared_type,
                        declared_format=r.declared_format,
                        requiredness=r.requiredness.value,
                        evidence_types_json=json.dumps([e.value for e in r.evidence_types]),
                        primary_evidence=r.primary_evidence.value,
                        confidence=r.confidence,
                        sensitivity_label=r.sensitivity_label.value,
                        sensitivity_reasons_json=json.dumps(r.sensitivity_reasons),
                        semantic_category=r.semantic_category.value,
                        enum_json=json.dumps(r.enum_values),
                        constraints_json=json.dumps(r.constraints),
                        default_value_redacted=r.default_value_redacted,
                        occurrence_count=r.occurrence_count,
                        is_redacted=r.is_redacted,
                        first_seen=r.first_seen,
                        last_seen=r.last_seen,
                    )
                )
                for occ in r.occurrences:
                    occ_rows.append(
                        dict(
                            occurrence_id=occ.occurrence_id,
                            param_key_id=r.param_key_id,
                            session_id=session.session_id,
                            source_stage=occ.source_stage,
                            source_type=occ.source_type.value,
                            source_location=occ.source_location,
                            source_line=occ.source_line,
                            expression_context=occ.expression_context,
                            original_encoded_name=occ.original_encoded_name,
                            decoded_name=occ.decoded_name,
                            has_empty_value=occ.has_empty_value,
                            occurrence_index=occ.occurrence_index,
                            value_redacted_summary=occ.value_redacted_summary,
                            confidence=occ.confidence,
                            observed_at=occ.observed_at,
                        )
                    )
            if rec_rows:
                conn.execute(t_records.insert(), rec_rows)
            if occ_rows:
                conn.execute(t_occurrences.insert(), occ_rows)

            if session.sources:
                conn.execute(
                    t_sources.insert(),
                    [
                        dict(
                            source_id=src.source_id,
                            session_id=session.session_id,
                            source_stage=src.source_stage,
                            source_ref=src.source_ref,
                            records_extracted=src.records_extracted,
                            status=src.status,
                            error_message=src.error_message,
                            recorded_at=src.recorded_at,
                        )
                        for src in session.sources
                    ],
                )

            valid_keys = {r.param_key_id for r in session.parameters}
            fallback_key = session.parameters[0].param_key_id if session.parameters else ""
            qs_rows = []
            for qs in session.query_structures:
                pk = qs.param_key_id if qs.param_key_id in valid_keys else fallback_key
                if not pk:
                    continue
                qs_rows.append(
                    dict(
                        qs_id=qs.qs_id,
                        session_id=session.session_id,
                        param_key_id=pk,
                        endpoint_path=qs.endpoint_path,
                        source_url_redacted=qs.source_url_redacted,
                        raw_encoded_key=qs.raw_encoded_key,
                        normalized_key=qs.normalized_key,
                        notation_style=qs.notation_style,
                        separator_used=qs.separator_used,
                        occurrence_position=qs.occurrence_position,
                        duplicate_count=qs.duplicate_count,
                        has_empty_value=qs.has_empty_value,
                        associated_page=qs.associated_page,
                        first_seen=qs.first_seen,
                        last_seen=qs.last_seen,
                    )
                )
            if qs_rows:
                conn.execute(t_query_structures.insert(), qs_rows)

            bp_rows = []
            for bp in session.body_properties:
                pk = bp.param_key_id if bp.param_key_id in valid_keys else fallback_key
                if not pk:
                    continue
                bp_rows.append(
                    dict(
                        prop_id=bp.prop_id,
                        session_id=session.session_id,
                        param_key_id=pk,
                        spec_id=bp.spec_id,
                        operation_id=bp.operation_id,
                        content_type=bp.content_type,
                        parent_schema=bp.parent_schema,
                        parent_path=bp.parent_path,
                        property_name=bp.property_name,
                        structural_path=bp.structural_path,
                        array_depth=bp.array_depth,
                        is_additional_properties=bp.is_additional_properties,
                        composition_origin=bp.composition_origin,
                        declared_type=bp.declared_type,
                        declared_format=bp.declared_format,
                        requiredness=bp.requiredness.value,
                        schema_version=bp.schema_version,
                    )
                )
            if bp_rows:
                conn.execute(t_body_properties.insert(), bp_rows)

            hc_rows = []
            for hc in session.header_cookies:
                pk = hc.param_key_id if hc.param_key_id in valid_keys else fallback_key
                if not pk:
                    continue
                hc_rows.append(
                    dict(
                        hc_id=hc.hc_id,
                        session_id=session.session_id,
                        param_key_id=pk,
                        kind=hc.kind,
                        original_name=hc.original_name,
                        normalized_name=hc.normalized_name,
                        category=hc.category.value,
                        cookie_secure=hc.cookie_secure,
                        cookie_http_only=hc.cookie_http_only,
                        cookie_same_site=hc.cookie_same_site,
                        cookie_domain=hc.cookie_domain,
                        cookie_path=hc.cookie_path,
                        is_redacted=True,
                        observed_count=hc.observed_count,
                    )
                )
            if hc_rows:
                conn.execute(t_header_cookies.insert(), hc_rows)

            gql_rows = []
            for gp in session.graphql_params:
                pk = gp.param_key_id if gp.param_key_id in valid_keys else fallback_key
                if not pk:
                    continue
                gql_rows.append(
                    dict(
                        gql_param_id=gp.gql_param_id,
                        session_id=session.session_id,
                        param_key_id=pk,
                        endpoint_url=gp.endpoint_url,
                        operation_type=gp.operation_type,
                        operation_name=gp.operation_name,
                        param_kind=gp.param_kind,
                        param_name=gp.param_name,
                        declared_type=gp.declared_type,
                        is_required=gp.is_required,
                        has_default=gp.has_default,
                        default_value_redacted=gp.default_value_redacted,
                        source_script_url=gp.source_script_url,
                        source_line=gp.source_line,
                    )
                )
            if gql_rows:
                conn.execute(t_graphql_params.insert(), gql_rows)

            if session.correlations:
                conn.execute(
                    t_correlations.insert(),
                    [
                        dict(
                            correlation_id=cor.correlation_id,
                            session_id=session.session_id,
                            endpoint_path=cor.endpoint_path,
                            http_method=cor.http_method,
                            param_name=cor.param_name,
                            classification=cor.classification.value,
                            confidence=cor.confidence,
                            source_stages_json=json.dumps(cor.source_stages),
                            doc_present=cor.doc_present,
                            js_present=cor.js_present,
                            url_present=cor.url_present,
                            http_present=cor.http_present,
                            historical_present=cor.historical_present,
                            candidate_ids_json=json.dumps(cor.candidate_ids),
                            reasons_json=json.dumps(cor.reasons),
                            created_at=cor.created_at,
                        )
                        for cor in session.correlations
                    ],
                )

            if session.shared_groups:
                conn.execute(
                    t_shared_groups.insert(),
                    [
                        dict(
                            group_id=grp.group_id,
                            session_id=session.session_id,
                            normalized_name=grp.normalized_name,
                            semantic_category=grp.semantic_category.value,
                            endpoint_count=grp.endpoint_count,
                            application_count=grp.application_count,
                            endpoints_json=json.dumps(grp.endpoints),
                            api_groups_json=json.dumps(grp.api_groups),
                            locations_json=json.dumps(grp.locations),
                            evidence_confidence=grp.evidence_confidence,
                        )
                        for grp in session.shared_groups
                    ],
                )

            if session.conflicts:
                conn.execute(
                    t_conflicts.insert(),
                    [
                        dict(
                            conflict_id=cnf.conflict_id,
                            session_id=session.session_id,
                            endpoint_path=cnf.endpoint_path,
                            http_method=cnf.http_method,
                            param_name=cnf.param_name,
                            conflict_kind=cnf.conflict_kind.value,
                            source_a=cnf.source_a,
                            source_b=cnf.source_b,
                            detail_a=cnf.detail_a,
                            detail_b=cnf.detail_b,
                            created_at=cnf.created_at,
                        )
                        for cnf in session.conflicts
                    ],
                )

            if session.snapshots:
                conn.execute(
                    t_snapshots.insert(),
                    [
                        dict(
                            snapshot_id=snap.snapshot_id,
                            session_id=session.session_id,
                            target=snap.target,
                            canonical_key=snap.canonical_key,
                            content_sha256=snap.content_sha256,
                            total_parameters=snap.total_parameters,
                            digest_json=json.dumps(snap.digest),
                            created_at=snap.created_at,
                        )
                        for snap in session.snapshots
                    ],
                )

    def save_changes(self, changes: List[ParameterChangeRecord]) -> None:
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
                        param_identity=ch.param_identity,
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
