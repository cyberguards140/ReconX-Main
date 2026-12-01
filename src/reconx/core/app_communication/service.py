"""
ReconX Stage 37 — Central Application Communication Mapping Orchestrator (`app_comm_service`).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.app_communication.catalogue import resolve_stage37_config
from reconx.core.app_communication.exporter import CommunicationExporter
from reconx.core.app_communication.graph import CommunicationGraphAdapter
from reconx.core.app_communication.history import CommunicationHistoryTracker
from reconx.core.app_communication.ingestion import StageCommunicationIngestor
from reconx.core.app_communication.matcher import CommunicationRelationshipMatcher
from reconx.core.app_communication.models import (
    AppCommConfig,
    AppCommSession,
    ApplicationApiGroupAssociation,
    ApplicationCommunicationRelationship,
    ApplicationIdentity,
    CommunicationDiffReport,
    CommunicationSnapshot,
    FrontendApiCallSiteRecord,
    FrontendApiClientRecord,
    FrontendAssetIdentity,
    FrontendParameterFlowRecord,
    PageIdentity,
    UnmatchedOrOrphanRecord,
)
from reconx.core.http.models import HttpResponseObservation
from reconx.core.topology.service import topology_service


class AppCommunicationService:
    """Master orchestrator for Stage 37 Frontend <-> Backend Application Communication Intelligence."""

    def __init__(self, db_url: Optional[str] = None) -> None:
        self.ingestor = StageCommunicationIngestor()
        self.matcher = CommunicationRelationshipMatcher()
        self.graph_adapter = CommunicationGraphAdapter()
        self.history = CommunicationHistoryTracker()
        self._db_url = db_url
        self._repo = None
        self._sessions: Dict[str, AppCommSession] = {}
        self._snapshots: Dict[str, CommunicationSnapshot] = {}
        self._cancelled: set[str] = set()

    @property
    def repo(self):
        if self._repo is None:
            from reconx.core.app_communication.persistence import AppCommunicationRepository

            self._repo = AppCommunicationRepository(db_url=self._db_url)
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

    def _persist_safe(self, session: AppCommSession) -> None:
        try:
            self.repo.save_session(session)
        except Exception:
            pass

    def build_communication_map(
        self,
        target: str,
        *,
        profile: Optional[str] = None,
        config: Optional[AppCommConfig] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        stage30_snapshot_id: Optional[str] = None,
        stage31_session_id: Optional[str] = None,
        stage32_session_id: Optional[str] = None,
        stage33_session_id: Optional[str] = None,
        stage34_session_id: Optional[str] = None,
        stage35_session_id: Optional[str] = None,
        stage36_session_id: Optional[str] = None,
        http_observations: Optional[List[HttpResponseObservation]] = None,
        raw_js_sources: Optional[List[Tuple[str, str]]] = None,
        raw_pages: Optional[List[Tuple[str, Optional[str]]]] = None,
        session_id: Optional[str] = None,
    ) -> AppCommSession:
        resolved_cfg, _, warn_list = resolve_stage37_config(
            config, profile=profile, explicit_overrides=explicit_overrides
        )
        session = AppCommSession(
            target=target,
            profile=resolved_cfg.profile,
            status="running",
            config=resolved_cfg,
            warnings=list(warn_list),
        )
        if session_id:
            session.session_id = session_id
        self._sessions[session.session_id] = session

        if resolved_cfg.enable_relationship_mapping is False:
            session.status = "disabled"
            session.completed_at = datetime.now(timezone.utc)
            session.warnings.append("Stage 37 enable_relationship_mapping is explicitly OFF.")
            self._persist_safe(session)
            return session

        if self._is_cancelled(session.session_id) and resolved_cfg.allow_cancellation is not False:
            session.cancelled = True
            session.status = "cancelled"
            session.completed_at = datetime.now(timezone.utc)
            self._persist_safe(session)
            return session

        ingested = self.ingestor.collect_all(
            target=target,
            config=resolved_cfg,
            stage30_snapshot_id=stage30_snapshot_id,
            stage31_session_id=stage31_session_id,
            stage32_session_id=stage32_session_id,
            stage33_session_id=stage33_session_id,
            stage34_session_id=stage34_session_id,
            stage35_session_id=stage35_session_id,
            stage36_session_id=stage36_session_id,
            http_observations=http_observations,
            raw_js_sources=raw_js_sources,
            raw_pages=raw_pages,
            is_cancelled=(
                (lambda: self._is_cancelled(session.session_id))
                if resolved_cfg.allow_cancellation is not False
                else None
            ),
        )

        applications = ingested["applications"]
        pages = ingested["pages"]
        assets = ingested["assets"]
        clients = ingested["clients"]
        call_sites = ingested["call_sites"]
        endpoints = ingested["endpoints"]
        api_groups = ingested["api_groups"]
        spec_operations = ingested["spec_operations"]
        parameters = ingested["parameters"]
        obs_list = ingested["http_observations"]

        matched = self.matcher.match_all(
            session_id=session.session_id,
            config=resolved_cfg,
            applications=applications,
            pages=pages,
            assets=assets,
            clients=clients,
            call_sites=call_sites,
            endpoints=endpoints,
            api_groups=api_groups,
            spec_operations=spec_operations,
            parameters=parameters,
            http_observations=obs_list,
        )

        session.applications = applications
        session.pages = pages
        session.assets = assets
        session.clients = clients
        session.call_sites = call_sites
        session.relationships = matched["relationships"]
        session.group_associations = matched["group_associations"]
        session.parameter_flows = matched["parameter_flows"]
        session.unmatched_orphans = matched["unmatched_orphans"]

        if resolved_cfg.enable_historical_comparison is not False:
            snap = self.history.create_snapshot(session.session_id, target, session.relationships)
            session.snapshots.append(snap)
            self._snapshots[snap.snapshot_id] = snap

        session.graph_metrics = self.graph_adapter.project(session)

        if self._is_cancelled(session.session_id) and resolved_cfg.allow_cancellation is not False:
            session.cancelled = True
            session.status = "cancelled"
        else:
            session.status = "completed"
        session.completed_at = datetime.now(timezone.utc)
        self._persist_safe(session)
        return session

    def get_session(self, session_id: str) -> Optional[AppCommSession]:
        return self._sessions.get(session_id)

    def list_sessions(self, *, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        ordered = sorted(self._sessions.values(), key=lambda s: s.created_at, reverse=True)
        out: List[Dict[str, Any]] = []
        for s in ordered[offset : offset + limit]:
            out.append(
                {
                    "session_id": s.session_id,
                    "target": s.target,
                    "profile": s.profile,
                    "status": s.status,
                    "created_at": s.created_at.isoformat(),
                    **s.summary_counts,
                }
            )
        if not out:
            try:
                for row in self.repo.list_sessions_rows(limit=limit, offset=offset):
                    out.append(
                        {
                            "session_id": row["session_id"],
                            "target": row["target"],
                            "profile": row["profile"],
                            "status": row["status"],
                            "total_applications": row["total_applications"],
                            "total_pages": row["total_pages"],
                            "total_assets": row["total_assets"],
                            "total_clients": row["total_clients"],
                            "total_call_sites": row["total_call_sites"],
                            "total_relationships": row["total_relationships"],
                            "third_party_count": row["third_party_count"],
                            "unmatched_count": row["unmatched_count"],
                            "orphaned_count": row["orphaned_count"],
                            "parameter_flow_count": row["parameter_flow_count"],
                            "created_at": str(row["created_at"]),
                        }
                    )
            except Exception:
                pass
        return out

    def get_applications(self, session_id: str, *, limit: int = 200, offset: int = 0) -> List[ApplicationIdentity]:
        sess = self._sessions.get(session_id)
        return sess.applications[offset : offset + limit] if sess else []

    def get_pages(self, session_id: str, *, app_id: Optional[str] = None, limit: int = 200, offset: int = 0) -> List[PageIdentity]:
        sess = self._sessions.get(session_id)
        if not sess:
            return []
        rows = [p for p in sess.pages if not app_id or p.app_id == app_id]
        return rows[offset : offset + limit]

    def get_assets(
        self,
        session_id: str,
        *,
        app_id: Optional[str] = None,
        third_party_only: Optional[bool] = None,
        limit: int = 200,
        offset: int = 0,
    ) -> List[FrontendAssetIdentity]:
        sess = self._sessions.get(session_id)
        if not sess:
            return []
        rows: List[FrontendAssetIdentity] = []
        for a in sess.assets:
            if app_id and a.app_id != app_id:
                continue
            if third_party_only is not None and bool(a.is_third_party) != bool(third_party_only):
                continue
            rows.append(a)
        return rows[offset : offset + limit]

    def get_clients(
        self,
        session_id: str,
        *,
        app_id: Optional[str] = None,
        library: Optional[str] = None,
        limit: int = 200,
        offset: int = 0,
    ) -> List[FrontendApiClientRecord]:
        sess = self._sessions.get(session_id)
        if not sess:
            return []
        rows: List[FrontendApiClientRecord] = []
        for c in sess.clients:
            if app_id and c.app_id != app_id:
                continue
            if library and library.lower() not in c.library.lower():
                continue
            rows.append(c)
        return rows[offset : offset + limit]

    def get_call_sites(
        self,
        session_id: str,
        *,
        app_id: Optional[str] = None,
        asset_id: Optional[str] = None,
        library: Optional[str] = None,
        limit: int = 300,
        offset: int = 0,
    ) -> List[FrontendApiCallSiteRecord]:
        sess = self._sessions.get(session_id)
        if not sess:
            return []
        rows: List[FrontendApiCallSiteRecord] = []
        for cs in sess.call_sites:
            if app_id and cs.app_id != app_id:
                continue
            if asset_id and cs.asset_id != asset_id:
                continue
            if library and library.lower() not in cs.library.lower():
                continue
            rows.append(cs)
        return rows[offset : offset + limit]

    def query_relationships(
        self,
        session_id: str,
        *,
        app: Optional[str] = None,
        page: Optional[str] = None,
        asset: Optional[str] = None,
        endpoint_host: Optional[str] = None,
        api_group: Optional[str] = None,
        endpoint: Optional[str] = None,
        method: Optional[str] = None,
        library: Optional[str] = None,
        protocol: Optional[str] = None,
        classification: Optional[str] = None,
        service_category: Optional[str] = None,
        evidence_state: Optional[str] = None,
        relationship_state: Optional[str] = None,
        min_confidence: Optional[float] = None,
        is_third_party: Optional[bool] = None,
        limit: int = 200,
        offset: int = 0,
    ) -> List[ApplicationCommunicationRelationship]:
        sess = self._sessions.get(session_id)
        if not sess:
            return []
        app_map = {a.app_id: a for a in sess.applications}
        page_map = {p.page_id: p for p in sess.pages}
        asset_map = {a.asset_id: a for a in sess.assets}
        client_map = {c.client_id: c for c in sess.clients}
        cs_map = {cs.call_site_id: cs for cs in sess.call_sites}

        out: List[ApplicationCommunicationRelationship] = []
        for r in sess.relationships:
            if app:
                aobj = app_map.get(r.app_id)
                alow = app.lower()
                if alow not in r.app_id.lower() and not (aobj and (alow in aobj.origin.lower() or alow in aobj.host.lower() or alow in aobj.name.lower())):
                    continue
            if page:
                pobj = page_map.get(r.page_id or "")
                plow = page.lower()
                if plow not in (r.page_id or "").lower() and not (pobj and plow in pobj.normalized_url.lower()):
                    continue
            if asset:
                asobj = asset_map.get(r.asset_id or "")
                aslow = asset.lower()
                if aslow not in (r.asset_id or "").lower() and not (asobj and aslow in asobj.normalized_url.lower()):
                    continue
            if endpoint_host and endpoint_host.lower() not in r.endpoint_host.lower():
                continue
            if api_group and (not r.api_group or api_group.lower() not in r.api_group.lower()):
                continue
            if endpoint:
                elow = endpoint.lower()
                if (
                    elow not in (r.endpoint_id or "").lower()
                    and elow not in r.endpoint_path.lower()
                    and elow not in r.endpoint_url.lower()
                ):
                    continue
            if method and r.http_method.upper() != method.upper():
                continue
            if library:
                cobj = client_map.get(r.client_id or "")
                csobj = cs_map.get(r.call_site_id or "")
                lib_val = (csobj.library if csobj else (cobj.library if cobj else "")).lower()
                if library.lower() not in lib_val:
                    continue
            if protocol and r.protocol.value.lower() != protocol.lower():
                continue
            if classification and r.classification.value.lower() != classification.lower():
                continue
            if service_category and r.service_category.value.lower() != service_category.lower():
                continue
            if evidence_state and r.evidence_state.value.lower() != evidence_state.lower():
                continue
            if relationship_state and r.relationship_state.value.lower() != relationship_state.lower():
                continue
            if min_confidence is not None and r.confidence < min_confidence:
                continue
            if is_third_party is not None and bool(r.is_third_party) != bool(is_third_party):
                continue
            out.append(r)
        return out[offset : offset + limit]

    def get_relationships_for_endpoint(
        self, session_id: str, endpoint_key: str, *, limit: int = 200, offset: int = 0
    ) -> List[ApplicationCommunicationRelationship]:
        return self.query_relationships(session_id, endpoint=endpoint_key, limit=limit, offset=offset)

    def get_group_associations(
        self,
        session_id: str,
        *,
        app_id: Optional[str] = None,
        third_party_only: Optional[bool] = None,
        limit: int = 200,
        offset: int = 0,
    ) -> List[ApplicationApiGroupAssociation]:
        sess = self._sessions.get(session_id)
        if not sess:
            return []
        out = []
        for g in sess.group_associations:
            if app_id and g.app_id != app_id:
                continue
            if third_party_only is not None and bool(g.is_third_party) != bool(third_party_only):
                continue
            out.append(g)
        return out[offset : offset + limit]

    def get_parameter_flows(
        self,
        session_id: str,
        *,
        app_id: Optional[str] = None,
        endpoint: Optional[str] = None,
        param_name: Optional[str] = None,
        location: Optional[str] = None,
        sensitivity: Optional[str] = None,
        limit: int = 300,
        offset: int = 0,
    ) -> List[FrontendParameterFlowRecord]:
        sess = self._sessions.get(session_id)
        if not sess:
            return []
        out = []
        for f in sess.parameter_flows:
            if app_id and f.app_id != app_id:
                continue
            if endpoint and endpoint.lower() not in f.endpoint_path.lower():
                continue
            if param_name and param_name.lower() not in f.param_name.lower():
                continue
            if location and f.location.lower() != location.lower():
                continue
            if sensitivity and f.sensitivity_label.lower() != sensitivity.lower():
                continue
            out.append(f)
        return out[offset : offset + limit]

    def get_unmatched_orphans(
        self, session_id: str, *, kind: Optional[str] = None, limit: int = 300, offset: int = 0
    ) -> List[UnmatchedOrOrphanRecord]:
        sess = self._sessions.get(session_id)
        if not sess:
            return []
        out = [u for u in sess.unmatched_orphans if not kind or u.kind.value.lower() == kind.lower()]
        return out[offset : offset + limit]

    def get_third_party_relationships(
        self,
        session_id: str,
        *,
        service_category: Optional[str] = None,
        limit: int = 200,
        offset: int = 0,
    ) -> List[ApplicationCommunicationRelationship]:
        return self.query_relationships(
            session_id,
            is_third_party=True,
            service_category=service_category,
            limit=limit,
            offset=offset,
        )

    def get_graph_view(
        self,
        session_id: str,
        *,
        seed_id: Optional[str] = None,
        max_nodes: Optional[int] = None,
        max_edges: Optional[int] = None,
        max_depth: Optional[int] = None,
        min_confidence: Optional[float] = None,
    ) -> Dict[str, Any]:
        sess = self._sessions.get(session_id)
        if not sess:
            raise ValueError(f"Application communication session '{session_id}' not found.")
        cfg = sess.config
        m_nodes = max(1, min(max_nodes or cfg.max_graph_nodes, 1000))
        m_edges = max(1, min(max_edges or cfg.max_graph_edges, 2500))
        m_depth = max(1, min(max_depth or cfg.max_traversal_depth, 8))
        m_conf = min_confidence if min_confidence is not None else cfg.graph_min_confidence

        if seed_id:
            from reconx.core.topology.models import TopologyGraphQuery

            tq = TopologyGraphQuery(
                seed_entity_id=seed_id,
                max_depth=m_depth,
                limit=m_nodes,
                min_confidence=m_conf,
            )
            res = topology_service.query_neighborhood(seed_id, tq, target_hint=sess.target)
            nodes_out = [n.model_dump(mode="json") for n in res.nodes[:m_nodes]]
            edges_out = [e.model_dump(mode="json") for e in res.edges[:m_edges]]
            return {
                "target": sess.target,
                "seed_id": seed_id,
                "max_depth": m_depth,
                "truncated": res.truncated or len(res.nodes) > m_nodes or len(res.edges) > m_edges,
                "nodes": nodes_out,
                "edges": edges_out,
            }

        raw_nodes, raw_edges = topology_service.get_raw_elements(sess.target)
        s37_nodes = [n for n in raw_nodes if n.id.startswith("comm_")]
        s37_edges = [e for e in raw_edges if e.id.startswith("edge_s37_") and e.confidence >= m_conf]
        node_ids = {n.id for n in s37_nodes[:m_nodes]}
        bounded_edges = [
            e.model_dump(mode="json")
            for e in s37_edges
            if e.source_id in node_ids and e.target_id in node_ids
        ][:m_edges]
        return {
            "target": sess.target,
            "seed_id": None,
            "max_depth": m_depth,
            "truncated": len(s37_nodes) > m_nodes or len(s37_edges) > m_edges,
            "nodes": [n.model_dump(mode="json") for n in s37_nodes[:m_nodes]],
            "edges": bounded_edges,
        }

    def compare_snapshots(self, baseline_snapshot_id: str, current_snapshot_id: str) -> CommunicationDiffReport:
        b = self._snapshots.get(baseline_snapshot_id)
        c = self._snapshots.get(current_snapshot_id)
        if not b or not c:
            raise ValueError("One or both Stage 37 communication snapshot IDs were not found.")
        rep = self.history.compare_snapshots(b, c)
        try:
            self.repo.save_changes(rep.changes)
        except Exception:
            pass
        return rep

    def compare_sessions(self, session_id_1: str, session_id_2: str) -> CommunicationDiffReport:
        s1 = self._sessions.get(session_id_1)
        s2 = self._sessions.get(session_id_2)
        if not s1 or not s2 or not s1.snapshots or not s2.snapshots:
            raise ValueError("Both Stage 37 sessions must exist and contain at least one snapshot.")
        return self.compare_snapshots(s1.snapshots[0].snapshot_id, s2.snapshots[0].snapshot_id)

    def export_session(self, session_id: str, fmt: str = "json") -> str:
        sess = self._sessions.get(session_id)
        if not sess:
            raise ValueError(f"Application communication session '{session_id}' not found.")
        return CommunicationExporter.export(sess, fmt=fmt)


app_comm_service = AppCommunicationService()
