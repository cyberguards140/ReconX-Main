"""
ReconX Stage 39 — Central WAF, CDN, Reverse Proxy & Hosting Intelligence Service (`infra_intel_service`).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

from reconx.core.certificates.models import CertificateDossier
from reconx.core.dns.models import DNSDossier
from reconx.core.http.models import HttpResponseObservation
from reconx.core.infra_intel.catalogue import resolve_stage39_config
from reconx.core.infra_intel.correlator import InfraCorrelator
from reconx.core.infra_intel.exporter import InfraExporter
from reconx.core.infra_intel.graph import InfraGraphAdapter
from reconx.core.infra_intel.history import InfraHistoryTracker
from reconx.core.infra_intel.ingestion import InfraEvidenceIngestor
from reconx.core.infra_intel.models import (
    AsnIpAssociationRecord,
    DnsCnameChainRecord,
    InfraCategory,
    InfraClassificationRecord,
    InfraConfidenceBand,
    InfraConflictRecord,
    InfraDiffReport,
    InfraIntelConfig,
    InfraIntelSession,
    InfraOverrideRecord,
    InfraProviderRule,
    InfraSnapshot,
    OriginEdgeState,
    OverrideAction,
    TlsCorrelationRecord,
    WafDetectionState,
)
from reconx.core.infra_intel.rules import InfraRuleCatalogue, infra_rule_catalogue
from reconx.core.network.models import IPNetworkDossier
from reconx.core.services.models import ServiceObservation
from reconx.core.tls.models import TLSObservation
from reconx.core.topology.models import TopologyGraphQuery
from reconx.core.topology.service import topology_service
from reconx.core.versions.models import ServiceVersionObservation


class InfraIntelService:
    """Master orchestrator for Stage 39 WAF, CDN, Reverse Proxy & Hosting Infrastructure Intelligence."""

    def __init__(self, db_url: Optional[str] = None, rule_catalogue: Optional[InfraRuleCatalogue] = None) -> None:
        self.rules = rule_catalogue or infra_rule_catalogue
        self.ingestor = InfraEvidenceIngestor(self.rules)
        self.correlator = InfraCorrelator()
        self.graph_adapter = InfraGraphAdapter()
        self.history = InfraHistoryTracker()
        self._db_url = db_url
        self._repo = None
        self._sessions: Dict[str, InfraIntelSession] = {}
        self._snapshots: Dict[str, InfraSnapshot] = {}
        self._global_overrides: List[InfraOverrideRecord] = []
        self._cancelled: set[str] = set()

    @property
    def repo(self):
        if self._repo is None:
            from reconx.core.infra_intel.persistence import InfraIntelRepository

            self._repo = InfraIntelRepository(db_url=self._db_url)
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

    def _persist_safe(self, session: InfraIntelSession) -> None:
        try:
            self.repo.save_session(session)
        except Exception:
            pass

    def analyze_infrastructure(
        self,
        target: str,
        *,
        profile: Optional[str] = None,
        config: Optional[InfraIntelConfig] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        dns_dossiers: Optional[List[DNSDossier]] = None,
        raw_dns_records: Optional[List[Dict[str, Any]]] = None,
        network_dossiers: Optional[List[IPNetworkDossier]] = None,
        raw_ip_asn_records: Optional[List[Dict[str, Any]]] = None,
        http_observations: Optional[List[HttpResponseObservation]] = None,
        raw_http_responses: Optional[List[Dict[str, Any]]] = None,
        certificate_dossiers: Optional[List[CertificateDossier]] = None,
        tls_observations: Optional[List[TLSObservation]] = None,
        service_observations: Optional[List[ServiceObservation]] = None,
        version_observations: Optional[List[ServiceVersionObservation]] = None,
        stage38_session_id: Optional[str] = None,
        known_origin_ips: Optional[List[str]] = None,
        validation_fetcher: Optional[Callable[[str, str, float, int], Dict[str, Any]]] = None,
        overrides: Optional[List[InfraOverrideRecord]] = None,
        session_id: Optional[str] = None,
    ) -> InfraIntelSession:
        resolved_cfg, _, warn_list = resolve_stage39_config(
            config, profile=profile, explicit_overrides=explicit_overrides
        )
        session = InfraIntelSession(
            target=target,
            profile=resolved_cfg.profile,
            status="running",
            ruleset_version=self.rules.version,
            config=resolved_cfg,
            provider_catalogue=self.rules.list_providers(limit=500),
            warnings=list(warn_list),
        )
        if session_id:
            session.session_id = session_id
        self._sessions[session.session_id] = session

        if resolved_cfg.enable_infra_intelligence is False:
            session.status = "disabled"
            session.completed_at = datetime.now(timezone.utc)
            session.warnings.append("Stage 39 enable_infra_intelligence is explicitly OFF.")
            self._persist_safe(session)
            return session

        if self._is_cancelled(session.session_id) and resolved_cfg.allow_cancellation is not False:
            session.cancelled = True
            session.status = "cancelled"
            session.completed_at = datetime.now(timezone.utc)
            self._persist_safe(session)
            return session

        raw_signals, dns_chains, asn_ips, tls_corrs, ingest_warns = self.ingestor.collect_all(
            target=target,
            session_id=session.session_id,
            config=resolved_cfg,
            dns_dossiers=dns_dossiers,
            raw_dns_records=raw_dns_records,
            network_dossiers=network_dossiers,
            raw_ip_asn_records=raw_ip_asn_records,
            http_observations=http_observations,
            raw_http_responses=raw_http_responses,
            certificate_dossiers=certificate_dossiers,
            tls_observations=tls_observations,
            service_observations=service_observations,
            version_observations=version_observations,
            stage38_session_id=stage38_session_id,
            known_origin_ips=known_origin_ips,
            validation_fetcher=validation_fetcher,
            is_cancelled=(lambda: self._is_cancelled(session.session_id)) if resolved_cfg.allow_cancellation is not False else None,
        )
        session.warnings.extend(ingest_warns)

        combined_ov = list(self._global_overrides) + list(overrides or [])
        cls_list, conflicts = self.correlator.correlate(
            session_id=session.session_id,
            config=resolved_cfg,
            raw_signals=raw_signals,
            asn_ips=asn_ips,
            tls_corrs=tls_corrs,
            overrides=combined_ov,
            ruleset_version=self.rules.version,
        )

        session.classifications = cls_list
        session.dns_chains = dns_chains
        session.asn_ip_records = asn_ips
        session.tls_correlations = tls_corrs
        session.conflicts = conflicts
        session.overrides = combined_ov

        if resolved_cfg.enable_historical_comparison is not False:
            snap = self.history.create_snapshot(
                session.session_id,
                target,
                cls_list,
                dns_chains,
                asn_ips,
                tls_corrs,
                ruleset_version=self.rules.version,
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

    def get_session(self, session_id: str) -> Optional[InfraIntelSession]:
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
        ordered = sorted(
            self._sessions.values(),
            key=lambda s: s.created_at.replace(tzinfo=timezone.utc) if s.created_at.tzinfo is None else s.created_at,
            reverse=True,
        )
        out = [
            {
                "session_id": s.session_id,
                "target": s.target,
                "profile": s.profile,
                "status": s.status,
                "ruleset_version": s.ruleset_version,
                "created_at": s.created_at.isoformat(),
                **s.summary_counts,
            }
            for s in ordered[offset : offset + limit]
        ]
        if not out:
            try:
                out = self.repo.list_sessions_rows(limit=limit, offset=offset)
            except Exception:
                pass
        return out

    def query_classifications(
        self,
        session_id: str,
        *,
        domain: Optional[str] = None,
        application: Optional[str] = None,
        provider: Optional[str] = None,
        category: Optional[str] = None,
        waf_state: Optional[str] = None,
        origin_edge_state: Optional[str] = None,
        min_confidence: Optional[float] = None,
        evidence_source: Optional[str] = None,
        has_conflict: Optional[bool] = None,
        include_false_positives: bool = False,
        limit: int = 200,
        offset: int = 0,
    ) -> List[InfraClassificationRecord]:
        sess = self.get_session(session_id)
        if not sess:
            return []
        res: List[InfraClassificationRecord] = []
        for c in sess.classifications:
            if not include_false_positives and c.is_false_positive:
                continue
            if domain and domain.lower() not in c.domain.lower():
                continue
            if application and application.lower() not in (c.application or "").lower():
                continue
            if provider and provider.lower() not in c.provider_name.lower() and provider.lower() not in c.provider_id.lower():
                continue
            if category and c.infra_role.value.lower() != category.lower():
                continue
            if waf_state and c.waf_state.value.lower() != waf_state.lower():
                continue
            if origin_edge_state and c.origin_edge_state.value.lower() != origin_edge_state.lower():
                continue
            if min_confidence is not None and c.confidence < min_confidence:
                continue
            if evidence_source and not any(evidence_source.lower() == es.lower() for es in c.evidence_sources):
                continue
            if has_conflict is not None and bool(c.has_conflict) != bool(has_conflict):
                continue
            res.append(c)
        return res[offset : offset + limit]

    def get_subdomain_comparison(self, session_id: str) -> List[Dict[str, Any]]:
        sess = self.get_session(session_id)
        if not sess:
            return []
        by_dom: Dict[str, List[InfraClassificationRecord]] = {}
        for c in sess.classifications:
            if not c.is_false_positive:
                by_dom.setdefault(c.domain, []).append(c)
        return [
            {
                "domain": dom,
                "cdns": sorted({x.provider_name for x in items if x.infra_role == InfraCategory.CDN}),
                "wafs": sorted({x.product_name or x.provider_name for x in items if x.infra_role == InfraCategory.WAF}),
                "proxies": sorted({x.provider_name for x in items if x.infra_role == InfraCategory.REVERSE_PROXY}),
                "hosting": sorted({x.provider_name for x in items if x.infra_role in (InfraCategory.HOSTING_PROVIDER, InfraCategory.CLOUD_PROVIDER, InfraCategory.MANAGED_PLATFORM)}),
                "origin_edge_states": sorted({x.origin_edge_state.value for x in items}),
            }
            for dom, items in sorted(by_dom.items())
        ]

    def add_override(
        self,
        *,
        session_id: Optional[str] = None,
        classification_id: Optional[str] = None,
        provider_id: Optional[str] = None,
        action: OverrideAction = OverrideAction.REJECT_CLASSIFICATION,
        corrected_provider: Optional[str] = None,
        corrected_role: Optional[InfraCategory] = None,
        adjusted_confidence: Optional[float] = None,
        reason: str = "Analyst review override",
        reviewer_note: Optional[str] = None,
        created_by: str = "researcher",
    ) -> InfraOverrideRecord:
        ov = InfraOverrideRecord(
            session_id=session_id,
            classification_id=classification_id,
            provider_id=provider_id,
            action=action,
            corrected_provider=corrected_provider,
            corrected_role=corrected_role,
            adjusted_confidence=adjusted_confidence,
            reason=reason,
            reviewer_note=reviewer_note,
            created_by=created_by,
        )
        self._global_overrides.append(ov)
        sess = self.get_session(session_id) if session_id else None
        if sess is not None:
            sess.overrides.append(ov)
            for c in sess.classifications:
                if (classification_id and c.classification_id == classification_id) or (provider_id and c.provider_id == provider_id):
                    c.overrides.append(ov)
                    if action == OverrideAction.REJECT_CLASSIFICATION:
                        c.is_false_positive = True
                        c.confidence_band = InfraConfidenceBand.REJECTED_FALSE_POSITIVE
                    elif action == OverrideAction.CORRECT_PROVIDER and corrected_provider:
                        c.provider_name = corrected_provider
                    elif action == OverrideAction.CORRECT_ROLE and corrected_role:
                        c.infra_role = corrected_role
                    elif action == OverrideAction.ADJUST_CONFIDENCE and adjusted_confidence is not None:
                        c.confidence = max(0.0, min(1.0, float(adjusted_confidence)))
                    elif action == OverrideAction.MARK_ORIGIN_CONFIRMED:
                        c.origin_edge_state = OriginEdgeState.ORIGIN_EXPLICITLY_KNOWN
            self._persist_safe(sess)
        return ov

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
            raise ValueError(f"Infrastructure session '{session_id}' not found.")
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
        s39_nodes = [n for n in raw_nodes if n.id.startswith("infra_")]
        if not s39_nodes and sess.classifications and sess.config.enable_graph_integration is not False:
            self.graph_adapter.project(sess)
            raw_nodes, raw_edges = topology_service.get_raw_elements(sess.target)
            s39_nodes = [n for n in raw_nodes if n.id.startswith("infra_")]
        s39_edges = [e for e in raw_edges if e.id.startswith("edge_s39_")]
        nids = {n.id for n in s39_nodes[:m_nodes]}
        bounded_edges = [
            e.model_dump(mode="json")
            for e in s39_edges
            if e.source_id in nids and e.target_id in nids
        ][:m_edges]
        return {
            "target": sess.target,
            "seed_id": None,
            "max_depth": m_depth,
            "truncated": len(s39_nodes) > m_nodes or len(s39_edges) > m_edges,
            "nodes": [n.model_dump(mode="json") for n in s39_nodes[:m_nodes]],
            "edges": bounded_edges,
        }

    def compare_snapshots(self, baseline_snapshot_id: str, current_snapshot_id: str) -> InfraDiffReport:
        b = self._snapshots.get(baseline_snapshot_id) or self.repo.load_snapshot(baseline_snapshot_id)
        c = self._snapshots.get(current_snapshot_id) or self.repo.load_snapshot(current_snapshot_id)
        if not b or not c:
            raise ValueError("One or both Stage 39 snapshot IDs were not found.")
        rep = self.history.compare_snapshots(b, c)
        try:
            self.repo.save_changes(rep.changes)
        except Exception:
            pass
        return rep

    def compare_sessions(self, session_id_1: str, session_id_2: str) -> InfraDiffReport:
        s1 = self.get_session(session_id_1)
        s2 = self.get_session(session_id_2)
        if not s1 or not s2 or not s1.snapshots or not s2.snapshots:
            raise ValueError("Both Stage 39 sessions must exist and contain at least one snapshot.")
        return self.compare_snapshots(s1.snapshots[0].snapshot_id, s2.snapshots[0].snapshot_id)

    def import_rules(self, raw_json: str, *, strict: bool = True) -> Tuple[List[InfraProviderRule], List[str]]:
        imported, errs = self.rules.import_rules_json(raw_json, strict=strict)
        try:
            if imported:
                self.repo.save_rules(imported)
        except Exception:
            pass
        return imported, errs

    def export_session(self, session_id: str, fmt: str = "json") -> str:
        sess = self.get_session(session_id)
        if not sess:
            raise ValueError(f"Infrastructure session '{session_id}' not found.")
        return InfraExporter.export(sess, fmt=fmt)


infra_intel_service = InfraIntelService()
