"""
ReconX Stage 36 — Central Parameter & Query-String Orchestrator (`api_param_service`).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.api_parameters.catalogue import resolve_stage36_config
from reconx.core.api_parameters.correlator import ParameterCorrelator
from reconx.core.api_parameters.exporter import ParameterExporter
from reconx.core.api_parameters.graph import ParameterGraphAdapter
from reconx.core.api_parameters.history import ParameterHistoryTracker
from reconx.core.api_parameters.ingestion import StageParameterIngestor
from reconx.core.api_parameters.models import (
    BodyPropertyRecord,
    GraphQLParamRecord,
    HeaderCookieRecord,
    ParameterConfig,
    ParameterConflictRecord,
    ParameterCorrelationRecord,
    ParameterDiffReport,
    ParameterRecord,
    ParameterSession,
    ParameterSnapshot,
    QueryStringStructure,
    SharedParameterGroup,
)
from reconx.core.http.models import HttpResponseObservation


class ApiParameterService:
    """Master orchestrator for Stage 36 API Parameter & Query-String Intelligence."""

    def __init__(self, db_url: Optional[str] = None) -> None:
        self.ingestor = StageParameterIngestor()
        self.correlator = ParameterCorrelator()
        self.graph_adapter = ParameterGraphAdapter()
        self.history = ParameterHistoryTracker()
        self._db_url = db_url
        self._repo = None
        self._sessions: Dict[str, ParameterSession] = {}
        self._snapshots: Dict[str, ParameterSnapshot] = {}
        self._cancelled: set[str] = set()

    @property
    def repo(self):
        if self._repo is None:
            from reconx.core.api_parameters.persistence import ApiParameterRepository

            self._repo = ApiParameterRepository(db_url=self._db_url)
        return self._repo

    def cancel_session(self, session_id: str) -> bool:
        self._cancelled.add(session_id)
        sess = self._sessions.get(session_id)
        if sess is not None:
            sess.cancelled = True
            sess.status = "cancelled"
            sess.completed_at = datetime.now(timezone.utc)
            self._persist_safe(sess)
            return True
        return False

    def _is_cancelled(self, session_id: str) -> bool:
        return session_id in self._cancelled

    def _persist_safe(self, session: ParameterSession) -> None:
        try:
            self.repo.save_session(session)
        except Exception:
            pass

    def build_inventory(
        self,
        target: str,
        *,
        profile: Optional[str] = None,
        config: Optional[ParameterConfig] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        stage34_session_id: Optional[str] = None,
        stage35_session_id: Optional[str] = None,
        stage33_session_id: Optional[str] = None,
        raw_urls: Optional[List[str]] = None,
        raw_js_sources: Optional[List[Tuple[str, str]]] = None,
        raw_json_bodies: Optional[List[Tuple[str, str, str]]] = None,
        http_observations: Optional[List[HttpResponseObservation]] = None,
        session_id: Optional[str] = None,
    ) -> ParameterSession:
        resolved_cfg, _, warn_list = resolve_stage36_config(
            config, profile=profile, explicit_overrides=explicit_overrides
        )
        session = ParameterSession(
            target=target,
            profile=resolved_cfg.profile,
            status="running",
            config=resolved_cfg,
            warnings=list(warn_list),
        )
        if session_id:
            session.session_id = session_id
        self._sessions[session.session_id] = session

        if resolved_cfg.enable_parameter_intelligence is False:
            session.status = "disabled"
            session.completed_at = datetime.now(timezone.utc)
            session.warnings.append("Stage 36 enable_parameter_intelligence is explicitly OFF.")
            self._persist_safe(session)
            return session

        raw_params, qs_structs, body_props, hc_recs, gql_recs, src_recs = self.ingestor.collect_all(
            target=target,
            config=resolved_cfg,
            stage34_session_id=stage34_session_id,
            stage35_session_id=stage35_session_id,
            stage33_session_id=stage33_session_id,
            raw_urls=raw_urls,
            raw_js_sources=raw_js_sources,
            raw_json_bodies=raw_json_bodies,
            http_observations=http_observations,
            is_cancelled=lambda: self._is_cancelled(session.session_id),
        )

        for s in src_recs:
            s.session_id = session.session_id
        for q in qs_structs:
            q.session_id = session.session_id
        for b in body_props:
            b.session_id = session.session_id
        for h in hc_recs:
            h.session_id = session.session_id
        for g in gql_recs:
            g.session_id = session.session_id

        merged, correlations, conflicts, shared = self.correlator.correlate(
            raw_params,
            config=resolved_cfg,
            session_id=session.session_id,
        )

        # Link auxiliary structured records cleanly to canonical param_key_ids
        by_ep_struct: Dict[Tuple[str, str], str] = {}
        by_struct_name: Dict[Tuple[str, str], str] = {}
        by_loc_name: Dict[Tuple[str, str], str] = {}
        by_name: Dict[str, str] = {}
        for rec in merged:
            by_ep_struct.setdefault((rec.endpoint_path, rec.structural_path), rec.param_key_id)
            by_ep_struct.setdefault((rec.endpoint_path, rec.normalized_name.lower()), rec.param_key_id)
            by_struct_name.setdefault((rec.structural_path, rec.original_name), rec.param_key_id)
            by_loc_name.setdefault((rec.location.value, rec.normalized_name.lower()), rec.param_key_id)
            by_name.setdefault(rec.normalized_name.lower(), rec.param_key_id)

        for q in qs_structs:
            q.param_key_id = (
                by_ep_struct.get((q.endpoint_path, q.normalized_key.lower()))
                or by_loc_name.get(("query", q.normalized_key.lower()))
                or by_name.get(q.normalized_key.lower())
                or ""
            )
        for b in body_props:
            b.param_key_id = (
                by_struct_name.get((b.structural_path, b.property_name))
                or by_loc_name.get(("request_body", b.property_name.lower()))
                or by_loc_name.get(("response_body", b.property_name.lower()))
                or by_name.get(b.property_name.lower())
                or ""
            )
        for h in hc_recs:
            h.param_key_id = (
                by_loc_name.get((h.kind, h.normalized_name.lower()))
                or by_name.get(h.normalized_name.lower())
                or ""
            )
        for g in gql_recs:
            expected_loc = "graphql_variable" if g.param_kind == "variable" else "graphql_argument"
            prefix = "$" if g.param_kind == "variable" else ""
            spath = f"{g.operation_name}.{prefix}{g.param_name}" if g.operation_name else f"{prefix}{g.param_name}"
            g.param_key_id = (
                by_struct_name.get((spath, g.param_name))
                or by_loc_name.get((expected_loc, g.param_name.lower()))
                or by_name.get(g.param_name.lower())
                or ""
            )

        session.parameters = merged
        session.query_structures = qs_structs
        session.body_properties = body_props
        session.header_cookies = hc_recs
        session.graphql_params = gql_recs
        session.correlations = correlations
        session.conflicts = conflicts
        session.shared_groups = shared
        session.sources = src_recs

        if resolved_cfg.enable_snapshot_creation is not False:
            snap = self.history.create_snapshot(session.session_id, target, merged)
            session.snapshots.append(snap)
            self._snapshots[snap.snapshot_id] = snap

        if merged:
            self.graph_adapter.project(target, merged, shared)

        if self._is_cancelled(session.session_id):
            session.cancelled = True
            session.status = "cancelled"
        else:
            session.status = "completed"
        session.completed_at = datetime.now(timezone.utc)
        self._persist_safe(session)
        return session

    def get_session(self, session_id: str) -> Optional[ParameterSession]:
        return self._sessions.get(session_id)

    def list_sessions(self, *, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        ordered = sorted(self._sessions.values(), key=lambda s: s.created_at, reverse=True)
        out: List[Dict[str, Any]] = []
        for s in ordered[offset : offset + limit]:
            out.append({
                "session_id": s.session_id,
                "target": s.target,
                "profile": s.profile,
                "status": s.status,
                "created_at": s.created_at.isoformat(),
                **s.summary_counts,
            })
        if not out:
            try:
                for row in self.repo.list_sessions_rows(limit=limit, offset=offset):
                    out.append({
                        "session_id": row["session_id"],
                        "target": row["target"],
                        "profile": row["profile"],
                        "status": row["status"],
                        "total_parameters": row["total_parameters"],
                        "total_occurrences": row["total_occurrences"],
                        "created_at": str(row["created_at"]),
                    })
            except Exception:
                pass
        return out

    def query_parameters(
        self,
        session_id: str,
        *,
        application: Optional[str] = None,
        host: Optional[str] = None,
        endpoint: Optional[str] = None,
        method: Optional[str] = None,
        location: Optional[str] = None,
        structural_type: Optional[str] = None,
        source_stage: Optional[str] = None,
        sensitivity: Optional[str] = None,
        requiredness: Optional[str] = None,
        name_contains: Optional[str] = None,
        semantic_category: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[ParameterRecord]:
        sess = self._sessions.get(session_id)
        if not sess:
            return []
        res: List[ParameterRecord] = []
        for p in sess.parameters:
            if application and application.lower() not in p.application.lower():
                continue
            if host and host.lower() not in p.host.lower():
                continue
            if endpoint and endpoint.lower() not in p.endpoint_path.lower():
                continue
            if method and p.http_method.upper() != method.upper():
                continue
            if location and p.location.value.lower() != location.lower():
                continue
            if structural_type and p.structural_type.value.lower() != structural_type.lower():
                continue
            if source_stage and not any(o.source_stage.lower() == source_stage.lower() for o in p.occurrences):
                continue
            if sensitivity and p.sensitivity_label.value.lower() != sensitivity.lower():
                continue
            if requiredness and p.requiredness.value.lower() != requiredness.lower():
                continue
            if semantic_category and p.semantic_category.value.lower() != semantic_category.lower():
                continue
            if name_contains and (
                name_contains.lower() not in p.original_name.lower()
                and name_contains.lower() not in p.structural_path.lower()
            ):
                continue
            res.append(p)
        return res[offset : offset + limit]

    def get_parameter_detail(self, session_id: str, param_key_id: str) -> Optional[ParameterRecord]:
        sess = self._sessions.get(session_id)
        if not sess:
            return None
        for p in sess.parameters:
            if p.param_key_id == param_key_id:
                return p
        return None

    def get_query_structures(self, session_id: str, *, limit: int = 200, offset: int = 0) -> List[QueryStringStructure]:
        sess = self._sessions.get(session_id)
        return sess.query_structures[offset : offset + limit] if sess else []

    def get_body_properties(self, session_id: str, *, limit: int = 200, offset: int = 0) -> List[BodyPropertyRecord]:
        sess = self._sessions.get(session_id)
        return sess.body_properties[offset : offset + limit] if sess else []

    def get_header_cookies(self, session_id: str, *, kind: Optional[str] = None, limit: int = 200, offset: int = 0) -> List[HeaderCookieRecord]:
        sess = self._sessions.get(session_id)
        if not sess:
            return []
        items = [h for h in sess.header_cookies if not kind or h.kind == kind.lower()]
        return items[offset : offset + limit]

    def get_graphql_params(self, session_id: str, *, limit: int = 200, offset: int = 0) -> List[GraphQLParamRecord]:
        sess = self._sessions.get(session_id)
        return sess.graphql_params[offset : offset + limit] if sess else []

    def get_correlations(self, session_id: str, *, limit: int = 200, offset: int = 0) -> List[ParameterCorrelationRecord]:
        sess = self._sessions.get(session_id)
        return sess.correlations[offset : offset + limit] if sess else []

    def get_conflicts(self, session_id: str, *, kind: Optional[str] = None, limit: int = 200, offset: int = 0) -> List[ParameterConflictRecord]:
        sess = self._sessions.get(session_id)
        if not sess:
            return []
        items = [c for c in sess.conflicts if not kind or c.conflict_kind.value == kind.lower()]
        return items[offset : offset + limit]

    def get_shared_groups(self, session_id: str, *, limit: int = 100, offset: int = 0) -> List[SharedParameterGroup]:
        sess = self._sessions.get(session_id)
        return sess.shared_groups[offset : offset + limit] if sess else []

    def compare_snapshots(self, baseline_snapshot_id: str, current_snapshot_id: str) -> ParameterDiffReport:
        b = self._snapshots.get(baseline_snapshot_id)
        c = self._snapshots.get(current_snapshot_id)
        if not b or not c:
            raise ValueError("One or both parameter snapshot IDs were not found.")
        rep = self.history.compare_snapshots(b, c)
        try:
            self.repo.save_changes(rep.changes)
        except Exception:
            pass
        return rep

    def compare_sessions(self, session_id_1: str, session_id_2: str) -> ParameterDiffReport:
        s1 = self._sessions.get(session_id_1)
        s2 = self._sessions.get(session_id_2)
        if not s1 or not s2 or not s1.snapshots or not s2.snapshots:
            raise ValueError("Both Stage 36 sessions must exist and contain at least one snapshot.")
        return self.compare_snapshots(s1.snapshots[0].snapshot_id, s2.snapshots[0].snapshot_id)

    def export_session(self, session_id: str, fmt: str = "json") -> str:
        sess = self._sessions.get(session_id)
        if not sess:
            raise ValueError(f"Parameter intelligence session '{session_id}' not found.")
        return ParameterExporter.export(sess, fmt=fmt)


api_param_service = ApiParameterService()
