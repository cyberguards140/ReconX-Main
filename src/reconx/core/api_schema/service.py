"""
ReconX Stage 35 — Central Orchestrator Service (`api_schema_service`).

Coordinates discovery, local file/raw import, SSRF-hardened authorized retrieval,
bounded parsing, internal $ref resolution, validation, cross-stage correlation,
topology projection, immutable snapshot persistence, diffing, cancellation, and exports.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import hashlib
import json
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.api_schema.catalogue import (
    STAGE35_PROFILES,
    resolve_stage35_config,
)
from reconx.core.api_schema.correlator import SchemaEndpointCorrelator
from reconx.core.api_schema.discovery import (
    SafeSpecRetriever,
    gather_cross_stage_intelligence,
)
from reconx.core.api_schema.exporter import SchemaExporter
from reconx.core.api_schema.graph import SchemaGraphAdapter
from reconx.core.api_schema.history import SchemaHistoryTracker
from reconx.core.api_schema.models import (
    ApiSchemaConfig,
    ApiSchemaSession,
    CorrelationCoverageSummary,
    NormalizedComponent,
    NormalizedOperation,
    NormalizedParameter,
    NormalizedRefRecord,
    NormalizedSecurityScheme,
    NormalizedSpecDocument,
    RepresentationFormat,
    RetrievalStatus,
    SchemaDiffReport,
    SchemaSnapshot,
    SourceKind,
    SourceRecord,
    SpecValidationIssue,
    SpecValidationStatus,
    ValidationSeverity,
)
from reconx.core.api_schema.parsers import SpecParserEngine
from reconx.core.api_schema.security import validate_local_import_path


class ApiSchemaService:
    """Authoritative orchestrator service for Stage 35 API Schema Intelligence."""

    def __init__(self, db_url: Optional[str] = None) -> None:
        self.parser = SpecParserEngine()
        self.retriever = SafeSpecRetriever()
        self.correlator = SchemaEndpointCorrelator()
        self.graph_adapter = SchemaGraphAdapter()
        self.history = SchemaHistoryTracker()
        self._db_url = db_url
        self._repo = None
        self._sessions: Dict[str, ApiSchemaSession] = {}
        self._snapshots: Dict[str, SchemaSnapshot] = {}
        self._cancelled_sessions: set[str] = set()

    @property
    def repo(self):
        if self._repo is None:
            from reconx.core.api_schema.persistence import ApiSchemaRepository

            self._repo = ApiSchemaRepository(db_url=self._db_url)
        return self._repo

    def cancel_session(self, session_id: str) -> bool:
        """Mark an active or stored session as cancelled cleanly."""
        self._cancelled_sessions.add(session_id)
        sess = self._sessions.get(session_id)
        if sess is not None:
            sess.cancelled = True
            sess.status = "cancelled"
            sess.completed_at = datetime.now(timezone.utc)
            self._persist_safe(sess)
            return True
        return False

    def _is_cancelled(self, session_id: str) -> bool:
        return session_id in self._cancelled_sessions

    def _persist_safe(self, session: ApiSchemaSession) -> None:
        try:
            self.repo.save_session(session)
        except Exception:
            # Fail safely into memory index without losing session state if DB locked/unavailable
            pass

    def import_raw_specs(
        self,
        *,
        target: str = "inline",
        raw_specs: List[Tuple[str, str, SourceKind]],
        config: Optional[ApiSchemaConfig] = None,
        profile: Optional[str] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        correlate_stage34: Optional[bool] = None,
        stage34_session_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> ApiSchemaSession:
        """
        Synchronously parse, validate, correlate, and snapshot raw/local schema inputs.
        Each entry in `raw_specs` is `(source_label, raw_text, source_kind)`.
        """
        overrides = dict(explicit_overrides or {})
        if correlate_stage34 is not None:
            overrides["enable_stage34_correlation"] = correlate_stage34
        resolved_cfg, _ = resolve_stage35_config(config, profile=profile, explicit_overrides=overrides)

        session = ApiSchemaSession(
            target=target,
            profile=resolved_cfg.profile,
            status="running",
            config=resolved_cfg,
        )
        if session_id:
            session.session_id = session_id

        self._sessions[session.session_id] = session
        seen_hashes: set[str] = set()

        for src_label, raw_text, s_kind in raw_specs:
            if self._is_cancelled(session.session_id):
                session.status = "cancelled"
                session.cancelled = True
                break
            try:
                spec = self.parser.parse_raw(
                    raw_text,
                    target=target,
                    source_kind=s_kind,
                    source_location=src_label,
                    canonical_url=src_label if s_kind == SourceKind.URL else None,
                    config=resolved_cfg,
                )
                spec.session_id = session.session_id
                for op in spec.operations:
                    op.session_id = session.session_id
                # Deduplicate identical parsed contents within same session while tracking source
                if spec.content_sha256 in seen_hashes:
                    session.warnings.append(f"Duplicate specification content SHA-256 detected for '{src_label}'.")
                seen_hashes.add(spec.content_sha256)
                session.specs.append(spec)
                session.sources.append(
                    SourceRecord(
                        session_id=session.session_id,
                        source_type=s_kind,
                        source_ref=src_label,
                        status=RetrievalStatus.IMPORTED,
                        byte_size=len(raw_text.encode("utf-8", errors="replace")),
                    )
                )
            except Exception as exc:
                err_sha = hashlib.sha256(src_label.encode("utf-8", errors="replace")).hexdigest()
                failed_spec = NormalizedSpecDocument(
                    session_id=session.session_id,
                    target=target,
                    source_kind=s_kind,
                    source_location=src_label,
                    content_sha256=err_sha,
                    validation_status=SpecValidationStatus.IMPORT_FAILED,
                    is_supported=False,
                    validation_issues=[
                        SpecValidationIssue(
                            severity=ValidationSeverity.ERROR,
                            code="IMPORT_OR_PARSE_ERROR",
                            message=str(exc),
                        )
                    ],
                )
                session.specs.append(failed_spec)
                session.sources.append(
                    SourceRecord(
                        session_id=session.session_id,
                        source_type=s_kind,
                        source_ref=src_label,
                        status=RetrievalStatus.FAILED,
                        error_message=str(exc),
                    )
                )

        return self._finalize_session(session, resolved_cfg, stage34_session_id=stage34_session_id)

    def import_local_file(
        self,
        file_path: str,
        *,
        target: str = "local",
        config: Optional[ApiSchemaConfig] = None,
        profile: Optional[str] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        stage34_session_id: Optional[str] = None,
    ) -> ApiSchemaSession:
        resolved_cfg, _ = resolve_stage35_config(config, profile=profile, explicit_overrides=explicit_overrides)
        if not resolved_cfg.enable_local_import:
            raise PermissionError("Local file import is explicitly disabled (enable_local_import=False).")

        safe_path = validate_local_import_path(
            file_path,
            base_import_dir=resolved_cfg.base_import_dir,
            max_bytes=resolved_cfg.max_spec_size_bytes,
        )
        raw_text = safe_path.read_text(encoding="utf-8", errors="replace")
        return self.import_raw_specs(
            target=target,
            raw_specs=[(str(safe_path), raw_text, SourceKind.FILE)],
            config=resolved_cfg,
            profile=resolved_cfg.profile,
            stage34_session_id=stage34_session_id,
        )

    async def discover_and_analyze(
        self,
        target: str,
        *,
        local_files: Optional[List[str]] = None,
        spec_urls: Optional[List[str]] = None,
        inline_specs: Optional[List[Tuple[str, str]]] = None,
        config: Optional[ApiSchemaConfig] = None,
        profile: Optional[str] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        stage34_session_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> ApiSchemaSession:
        """
        Full async Stage 35 discovery & intelligence workflow:
          1. Resolve tri-state config & profile
          2. Passively gather Stage 34/33/25/30/27 signals
          3. Import safe local files / inline payloads
          4. Optionally execute authorized SSRF-hardened GET retrieval (`enable_retrieval=True`)
          5. Optionally probe bounded candidate paths (`enable_candidate_probing=True`)
          6. Correlate, project graph, persist snapshots & DB tables
        """
        resolved_cfg, _ = resolve_stage35_config(config, profile=profile, explicit_overrides=explicit_overrides)
        session = ApiSchemaSession(
            target=target,
            profile=resolved_cfg.profile,
            status="running",
            config=resolved_cfg,
        )
        if session_id:
            session.session_id = session_id
        self._sessions[session.session_id] = session

        # Step 1: Passive cross-stage discovery
        discovered_sources: List[SourceRecord] = []
        observed_endpoints = []
        frontend_links: Dict[str, List[str]] = {}
        if resolved_cfg.enable_discovery:
            discovered_sources, observed_endpoints, frontend_links = gather_cross_stage_intelligence(
                target, stage34_session_id=stage34_session_id
            )
            for s in discovered_sources:
                s.session_id = session.session_id
            session.sources.extend(discovered_sources)

        raw_inputs: List[Tuple[str, str, SourceKind]] = []

        # Step 2: Local files
        for fp in (local_files or []):
            if not resolved_cfg.enable_local_import:
                session.sources.append(
                    SourceRecord(
                        session_id=session.session_id,
                        source_type=SourceKind.FILE,
                        source_ref=fp,
                        status=RetrievalStatus.SKIPPED_PASSIVE,
                        error_message="enable_local_import explicitly OFF",
                    )
                )
                continue
            try:
                safe_p = validate_local_import_path(
                    fp,
                    base_import_dir=resolved_cfg.base_import_dir,
                    max_bytes=resolved_cfg.max_spec_size_bytes,
                )
                raw_inputs.append((str(safe_p), safe_p.read_text(encoding="utf-8", errors="replace"), SourceKind.FILE))
            except Exception as exc:
                session.sources.append(
                    SourceRecord(
                        session_id=session.session_id,
                        source_type=SourceKind.FILE,
                        source_ref=fp,
                        status=RetrievalStatus.FAILED,
                        error_message=str(exc),
                    )
                )

        # Step 3: Inline payloads
        for lbl, payload in (inline_specs or []):
            raw_inputs.append((lbl, payload, SourceKind.INLINE))

        # Step 4: Explicit URLs + discovered schema URLs (only fetched if enable_retrieval is True)
        candidate_url_set: List[str] = list(spec_urls or [])
        for src in discovered_sources:
            if src.source_ref not in candidate_url_set:
                candidate_url_set.append(src.source_ref)

        for u in candidate_url_set:
            if self._is_cancelled(session.session_id):
                session.cancelled = True
                session.status = "cancelled"
                break
            src_rec, body = await self.retriever.fetch_url(
                u, resolved_cfg, is_cancelled=lambda: self._is_cancelled(session.session_id)
            )
            src_rec.session_id = session.session_id
            session.sources.append(src_rec)
            if body is not None:
                raw_inputs.append((src_rec.source_ref, body, SourceKind.URL))

        # Step 5: Opt-in candidate probing (OFF by default)
        if resolved_cfg.enable_retrieval and resolved_cfg.enable_candidate_probing and not self._is_cancelled(session.session_id):
            probe_results = await self.retriever.probe_candidates(
                target, resolved_cfg, is_cancelled=lambda: self._is_cancelled(session.session_id)
            )
            already_fetched = {r[0] for r in raw_inputs}
            for src_rec, body in probe_results:
                src_rec.session_id = session.session_id
                session.sources.append(src_rec)
                if body is not None and src_rec.source_ref not in already_fetched:
                    raw_inputs.append((src_rec.source_ref, body, SourceKind.URL))
                    already_fetched.add(src_rec.source_ref)

        # Parse all collected payloads
        for src_label, raw_text, s_kind in raw_inputs:
            if self._is_cancelled(session.session_id):
                session.cancelled = True
                session.status = "cancelled"
                break
            try:
                spec = self.parser.parse_raw(
                    raw_text,
                    target=target,
                    source_kind=s_kind,
                    source_location=src_label,
                    canonical_url=src_label if s_kind == SourceKind.URL else None,
                    config=resolved_cfg,
                )
                spec.session_id = session.session_id
                for op in spec.operations:
                    op.session_id = session.session_id
                session.specs.append(spec)
            except Exception as exc:
                err_sha = hashlib.sha256(src_label.encode("utf-8", errors="replace")).hexdigest()
                session.specs.append(
                    NormalizedSpecDocument(
                        session_id=session.session_id,
                        target=target,
                        source_kind=s_kind,
                        source_location=src_label,
                        content_sha256=err_sha,
                        validation_status=SpecValidationStatus.IMPORT_FAILED,
                        is_supported=False,
                        validation_issues=[
                            SpecValidationIssue(
                                severity=ValidationSeverity.ERROR,
                                code="PARSE_ERROR",
                                message=str(exc),
                            )
                        ],
                    )
                )

        return self._finalize_session(
            session,
            resolved_cfg,
            stage34_session_id=stage34_session_id,
            preloaded_endpoints=observed_endpoints,
            preloaded_links=frontend_links,
        )

    def _finalize_session(
        self,
        session: ApiSchemaSession,
        cfg: ApiSchemaConfig,
        *,
        stage34_session_id: Optional[str] = None,
        preloaded_endpoints: Optional[List[Any]] = None,
        preloaded_links: Optional[Dict[str, List[str]]] = None,
    ) -> ApiSchemaSession:
        # Cross-stage endpoints & frontend assets
        observed_endpoints = preloaded_endpoints
        frontend_links = preloaded_links
        if observed_endpoints is None or frontend_links is None:
            _, eps, links = gather_cross_stage_intelligence(
                session.target, stage34_session_id=stage34_session_id
            )
            if observed_endpoints is None:
                observed_endpoints = eps
            if frontend_links is None:
                frontend_links = links

        if not cfg.enable_stage33_asset_linking:
            frontend_links = {}

        if cfg.enable_stage34_correlation:
            corrs, cov = self.correlator.correlate(
                session.specs,
                observed_endpoints,
                frontend_links_by_path=frontend_links,
                session_id=session.session_id,
            )
            session.correlations = corrs
            session.coverage = cov
        else:
            session.coverage = CorrelationCoverageSummary(
                total_documented_operations=sum(len(s.operations) for s in session.specs),
                total_observed_endpoints=len(observed_endpoints),
                documentation_absent=len(session.specs) == 0,
            )

        if cfg.enable_snapshot_history:
            for spec in session.specs:
                if spec.is_supported and spec.content_sha256:
                    snap = self.history.create_snapshot(spec)
                    session.snapshots.append(snap)
                    self._snapshots[snap.snapshot_id] = snap

        if cfg.enable_graph_projection and session.specs:
            self.graph_adapter.project(
                session.target,
                session.specs,
                session.correlations,
                frontend_links_by_path=frontend_links,
            )

        if not session.cancelled:
            session.status = "completed"
        session.completed_at = datetime.now(timezone.utc)
        self._persist_safe(session)
        return session

    def get_session(self, session_id: str) -> Optional[ApiSchemaSession]:
        return self._sessions.get(session_id)

    def list_sessions(self, *, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        sessions_sorted = sorted(self._sessions.values(), key=lambda s: s.created_at, reverse=True)
        out: List[Dict[str, Any]] = []
        for s in sessions_sorted[offset : offset + limit]:
            counts = s.summary_counts
            out.append({
                "session_id": s.session_id,
                "target": s.target,
                "profile": s.profile,
                "status": s.status,
                "created_at": s.created_at.isoformat(),
                **counts,
                "coverage_ratio": s.coverage.coverage_ratio,
            })
        if not out:
            # Fallback to persisted SQLite sessions across restarts
            try:
                rows = self.repo.list_sessions_rows(limit=limit, offset=offset)
                for r in rows:
                    out.append({
                        "session_id": r["session_id"],
                        "target": r["target"],
                        "profile": r["profile"],
                        "status": r["status"],
                        "specs_discovered": r["specs_discovered"],
                        "specs_parsed": r["specs_parsed"],
                        "specs_valid": r["specs_valid"],
                        "total_operations": r["total_operations"],
                        "created_at": str(r["created_at"]),
                    })
            except Exception:
                pass
        return out

    def get_operations(
        self,
        session_id: str,
        *,
        method: Optional[str] = None,
        path_contains: Optional[str] = None,
        tag: Optional[str] = None,
        deprecated: Optional[bool] = None,
        correlation_status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[NormalizedOperation]:
        sess = self._sessions.get(session_id)
        if not sess:
            return []
        ops: List[NormalizedOperation] = []
        for spec in sess.specs:
            for op in spec.operations:
                if method and op.http_method.upper() != method.upper():
                    continue
                if path_contains and path_contains.lower() not in op.normalized_path.lower():
                    continue
                if tag and not any(t.lower() == tag.lower() for t in op.tags):
                    continue
                if deprecated is not None and op.deprecated != deprecated:
                    continue
                if correlation_status and op.correlation_status != correlation_status:
                    continue
                ops.append(op)
        return ops[offset : offset + limit]

    def get_components(
        self, session_id: str, *, kind: Optional[str] = None, limit: int = 200, offset: int = 0
    ) -> List[NormalizedComponent]:
        sess = self._sessions.get(session_id)
        if not sess:
            return []
        comps: List[NormalizedComponent] = []
        for spec in sess.specs:
            for c in spec.components:
                if kind and c.component_kind != kind:
                    continue
                comps.append(c)
        return comps[offset : offset + limit]

    def get_security_schemes(self, session_id: str) -> List[NormalizedSecurityScheme]:
        sess = self._sessions.get(session_id)
        if not sess:
            return []
        return [sc for spec in sess.specs for sc in spec.security_schemes]

    def get_references(
        self, session_id: str, *, unresolved_only: bool = False, limit: int = 200, offset: int = 0
    ) -> List[NormalizedRefRecord]:
        sess = self._sessions.get(session_id)
        if not sess:
            return []
        refs: List[NormalizedRefRecord] = []
        for spec in sess.specs:
            for r in spec.references:
                if unresolved_only and r.resolution_status.value == "resolved":
                    continue
                refs.append(r)
        return refs[offset : offset + limit]

    def get_snapshot(self, snapshot_id: str) -> Optional[SchemaSnapshot]:
        return self._snapshots.get(snapshot_id)

    def compare_snapshots(self, baseline_snapshot_id: str, current_snapshot_id: str) -> SchemaDiffReport:
        s1 = self._snapshots.get(baseline_snapshot_id)
        s2 = self._snapshots.get(current_snapshot_id)
        if not s1 or not s2:
            raise ValueError("One or both schema snapshot IDs were not found.")
        report = self.history.compare_snapshots(s1, s2)
        try:
            self.repo.save_changes(report.changes)
        except Exception:
            pass
        return report

    def compare_sessions(self, session_id_1: str, session_id_2: str) -> SchemaDiffReport:
        sess1 = self._sessions.get(session_id_1)
        sess2 = self._sessions.get(session_id_2)
        if not sess1 or not sess2 or not sess1.snapshots or not sess2.snapshots:
            raise ValueError("Both sessions must exist and contain at least one snapshot.")
        return self.compare_snapshots(sess1.snapshots[0].snapshot_id, sess2.snapshots[0].snapshot_id)

    def export_session(self, session_id: str, fmt: str = "json") -> str:
        sess = self._sessions.get(session_id)
        if not sess:
            raise ValueError(f"Schema intelligence session '{session_id}' not found.")
        return SchemaExporter.export(sess, fmt=fmt)


api_schema_service = ApiSchemaService()
