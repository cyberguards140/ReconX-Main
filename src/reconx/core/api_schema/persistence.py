"""
ReconX Stage 35 — SQLite Persistence Layer for API Schema Intelligence.

Persists normalized sessions, spec documents, immutable snapshots, servers,
operations, parameters, request bodies, responses, components, security schemes,
references, correlations, diffs, and retrieval source records across the 14 Stage 35
tables created in migration p400_26.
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
    create_engine,
    delete,
    desc,
    select,
)
from sqlalchemy.engine import Engine

from reconx.core.api_schema.models import (
    ApiSchemaConfig,
    ApiSchemaSession,
    CorrelationCoverageSummary,
    CorrelationRecord,
    NormalizedSpecDocument,
    SchemaChangeRecord,
    SchemaSnapshot,
    SourceRecord,
)
from reconx.core.database.session import sync_engine


SCHEMA_METADATA = MetaData()

t_sessions = Table(
    "api_schema_sessions",
    SCHEMA_METADATA,
    Column("session_id", String(64), primary_key=True),
    Column("target", String(512), nullable=False),
    Column("profile", String(64), nullable=False),
    Column("status", String(32), nullable=False),
    Column("specs_discovered", Integer, nullable=False),
    Column("specs_parsed", Integer, nullable=False),
    Column("specs_valid", Integer, nullable=False),
    Column("total_operations", Integer, nullable=False),
    Column("total_parameters", Integer, nullable=False),
    Column("total_components", Integer, nullable=False),
    Column("total_security_schemes", Integer, nullable=False),
    Column("total_references", Integer, nullable=False),
    Column("unresolved_references", Integer, nullable=False),
    Column("matched_operations", Integer, nullable=False),
    Column("undocumented_endpoints", Integer, nullable=False),
    Column("documented_only_operations", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("completed_at", DateTime(timezone=True), nullable=True),
    Column("config_json", Text, nullable=True),
    Column("metrics_json", Text, nullable=True),
)

t_documents = Table(
    "api_schema_documents",
    SCHEMA_METADATA,
    Column("spec_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("api_schema_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("target", String(512), nullable=False),
    Column("format_family", String(64), nullable=False),
    Column("declared_version", String(64), nullable=True),
    Column("detected_format", String(64), nullable=False),
    Column("source_kind", String(32), nullable=False),
    Column("source_location", Text, nullable=False),
    Column("canonical_url", Text, nullable=True),
    Column("content_sha256", String(64), nullable=False),
    Column("title", String(512), nullable=True),
    Column("api_version", String(128), nullable=True),
    Column("description", Text, nullable=True),
    Column("validation_status", String(32), nullable=False),
    Column("is_supported", Boolean, nullable=False),
    Column("is_partial", Boolean, nullable=False),
    Column("operation_count", Integer, nullable=False),
    Column("parameter_count", Integer, nullable=False),
    Column("component_count", Integer, nullable=False),
    Column("security_scheme_count", Integer, nullable=False),
    Column("unresolved_ref_count", Integer, nullable=False),
    Column("servers_json", Text, nullable=True),
    Column("tags_json", Text, nullable=True),
    Column("security_requirements_json", Text, nullable=True),
    Column("external_docs_json", Text, nullable=True),
    Column("validation_issues_json", Text, nullable=True),
    Column("raw_redacted_text", Text, nullable=True),
    Column("parsed_at", DateTime(timezone=True), nullable=False),
)

t_snapshots = Table(
    "api_schema_snapshots",
    SCHEMA_METADATA,
    Column("snapshot_id", String(64), primary_key=True),
    Column("spec_id", String(64), ForeignKey("api_schema_documents.spec_id", ondelete="CASCADE"), nullable=False),
    Column("content_sha256", String(64), nullable=False),
    Column("canonical_key", String(512), nullable=False),
    Column("declared_version", String(64), nullable=True),
    Column("operation_count", Integer, nullable=False),
    Column("raw_redacted_text", Text, nullable=True),
    Column("normalized_digest_json", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_servers = Table(
    "api_schema_servers",
    SCHEMA_METADATA,
    Column("server_id", String(64), primary_key=True),
    Column("spec_id", String(64), ForeignKey("api_schema_documents.spec_id", ondelete="CASCADE"), nullable=False),
    Column("url", Text, nullable=False),
    Column("description", Text, nullable=True),
    Column("resolved_base_url", Text, nullable=True),
    Column("variables_json", Text, nullable=True),
    Column("is_relative", Boolean, nullable=False),
)

t_operations = Table(
    "api_schema_operations",
    SCHEMA_METADATA,
    Column("op_id", String(64), primary_key=True),
    Column("spec_id", String(64), ForeignKey("api_schema_documents.spec_id", ondelete="CASCADE"), nullable=False),
    Column("session_id", String(64), nullable=False),
    Column("operation_id", String(256), nullable=True),
    Column("path", Text, nullable=False),
    Column("normalized_path", Text, nullable=False),
    Column("http_method", String(16), nullable=False),
    Column("base_url", String(512), nullable=True),
    Column("summary", Text, nullable=True),
    Column("description", Text, nullable=True),
    Column("tags_json", Text, nullable=True),
    Column("deprecated", Boolean, nullable=False),
    Column("consumes_json", Text, nullable=True),
    Column("produces_json", Text, nullable=True),
    Column("security_json", Text, nullable=True),
    Column("external_docs_json", Text, nullable=True),
    Column("servers_json", Text, nullable=True),
    Column("correlation_status", String(32), nullable=False),
    Column("source_order", Integer, nullable=False),
)

t_parameters = Table(
    "api_schema_parameters",
    SCHEMA_METADATA,
    Column("param_id", String(64), primary_key=True),
    Column("op_id", String(64), ForeignKey("api_schema_operations.op_id", ondelete="CASCADE"), nullable=False),
    Column("spec_id", String(64), nullable=False),
    Column("name", String(256), nullable=False),
    Column("location", String(32), nullable=False),
    Column("required", Boolean, nullable=False),
    Column("deprecated", Boolean, nullable=False),
    Column("schema_type", String(64), nullable=True),
    Column("schema_format", String(64), nullable=True),
    Column("enum_json", Text, nullable=True),
    Column("default_value_redacted", Text, nullable=True),
    Column("pattern", Text, nullable=True),
    Column("description", Text, nullable=True),
    Column("schema_ref", Text, nullable=True),
)

t_request_bodies = Table(
    "api_schema_request_bodies",
    SCHEMA_METADATA,
    Column("body_id", String(64), primary_key=True),
    Column("op_id", String(64), ForeignKey("api_schema_operations.op_id", ondelete="CASCADE"), nullable=False),
    Column("spec_id", String(64), nullable=False),
    Column("content_type", String(256), nullable=False),
    Column("required", Boolean, nullable=False),
    Column("schema_ref", Text, nullable=True),
    Column("schema_summary_json", Text, nullable=True),
    Column("required_fields_json", Text, nullable=True),
    Column("field_count", Integer, nullable=False),
    Column("description", Text, nullable=True),
)

t_responses = Table(
    "api_schema_responses",
    SCHEMA_METADATA,
    Column("resp_id", String(64), primary_key=True),
    Column("op_id", String(64), ForeignKey("api_schema_operations.op_id", ondelete="CASCADE"), nullable=False),
    Column("spec_id", String(64), nullable=False),
    Column("status_code", String(16), nullable=False),
    Column("content_type", String(256), nullable=True),
    Column("description", Text, nullable=True),
    Column("schema_ref", Text, nullable=True),
    Column("schema_summary_json", Text, nullable=True),
    Column("headers_json", Text, nullable=True),
)

t_components = Table(
    "api_schema_components",
    SCHEMA_METADATA,
    Column("component_id", String(64), primary_key=True),
    Column("spec_id", String(64), ForeignKey("api_schema_documents.spec_id", ondelete="CASCADE"), nullable=False),
    Column("component_kind", String(64), nullable=False),
    Column("name", String(256), nullable=False),
    Column("json_pointer", Text, nullable=False),
    Column("schema_type", String(64), nullable=True),
    Column("required_fields_json", Text, nullable=True),
    Column("properties_json", Text, nullable=True),
    Column("composition_kind", String(32), nullable=True),
    Column("referenced_count", Integer, nullable=False),
    Column("description", Text, nullable=True),
)

t_security_schemes = Table(
    "api_schema_security_schemes",
    SCHEMA_METADATA,
    Column("scheme_id", String(64), primary_key=True),
    Column("spec_id", String(64), ForeignKey("api_schema_documents.spec_id", ondelete="CASCADE"), nullable=False),
    Column("scheme_name", String(256), nullable=False),
    Column("scheme_type", String(64), nullable=False),
    Column("http_scheme", String(64), nullable=True),
    Column("bearer_format", String(64), nullable=True),
    Column("api_key_name", String(256), nullable=True),
    Column("api_key_in", String(32), nullable=True),
    Column("flows_json", Text, nullable=True),
    Column("open_id_connect_url", Text, nullable=True),
    Column("scopes_json", Text, nullable=True),
    Column("is_global", Boolean, nullable=False),
    Column("description", Text, nullable=True),
)

t_references = Table(
    "api_schema_references",
    SCHEMA_METADATA,
    Column("ref_id", String(64), primary_key=True),
    Column("spec_id", String(64), ForeignKey("api_schema_documents.spec_id", ondelete="CASCADE"), nullable=False),
    Column("source_pointer", Text, nullable=False),
    Column("raw_ref", Text, nullable=False),
    Column("ref_kind", String(32), nullable=False),
    Column("resolution_status", String(64), nullable=False),
    Column("target_pointer", Text, nullable=True),
    Column("target_component_name", String(256), nullable=True),
    Column("detail", Text, nullable=True),
)

t_correlations = Table(
    "api_schema_correlations",
    SCHEMA_METADATA,
    Column("correlation_id", String(64), primary_key=True),
    Column("session_id", String(64), nullable=False),
    Column("spec_id", String(64), nullable=True),
    Column("op_id", String(64), nullable=True),
    Column("endpoint_id", String(64), nullable=True),
    Column("classification", String(64), nullable=False),
    Column("confidence", Float, nullable=False),
    Column("match_reasons_json", Text, nullable=True),
    Column("spec_path", Text, nullable=True),
    Column("spec_method", String(16), nullable=True),
    Column("endpoint_path", Text, nullable=True),
    Column("endpoint_method", String(16), nullable=True),
    Column("auth_discrepancy", Boolean, nullable=False),
    Column("parameter_discrepancies_json", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_changes = Table(
    "api_schema_changes",
    SCHEMA_METADATA,
    Column("change_id", String(64), primary_key=True),
    Column("baseline_snapshot_id", String(64), nullable=False),
    Column("current_snapshot_id", String(64), nullable=False),
    Column("spec_key", String(512), nullable=False),
    Column("category", String(64), nullable=False),
    Column("change_type", String(32), nullable=False),
    Column("impact", String(64), nullable=False),
    Column("subject_path", Text, nullable=False),
    Column("before_summary", Text, nullable=True),
    Column("after_summary", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

t_sources = Table(
    "api_schema_sources",
    SCHEMA_METADATA,
    Column("source_id", String(64), primary_key=True),
    Column("session_id", String(64), nullable=False),
    Column("source_type", String(64), nullable=False),
    Column("source_ref", Text, nullable=False),
    Column("status", String(32), nullable=False),
    Column("http_status", Integer, nullable=True),
    Column("content_type", String(256), nullable=True),
    Column("byte_size", Integer, nullable=True),
    Column("error_message", Text, nullable=True),
    Column("recorded_at", DateTime(timezone=True), nullable=False),
)


class ApiSchemaRepository:
    """SQLite persistence repository for Stage 35 schema artifacts."""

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
            SCHEMA_METADATA.create_all(self._engine, checkfirst=True)
            self._ensured = True

    def save_session(self, session: ApiSchemaSession) -> None:
        self._ensure_tables()
        counts = session.summary_counts
        with self._engine.begin() as conn:
            conn.execute(delete(t_sources).where(t_sources.c.session_id == session.session_id))
            conn.execute(delete(t_correlations).where(t_correlations.c.session_id == session.session_id))
            conn.execute(delete(t_documents).where(t_documents.c.session_id == session.session_id))
            conn.execute(delete(t_sessions).where(t_sessions.c.session_id == session.session_id))

            conn.execute(
                t_sessions.insert().values(
                    session_id=session.session_id,
                    target=session.target,
                    profile=session.profile,
                    status=session.status,
                    specs_discovered=counts["specs_discovered"],
                    specs_parsed=counts["specs_parsed"],
                    specs_valid=counts["specs_valid"],
                    total_operations=counts["total_operations"],
                    total_parameters=counts["total_parameters"],
                    total_components=counts["total_components"],
                    total_security_schemes=counts["total_security_schemes"],
                    total_references=counts["total_references"],
                    unresolved_references=counts["unresolved_references"],
                    matched_operations=counts["matched_operations"],
                    undocumented_endpoints=counts["undocumented_endpoints"],
                    documented_only_operations=counts["documented_only_operations"],
                    created_at=session.created_at,
                    completed_at=session.completed_at,
                    config_json=session.config.model_dump_json(),
                    metrics_json=session.coverage.model_dump_json(),
                )
            )

            for spec in session.specs:
                conn.execute(
                    t_documents.insert().values(
                        spec_id=spec.spec_id,
                        session_id=session.session_id,
                        target=spec.target,
                        format_family=spec.format_family.value,
                        declared_version=spec.declared_version,
                        detected_format=spec.detected_format.value,
                        source_kind=spec.source_kind.value,
                        source_location=spec.source_location,
                        canonical_url=spec.canonical_url,
                        content_sha256=spec.content_sha256,
                        title=spec.title,
                        api_version=spec.api_version,
                        description=spec.description,
                        validation_status=spec.validation_status.value,
                        is_supported=spec.is_supported,
                        is_partial=spec.is_partial,
                        operation_count=len(spec.operations),
                        parameter_count=spec.parameter_count,
                        component_count=len(spec.components),
                        security_scheme_count=len(spec.security_schemes),
                        unresolved_ref_count=spec.unresolved_ref_count,
                        servers_json=json.dumps([s.model_dump(mode="json") for s in spec.servers]),
                        tags_json=json.dumps(spec.tags),
                        security_requirements_json=json.dumps([s.model_dump(mode="json") for s in spec.global_security]),
                        external_docs_json=spec.external_docs.model_dump_json() if spec.external_docs else None,
                        validation_issues_json=json.dumps([i.model_dump(mode="json") for i in spec.validation_issues]),
                        raw_redacted_text=spec.raw_redacted_text,
                        parsed_at=spec.parsed_at,
                    )
                )

                for srv in spec.servers:
                    conn.execute(
                        t_servers.insert().values(
                            server_id=srv.server_id,
                            spec_id=spec.spec_id,
                            url=srv.url,
                            description=srv.description,
                            resolved_base_url=srv.resolved_base_url,
                            variables_json=json.dumps(srv.variables),
                            is_relative=srv.is_relative,
                        )
                    )

                for cmp in spec.components:
                    conn.execute(
                        t_components.insert().values(
                            component_id=cmp.component_id,
                            spec_id=spec.spec_id,
                            component_kind=cmp.component_kind,
                            name=cmp.name,
                            json_pointer=cmp.json_pointer,
                            schema_type=cmp.schema_type,
                            required_fields_json=json.dumps(cmp.required_fields),
                            properties_json=json.dumps(cmp.properties),
                            composition_kind=cmp.composition_kind,
                            referenced_count=cmp.referenced_count,
                            description=cmp.description,
                        )
                    )

                for sec in spec.security_schemes:
                    conn.execute(
                        t_security_schemes.insert().values(
                            scheme_id=sec.scheme_id,
                            spec_id=spec.spec_id,
                            scheme_name=sec.scheme_name,
                            scheme_type=sec.scheme_type,
                            http_scheme=sec.http_scheme,
                            bearer_format=sec.bearer_format,
                            api_key_name=sec.api_key_name,
                            api_key_in=sec.api_key_in,
                            flows_json=json.dumps(sec.flows),
                            open_id_connect_url=sec.open_id_connect_url,
                            scopes_json=json.dumps(sec.scopes),
                            is_global=sec.is_global,
                            description=sec.description,
                        )
                    )

                for ref in spec.references:
                    conn.execute(
                        t_references.insert().values(
                            ref_id=ref.ref_id,
                            spec_id=spec.spec_id,
                            source_pointer=ref.source_pointer,
                            raw_ref=ref.raw_ref,
                            ref_kind=ref.ref_kind.value,
                            resolution_status=ref.resolution_status.value,
                            target_pointer=ref.target_pointer,
                            target_component_name=ref.target_component_name,
                            detail=ref.detail,
                        )
                    )

                for op in spec.operations:
                    conn.execute(
                        t_operations.insert().values(
                            op_id=op.op_id,
                            spec_id=spec.spec_id,
                            session_id=session.session_id,
                            operation_id=op.operation_id,
                            path=op.path,
                            normalized_path=op.normalized_path,
                            http_method=op.http_method,
                            base_url=op.base_url,
                            summary=op.summary,
                            description=op.description,
                            tags_json=json.dumps(op.tags),
                            deprecated=op.deprecated,
                            consumes_json=json.dumps(op.consumes),
                            produces_json=json.dumps(op.produces),
                            security_json=json.dumps([s.model_dump(mode="json") for s in op.security_requirements]),
                            external_docs_json=op.external_docs.model_dump_json() if op.external_docs else None,
                            servers_json=json.dumps([s.model_dump(mode="json") for s in op.servers]),
                            correlation_status=op.correlation_status,
                            source_order=op.source_order,
                        )
                    )
                    for p in op.parameters:
                        conn.execute(
                            t_parameters.insert().values(
                                param_id=p.param_id,
                                op_id=op.op_id,
                                spec_id=spec.spec_id,
                                name=p.name,
                                location=p.location,
                                required=p.required,
                                deprecated=p.deprecated,
                                schema_type=p.schema_type,
                                schema_format=p.schema_format,
                                enum_json=json.dumps(p.enum_values),
                                default_value_redacted=p.default_value_redacted,
                                pattern=p.pattern,
                                description=p.description,
                                schema_ref=p.schema_ref,
                            )
                        )
                    for rb in op.request_bodies:
                        conn.execute(
                            t_request_bodies.insert().values(
                                body_id=rb.body_id,
                                op_id=op.op_id,
                                spec_id=spec.spec_id,
                                content_type=rb.content_type,
                                required=rb.required,
                                schema_ref=rb.schema_ref,
                                schema_summary_json=json.dumps(rb.schema_summary),
                                required_fields_json=json.dumps(rb.required_fields),
                                field_count=rb.field_count,
                                description=rb.description,
                            )
                        )
                    for r in op.responses:
                        conn.execute(
                            t_responses.insert().values(
                                resp_id=r.resp_id,
                                op_id=op.op_id,
                                spec_id=spec.spec_id,
                                status_code=r.status_code,
                                content_type=r.content_type,
                                description=r.description,
                                schema_ref=r.schema_ref,
                                schema_summary_json=json.dumps(r.schema_summary),
                                headers_json=json.dumps(r.headers),
                            )
                        )

            for snap in session.snapshots:
                conn.execute(
                    t_snapshots.insert().values(
                        snapshot_id=snap.snapshot_id,
                        spec_id=snap.spec_id,
                        content_sha256=snap.content_sha256,
                        canonical_key=snap.canonical_key,
                        declared_version=snap.declared_version,
                        operation_count=snap.operation_count,
                        raw_redacted_text=snap.raw_redacted_text,
                        normalized_digest_json=json.dumps(snap.normalized_digest),
                        created_at=snap.created_at,
                    )
                )

            for cor in session.correlations:
                conn.execute(
                    t_correlations.insert().values(
                        correlation_id=cor.correlation_id,
                        session_id=session.session_id,
                        spec_id=cor.spec_id,
                        op_id=cor.op_id,
                        endpoint_id=cor.endpoint_id,
                        classification=cor.classification.value,
                        confidence=cor.confidence,
                        match_reasons_json=json.dumps(cor.match_reasons),
                        spec_path=cor.spec_path,
                        spec_method=cor.spec_method,
                        endpoint_path=cor.endpoint_path,
                        endpoint_method=cor.endpoint_method,
                        auth_discrepancy=cor.auth_discrepancy,
                        parameter_discrepancies_json=json.dumps(cor.parameter_discrepancies),
                        created_at=cor.created_at,
                    )
                )

            for src in session.sources:
                conn.execute(
                    t_sources.insert().values(
                        source_id=src.source_id,
                        session_id=session.session_id,
                        source_type=src.source_type.value,
                        source_ref=src.source_ref,
                        status=src.status.value,
                        http_status=src.http_status,
                        content_type=src.content_type,
                        byte_size=src.byte_size,
                        error_message=src.error_message,
                        recorded_at=src.recorded_at,
                    )
                )

    def save_changes(self, changes: List[SchemaChangeRecord]) -> None:
        if not changes:
            return
        self._ensure_tables()
        with self._engine.begin() as conn:
            for ch in changes:
                conn.execute(
                    t_changes.insert().values(
                        change_id=ch.change_id,
                        baseline_snapshot_id=ch.baseline_snapshot_id,
                        current_snapshot_id=ch.current_snapshot_id,
                        spec_key=ch.spec_key,
                        category=ch.category.value,
                        change_type=ch.change_type.value,
                        impact=ch.impact.value,
                        subject_path=ch.subject_path,
                        before_summary=ch.before_summary,
                        after_summary=ch.after_summary,
                        created_at=ch.created_at,
                    )
                )

    def list_sessions_rows(self, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        self._ensure_tables()
        with self._engine.connect() as conn:
            rows = conn.execute(
                select(t_sessions).order_by(desc(t_sessions.c.created_at)).limit(limit).offset(offset)
            ).mappings()
            return [dict(r) for r in rows]

    def list_snapshots_rows(self, canonical_key: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        self._ensure_tables()
        with self._engine.connect() as conn:
            stmt = select(t_snapshots).order_by(desc(t_snapshots.c.created_at)).limit(limit)
            if canonical_key:
                stmt = stmt.where(t_snapshots.c.canonical_key == canonical_key)
            return [dict(r) for r in conn.execute(stmt).mappings()]
