"""
ReconX Stage 38 — Central Technology Fingerprinting Orchestrator (`tech_intel_service`).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.certificates.models import CertificateDossier
from reconx.core.http.models import HttpResponseObservation
from reconx.core.services.models import ServiceObservation
from reconx.core.tech_intel.catalogue import resolve_stage38_config
from reconx.core.tech_intel.correlator import TechnologyCorrelator
from reconx.core.tech_intel.exporter import TechnologyExporter
from reconx.core.tech_intel.graph import TechnologyGraphAdapter
from reconx.core.tech_intel.history import TechnologyHistoryTracker
from reconx.core.tech_intel.ingestion import StageTechnologyIngestor
from reconx.core.tech_intel.models import (
    FalsePositiveAction,
    FalsePositiveOverride,
    ImportedRulePolicy,
    TechCategory,
    TechConflictRecord,
    TechDetectionRecord,
    TechDetectionState,
    TechDiffReport,
    TechIdentity,
    TechIntelConfig,
    TechIntelSession,
    TechRule,
    TechSnapshot,
)
from reconx.core.tech_intel.rules import TechRuleCatalogue, tech_rule_catalogue
from reconx.core.topology.models import TopologyGraphQuery
from reconx.core.topology.service import topology_service


class TechIntelService:
    """Master orchestrator for Stage 38 Technology Fingerprinting & Web Application Intelligence."""

    def __init__(self, db_url: Optional[str] = None, rule_catalogue: Optional[TechRuleCatalogue] = None) -> None:
        self.rules = rule_catalogue or tech_rule_catalogue
        self.ingestor = StageTechnologyIngestor(self.rules)
        self.correlator = TechnologyCorrelator()
        self.graph_adapter = TechnologyGraphAdapter()
        self.history = TechnologyHistoryTracker()
        self._db_url = db_url
        self._repo = None
        self._sessions: Dict[str, TechIntelSession] = {}
        self._snapshots: Dict[str, TechSnapshot] = {}
        self._global_overrides: List[FalsePositiveOverride] = []
        self._cancelled: set[str] = set()

    @property
    def repo(self):
        if self._repo is None:
            from reconx.core.tech_intel.persistence import TechIntelRepository

            self._repo = TechIntelRepository(db_url=self._db_url)
        return self._repo

    def cancel_session(self, session_id: str) -> bool:
        self._cancelled.add(session_id)
        sess = self.get_session(session_id)
        if sess is not None:
            sess.cancelled = True
            sess.status = "cancelled"
            sess.completed_at = datetime.now(timezone.utc)
            self._persist_safe(sess)
            return True
        return False

    def _is_cancelled(self, session_id: str) -> bool:
        return session_id in self._cancelled

    def _persist_safe(self, session: TechIntelSession) -> None:
        try:
            self.repo.save_session(session)
        except Exception:
            pass

    def build_technology_inventory(
        self,
        target: str,
        *,
        profile: Optional[str] = None,
        config: Optional[TechIntelConfig] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        stage30_snapshot_id: Optional[str] = None,
        stage31_session_id: Optional[str] = None,
        stage32_session_id: Optional[str] = None,
        stage33_session_id: Optional[str] = None,
        stage34_session_id: Optional[str] = None,
        stage35_session_id: Optional[str] = None,
        stage36_session_id: Optional[str] = None,
        stage37_session_id: Optional[str] = None,
        http_observations: Optional[List[HttpResponseObservation]] = None,
        certificate_dossiers: Optional[List[CertificateDossier]] = None,
        service_observations: Optional[List[ServiceObservation]] = None,
        raw_http_responses: Optional[List[Dict[str, Any]]] = None,
        raw_html_pages: Optional[List[Tuple[str, str]]] = None,
        raw_js_assets: Optional[List[Tuple[str, str]]] = None,
        raw_css_assets: Optional[List[Tuple[str, str]]] = None,
        external_tech_signals: Optional[List[Dict[str, Any]]] = None,
        fp_overrides: Optional[List[FalsePositiveOverride]] = None,
        session_id: Optional[str] = None,
    ) -> TechIntelSession:
        resolved_cfg, _, warn_list = resolve_stage38_config(
            config, profile=profile, explicit_overrides=explicit_overrides
        )
        session = TechIntelSession(
            target=target,
            profile=resolved_cfg.profile,
            status="running",
            rule_catalogue_version=self.rules.version,
            config=resolved_cfg,
            warnings=list(warn_list),
        )
        if session_id:
            session.session_id = session_id
        self._sessions[session.session_id] = session

        if resolved_cfg.enable_tech_fingerprinting is False:
            session.status = "disabled"
            session.completed_at = datetime.now(timezone.utc)
            session.warnings.append("Stage 38 enable_tech_fingerprinting is explicitly OFF.")
            self._persist_safe(session)
            return session

        if self._is_cancelled(session.session_id) and resolved_cfg.allow_cancellation is not False:
            session.cancelled = True
            session.status = "cancelled"
            session.completed_at = datetime.now(timezone.utc)
            self._persist_safe(session)
            return session

        raw_hits = self.ingestor.collect_all(
            target=target,
            config=resolved_cfg,
            stage30_snapshot_id=stage30_snapshot_id,
            stage31_session_id=stage31_session_id,
            stage32_session_id=stage32_session_id,
            stage33_session_id=stage33_session_id,
            stage34_session_id=stage34_session_id,
            stage35_session_id=stage35_session_id,
            stage36_session_id=stage36_session_id,
            stage37_session_id=stage37_session_id,
            http_observations=http_observations,
            certificate_dossiers=certificate_dossiers,
            service_observations=service_observations,
            raw_http_responses=raw_http_responses,
            raw_html_pages=raw_html_pages,
            raw_js_assets=raw_js_assets,
            raw_css_assets=raw_css_assets,
            external_tech_signals=external_tech_signals,
            is_cancelled=(lambda: self._is_cancelled(session.session_id)) if resolved_cfg.allow_cancellation is not False else None,
        )

        combined_overrides = list(self._global_overrides) + list(fp_overrides or [])
        cat_entries, detections, conflicts = self.correlator.correlate(
            session_id=session.session_id,
            config=resolved_cfg,
            raw_hits=raw_hits,
            overrides=combined_overrides,
            rule_catalogue_version=self.rules.version,
        )

        session.catalogue_entries = cat_entries
        session.detections = detections
        session.conflicts = conflicts
        session.false_positives = combined_overrides

        if resolved_cfg.enable_historical_comparison is not False:
            snap = self.history.create_snapshot(
                session.session_id,
                target,
                detections,
                rule_catalogue_version=self.rules.version,
            )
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

    def get_session(self, session_id: str) -> Optional[TechIntelSession]:
        sess = self._sessions.get(session_id)
        if sess is not None:
            return sess
        try:
            loaded = self.repo.load_session(session_id)
        except Exception:
            loaded = None
        if loaded is not None:
            self._sessions[session_id] = loaded
            for sn in loaded.snapshots:
                self._snapshots[sn.snapshot_id] = sn
        return loaded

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
                    "rule_catalogue_version": s.rule_catalogue_version,
                    "created_at": s.created_at.isoformat(),
                    **s.summary_counts,
                }
            )
        if not out:
            try:
                out = self.repo.list_sessions_rows(limit=limit, offset=offset)
            except Exception:
                pass
        return out

    def query_detections(
        self,
        session_id: str,
        *,
        application: Optional[str] = None,
        page: Optional[str] = None,
        asset: Optional[str] = None,
        endpoint: Optional[str] = None,
        category: Optional[str] = None,
        vendor: Optional[str] = None,
        technology: Optional[str] = None,
        version: Optional[str] = None,
        min_confidence: Optional[float] = None,
        detection_state: Optional[str] = None,
        evidence_source: Optional[str] = None,
        has_conflict: Optional[bool] = None,
        third_party_only: Optional[bool] = None,
        include_false_positives: bool = False,
        limit: int = 200,
        offset: int = 0,
    ) -> List[TechDetectionRecord]:
        sess = self.get_session(session_id)
        if not sess:
            return []
        res: List[TechDetectionRecord] = []
        for d in sess.detections:
            if not include_false_positives and d.is_false_positive:
                continue
            if application and application.lower() not in d.application.lower():
                continue
            if page and not any(page.lower() in p.lower() for p in d.page_associations):
                continue
            if asset and not any(asset.lower() in a.lower() for a in d.asset_associations):
                continue
            if endpoint and not any(endpoint.lower() in e.lower() for e in d.endpoint_associations):
                continue
            if category and d.category.value.lower() != category.lower():
                continue
            if vendor and vendor.lower() not in d.vendor.lower():
                continue
            if technology and technology.lower() not in d.canonical_name.lower() and technology.lower() not in d.tech_id.lower():
                continue
            if version and (not d.version_summary or version.lower() not in d.version_summary.lower()):
                continue
            if min_confidence is not None and d.confidence < min_confidence:
                continue
            if detection_state and d.detection_state.value.lower() != detection_state.lower():
                continue
            if evidence_source and not any(evidence_source.lower() == es.lower() for es in d.evidence_sources):
                continue
            if has_conflict is not None and bool(d.has_conflict) != bool(has_conflict):
                continue
            if third_party_only is not None and bool(d.is_third_party) != bool(third_party_only):
                continue
            res.append(d)
        return res[offset : offset + limit]

    def get_detection_detail(self, session_id: str, detection_id: str) -> Optional[TechDetectionRecord]:
        sess = self.get_session(session_id)
        if not sess:
            return None
        for d in sess.detections:
            if d.detection_id == detection_id:
                return d
        return None

    def get_applications_summary(self, session_id: str) -> List[Dict[str, Any]]:
        sess = self.get_session(session_id)
        if not sess:
            return []
        by_app: Dict[str, List[TechDetectionRecord]] = {}
        for d in sess.detections:
            if not d.is_false_positive:
                by_app.setdefault(d.application, []).append(d)
        return [
            {
                "application": app_orig,
                "technology_count": len(items),
                "categories": sorted({x.category.value for x in items}),
                "technologies": [
                    {"tech_id": x.tech_id, "name": x.canonical_name, "version": x.version_summary, "confidence": x.confidence}
                    for x in items
                ],
            }
            for app_orig, items in sorted(by_app.items())
        ]

    def get_versions(self, session_id: str, *, precision: Optional[str] = None, limit: int = 300, offset: int = 0) -> List[Dict[str, Any]]:
        sess = self.get_session(session_id)
        if not sess:
            return []
        out: List[Dict[str, Any]] = []
        for d in sess.detections:
            if d.is_false_positive:
                continue
            for v in d.version_candidates:
                if precision and v.version_precision.value.lower() != precision.lower():
                    continue
                out.append(
                    {
                        **v.model_dump(mode="json"),
                        "canonical_name": d.canonical_name,
                        "category": d.category.value,
                        "application": d.application,
                    }
                )
        return out[offset : offset + limit]

    def get_conflicts(self, session_id: str, *, kind: Optional[str] = None, limit: int = 200, offset: int = 0) -> List[TechConflictRecord]:
        sess = self.get_session(session_id)
        if not sess:
            return []
        items = [c for c in sess.conflicts if not kind or c.conflict_kind.value.lower() == kind.lower()]
        return items[offset : offset + limit]

    def add_false_positive_override(
        self,
        *,
        session_id: Optional[str] = None,
        detection_id: Optional[str] = None,
        rule_id: Optional[str] = None,
        tech_id: Optional[str] = None,
        action: FalsePositiveAction = FalsePositiveAction.REJECT_DETECTION,
        corrected_tech_name: Optional[str] = None,
        corrected_category: Optional[TechCategory] = None,
        adjusted_confidence: Optional[float] = None,
        reason: str = "False positive indicated by manual analyst review",
        reviewer_note: Optional[str] = None,
        created_by: str = "researcher",
    ) -> FalsePositiveOverride:
        ov = FalsePositiveOverride(
            session_id=session_id,
            detection_id=detection_id,
            rule_id=rule_id,
            tech_id=tech_id,
            override_action=action,
            corrected_tech_name=corrected_tech_name,
            corrected_category=corrected_category,
            adjusted_confidence=adjusted_confidence,
            reason=reason,
            reviewer_note=reviewer_note,
            created_by=created_by,
        )
        self._global_overrides.append(ov)
        sess = self.get_session(session_id) if session_id else None
        if sess is not None:
            sess.false_positives.append(ov)
            for d in sess.detections:
                match = (detection_id and d.detection_id == detection_id) or (tech_id and d.tech_id == tech_id)
                if not match:
                    continue
                d.false_positive_overrides.append(ov)
                if action == FalsePositiveAction.REJECT_DETECTION:
                    d.is_false_positive = True
                    d.detection_state = TechDetectionState.REJECTED_FALSE_POSITIVE
                elif action == FalsePositiveAction.CORRECT_ALIAS and corrected_tech_name:
                    d.canonical_name = corrected_tech_name
                elif action == FalsePositiveAction.CORRECT_CATEGORY and corrected_category:
                    d.category = corrected_category
                elif action == FalsePositiveAction.ADJUST_CONFIDENCE and adjusted_confidence is not None:
                    d.confidence = max(0.0, min(1.0, float(adjusted_confidence)))
            self._persist_safe(sess)
        return ov

    def list_false_positives(self, session_id: Optional[str] = None) -> List[FalsePositiveOverride]:
        if session_id:
            sess = self.get_session(session_id)
            if sess is not None:
                return list(sess.false_positives)
        return list(self._global_overrides)

    def get_graph_view(
        self,
        session_id: str,
        *,
        seed_id: Optional[str] = None,
        max_nodes: Optional[int] = None,
        max_edges: Optional[int] = None,
        max_depth: Optional[int] = None,
    ) -> Dict[str, Any]:
        sess = self.get_session(session_id)
        if not sess:
            raise ValueError(f"Technology intelligence session '{session_id}' not found.")
        cfg = sess.config
        m_nodes = max(1, min(max_nodes or cfg.max_graph_nodes, 1000))
        m_edges = max(1, min(max_edges or cfg.max_graph_edges, 2500))
        m_depth = max(1, min(max_depth or cfg.max_traversal_depth, 8))

        if seed_id:
            tq = TopologyGraphQuery(seed_entity_id=seed_id, max_depth=m_depth, limit=m_nodes)
            res = topology_service.query_neighborhood(seed_id, tq, target_hint=sess.target)
            return {
                "target": sess.target,
                "seed_id": seed_id,
                "max_depth": m_depth,
                "truncated": res.truncated or len(res.nodes) > m_nodes,
                "nodes": [n.model_dump(mode="json") for n in res.nodes[:m_nodes]],
                "edges": [e.model_dump(mode="json") for e in res.edges[:m_edges]],
            }

        raw_nodes, raw_edges = topology_service.get_raw_elements(sess.target)
        s38_nodes = [n for n in raw_nodes if n.id.startswith("tech_")]
        if not s38_nodes and sess.detections and sess.config.enable_graph_integration is not False:
            self.graph_adapter.project(sess)
            raw_nodes, raw_edges = topology_service.get_raw_elements(sess.target)
            s38_nodes = [n for n in raw_nodes if n.id.startswith("tech_")]
        s38_edges = [e for e in raw_edges if e.id.startswith("edge_s38_")]
        nids = {n.id for n in s38_nodes[:m_nodes]}
        bounded_edges = [
            e.model_dump(mode="json")
            for e in s38_edges
            if e.source_id in nids and e.target_id in nids
        ][:m_edges]
        return {
            "target": sess.target,
            "seed_id": None,
            "max_depth": m_depth,
            "truncated": len(s38_nodes) > m_nodes or len(s38_edges) > m_edges,
            "nodes": [n.model_dump(mode="json") for n in s38_nodes[:m_nodes]],
            "edges": bounded_edges,
        }

    def compare_snapshots(self, baseline_snapshot_id: str, current_snapshot_id: str) -> TechDiffReport:
        b = self._snapshots.get(baseline_snapshot_id) or self.repo.load_snapshot(baseline_snapshot_id)
        c = self._snapshots.get(current_snapshot_id) or self.repo.load_snapshot(current_snapshot_id)
        if not b or not c:
            raise ValueError("One or both Stage 38 snapshot IDs were not found.")
        rep = self.history.compare_snapshots(b, c)
        try:
            self.repo.save_changes(rep.changes)
        except Exception:
            pass
        return rep

    def compare_sessions(self, session_id_1: str, session_id_2: str) -> TechDiffReport:
        s1 = self.get_session(session_id_1)
        s2 = self.get_session(session_id_2)
        if not s1 or not s2 or not s1.snapshots or not s2.snapshots:
            raise ValueError("Both Stage 38 sessions must exist and contain at least one snapshot.")
        return self.compare_snapshots(s1.snapshots[0].snapshot_id, s2.snapshots[0].snapshot_id)

    def import_rules(self, raw_json: str, *, policy: ImportedRulePolicy = ImportedRulePolicy.VALIDATE_SANDBOX_ONLY) -> Tuple[List[TechRule], List[str]]:
        if policy == ImportedRulePolicy.REJECT_ALL_IMPORTS:
            raise ValueError("Rule imports disabled by policy 'reject_all_imports'.")
        imported, errs = self.rules.import_rules_json(raw_json)
        try:
            if imported:
                self.repo.save_rules(imported)
        except Exception:
            pass
        return imported, errs

    def export_session(self, session_id: str, fmt: str = "json") -> str:
        sess = self.get_session(session_id)
        if not sess:
            raise ValueError(f"Technology intelligence session '{session_id}' not found.")
        return TechnologyExporter.export(sess, fmt=fmt)


tech_intel_service = TechIntelService()
