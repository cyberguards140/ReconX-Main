"""
ReconX Stage 41 — End-to-End Technology Lifecycle, Version Intelligence & Support Orchestrator (`TechLifecycleService`).
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import hashlib
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid

from reconx.core.external_intel.executor import HttpFetcherCallable
from reconx.core.external_intel.providers.registry import ExternalProviderRegistry, external_provider_registry
from reconx.core.external_intel.quota import QuotaRateLimitManager
from reconx.core.external_intel.secrets_vault import LocalSecretVault
from reconx.core.external_intel.service import external_intel_service
from reconx.core.tech_lifecycle.catalogue import DEFAULT_FRESHNESS_RULES, VendorProductCatalogue, resolve_stage41_config
from reconx.core.tech_lifecycle.evaluator import LifecycleRuleEngine
from reconx.core.tech_lifecycle.exporter import TechLifecycleExporter
from reconx.core.tech_lifecycle.graph import LifecycleGraphAdapter
from reconx.core.tech_lifecycle.history import LifecycleHistoryTracker
from reconx.core.tech_lifecycle.ingestion import StageLifecycleIngestor
from reconx.core.tech_lifecycle.models import (
    DataFreshnessClass,
    LifecycleDiffReport,
    LifecycleEvaluation,
    LifecyclePolicyBranch,
    RefreshHistoryRecord,
    TechLifecycleConfig,
    TechLifecycleSession,
    VendorProductRecord,
)
from reconx.core.tech_lifecycle.persistence import TechLifecycleRepository
from reconx.core.tech_lifecycle.providers import fetch_external_lifecycle_data, register_stage41_lifecycle_providers
from reconx.core.tech_lifecycle.security import validate_imported_dataset_payload, validate_safe_export_path
from reconx.core.versions.models import ServiceVersionObservation


class TechLifecycleService:
    """High-level coordinator uniting version parsing, vendor catalogue, EOL rules & Stage 40 sources."""

    def __init__(
        self,
        *,
        catalogue: Optional[VendorProductCatalogue] = None,
        repository: Optional[TechLifecycleRepository] = None,
        ext_registry: Optional[ExternalProviderRegistry] = None,
        ext_vault: Optional[LocalSecretVault] = None,
        ext_quota: Optional[QuotaRateLimitManager] = None,
    ) -> None:
        self.catalogue = catalogue or VendorProductCatalogue()
        self.repository = repository or TechLifecycleRepository()
        self.ext_registry = ext_registry or external_provider_registry
        self.ext_vault = ext_vault or external_intel_service.vault
        self.ext_quota = ext_quota or external_intel_service.quota_mgr

        register_stage41_lifecycle_providers(self.ext_registry)
        self.ingestor = StageLifecycleIngestor(self.catalogue)
        self.evaluator = LifecycleRuleEngine(self.catalogue)
        self.history = LifecycleHistoryTracker()
        self.graph_adapter = LifecycleGraphAdapter()

        self._sessions: Dict[str, TechLifecycleSession] = {}
        self._cancel_flags: Dict[str, bool] = {}

    # ── Vendor & Product Catalogue Queries & Dataset Imports ──────────────────
    def list_products(self, *, category: Optional[str] = None, search: Optional[str] = None) -> List[VendorProductRecord]:
        out = []
        s_low = (search or "").strip().lower()
        for p in sorted(self.catalogue.products.values(), key=lambda x: x.canonical_name.lower()):
            if category and p.category.value != category.lower():
                continue
            if s_low and s_low not in p.canonical_name.lower() and s_low not in p.vendor_name.lower() and s_low not in p.product_id:
                continue
            out.append(p)
        return out

    def get_product_detail(self, product_id: str) -> Optional[Dict[str, Any]]:
        prod = self.catalogue.products.get(product_id) or self.catalogue.match_product(product_id)
        if not prod:
            return None
        return {
            "product": prod.model_dump(mode="json"),
            "policies": [x.model_dump(mode="json") for x in self.catalogue.get_policies(prod.product_id)],
            "releases": [r.model_dump(mode="json") for r in self.catalogue.get_releases(prod.product_id)],
        }

    def import_local_dataset(self, raw_json: str, *, source_label: str = "local_import") -> Dict[str, Any]:
        parsed = validate_imported_dataset_payload(raw_json)
        p_cnt, pol_cnt = self.catalogue.merge_dataset(parsed, source_label=source_label)
        sha = hashlib.sha256(raw_json.encode("utf-8")).hexdigest()
        try:
            self.repository.sync_catalogue(
                list(self.catalogue.products.values()),
                [p for lst in self.catalogue.policies.values() for p in lst],
                [r for lst in self.catalogue.releases.values() for r in lst],
            )
            self.repository.record_dataset_import(source_label, sha, p_cnt, pol_cnt)
        except Exception:
            pass
        return {"source_label": source_label, "products_imported": p_cnt, "policies_imported": pol_cnt, "sha256": sha}

    # ── Stage 40 External Lifecycle Source Refresh ────────────────────────────
    async def refresh_external_sources_async(
        self,
        *,
        product_ids: Optional[List[str]] = None,
        source_ids: Optional[List[str]] = None,
        confirm_external_disclosure: bool = False,
        http_fetcher: Optional[HttpFetcherCallable] = None,
        timeout_seconds: float = 10.0,
    ) -> List[RefreshHistoryRecord]:
        if not confirm_external_disclosure:
            rec = RefreshHistoryRecord(
                source_id=",".join(source_ids or ["all"]),
                scope=",".join(product_ids or ["all"]),
                status="blocked_disclosure_required",
                freshness_ttl_seconds=86400,
                error_message="External lifecycle refresh requires explicit confirmation (`confirm_external_disclosure=True`).",
            )
            try:
                self.repository.save_refresh(rec)
            except Exception:
                pass
            return [rec]

        target_prods = [self.catalogue.products[p] for p in (product_ids or []) if p in self.catalogue.products]
        if not target_prods:
            target_prods = [p for p in self.catalogue.products.values() if p.provider_identifiers][:10]

        allowed_sources = {s.strip().lower() for s in source_ids} if source_ids else None
        records: List[RefreshHistoryRecord] = []

        for prod in target_prods:
            for src_id, remote_ident in prod.provider_identifiers.items():
                if allowed_sources and src_id not in allowed_sources:
                    continue
                policies, releases, err = await fetch_external_lifecycle_data(
                    provider_id=src_id,
                    product_id=prod.product_id,
                    identifier=remote_ident,
                    registry=self.ext_registry,
                    vault=self.ext_vault,
                    quota_mgr=self.ext_quota,
                    http_fetcher=http_fetcher,
                    timeout_sec=timeout_seconds,
                )
                for pol in policies:
                    self.catalogue._add_policy(pol)
                for rel in releases:
                    self.catalogue._add_release(rel)

                ttl = (
                    DEFAULT_FRESHNESS_RULES[DataFreshnessClass.LIFECYCLE_POLICY].ttl_seconds
                    if src_id in ("endoflife_date", "python_devguide")
                    else DEFAULT_FRESHNESS_RULES[DataFreshnessClass.RELEASE_FEED].ttl_seconds
                )
                rec = RefreshHistoryRecord(
                    source_id=src_id,
                    scope=f"{prod.product_id} ({remote_ident})",
                    status="failed" if err else "completed",
                    items_updated=len(policies) + len(releases),
                    freshness_ttl_seconds=ttl,
                    error_message=err,
                    next_refresh_due_at=datetime.now(timezone.utc) + timedelta(seconds=ttl),
                )
                records.append(rec)
                try:
                    self.repository.save_refresh(rec)
                except Exception:
                    pass

        try:
            self.repository.sync_catalogue(
                list(self.catalogue.products.values()),
                [p for lst in self.catalogue.policies.values() for p in lst],
                [r for lst in self.catalogue.releases.values() for r in lst],
            )
        except Exception:
            pass
        return records

    def refresh_external_sources(self, **kwargs) -> List[RefreshHistoryRecord]:
        return asyncio.run(self.refresh_external_sources_async(**kwargs))

    def list_refresh_history(self, limit: int = 30) -> List[Dict[str, Any]]:
        try:
            return self.repository.list_refreshes(limit=limit)
        except Exception:
            return []

    def list_lifecycle_providers(self) -> List[Dict[str, Any]]:
        pids = ("endoflife_date", "github_releases", "nodejs_dist", "pypi_json", "npm_registry", "python_devguide", "php_releases")
        out = []
        for pid in pids:
            p = self.ext_registry.get_profile(pid)
            if p:
                q = self.ext_quota.get_status(pid)
                out.append(
                    {
                        "provider_id": p.provider_id,
                        "display_name": p.display_name,
                        "enabled": p.enabled,
                        "health_status": p.health_status.value,
                        "requires_credentials": p.requires_credentials,
                        "documentation_url": p.documentation_url,
                        "last_error": p.last_error,
                        "requests_made_day": q.requests_made_day if q else 0,
                    }
                )
        return out

    # ── Lifecycle Evaluation Pipeline ─────────────────────────────────────────
    async def evaluate_target_async(
        self,
        target: str,
        *,
        profile: Optional[str] = None,
        config: Optional[TechLifecycleConfig] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        stage38_session_id: Optional[str] = None,
        stage39_session_id: Optional[str] = None,
        stage37_session_id: Optional[str] = None,
        stage20_observations: Optional[List[ServiceVersionObservation]] = None,
        raw_detections: Optional[List[Dict[str, Any]]] = None,
        http_fetcher: Optional[HttpFetcherCallable] = None,
        persist: bool = True,
        dry_run: bool = False,
        session_id: Optional[str] = None,
    ) -> TechLifecycleSession:
        sid = session_id or f"tl-{uuid.uuid4().hex[:12]}"
        self._cancel_flags[sid] = False

        cfg, _, warnings = resolve_stage41_config(config, profile=profile, explicit_overrides=explicit_overrides)

        if cfg.enable_tech_lifecycle is False:
            sess = TechLifecycleSession(
                session_id=sid,
                target=target.strip().lower(),
                profile=cfg.profile,
                status="skipped",
                dry_run=dry_run,
                as_of_date=cfg.as_of_date,
                config=cfg,
                warnings=warnings + ["Stage 41 lifecycle evaluation disabled (`enable_tech_lifecycle=False`)."],
                completed_at=datetime.now(timezone.utc),
            )
            self._sessions[sid] = sess
            if persist:
                self.repository.save_session(sess)
            return sess

        observations = self.ingestor.collect(
            target=target,
            session_id=sid,
            config=cfg,
            stage38_session_id=stage38_session_id,
            stage39_session_id=stage39_session_id,
            stage37_session_id=stage37_session_id,
            stage20_observations=stage20_observations,
            raw_detections=raw_detections,
        )

        refreshed_sources: List[str] = []
        if not dry_run and cfg.enable_external_lifecycle_lookup and cfg.refresh_mode != "local_only":
            pids_needed = sorted({o.product_id for o in observations if o.product_id})
            src_list = [s.strip() for s in cfg.selected_external_sources.split(",")] if cfg.selected_external_sources else None
            if pids_needed:
                recs = await self.refresh_external_sources_async(
                    product_ids=pids_needed,
                    source_ids=src_list,
                    confirm_external_disclosure=bool(cfg.confirm_external_tech_disclosure),
                    http_fetcher=http_fetcher,
                    timeout_seconds=cfg.request_timeout_seconds,
                )
                refreshed_sources = sorted({r.source_id for r in recs if r.status == "completed"})
                for r in recs:
                    if r.error_message:
                        warnings.append(f"External source {r.source_id}: {r.error_message}")

        if dry_run:
            sess = TechLifecycleSession(
                session_id=sid,
                target=target.strip().lower(),
                profile=cfg.profile,
                status="dry_run",
                dry_run=True,
                as_of_date=cfg.as_of_date,
                config=cfg,
                observations=observations,
                warnings=warnings,
                completed_at=datetime.now(timezone.utc),
            )
            self._sessions[sid] = sess
            if persist:
                self.repository.save_session(sess)
            return sess

        if self._cancel_flags.get(sid, False) and cfg.enable_cancellation is not False:
            sess = TechLifecycleSession(
                session_id=sid,
                target=target.strip().lower(),
                profile=cfg.profile,
                status="cancelled",
                cancelled=True,
                config=cfg,
                observations=observations,
                warnings=warnings,
                completed_at=datetime.now(timezone.utc),
            )
            self._sessions[sid] = sess
            if persist:
                self.repository.save_session(sess)
            return sess

        evaluations, provenance, conflicts = self.evaluator.evaluate_all(
            session_id=sid,
            observations=observations,
            config=cfg,
        )

        snapshots = []
        if cfg.enable_historical_comparison is not False:
            snap = self.history.create_snapshot(sid, target.strip().lower(), evaluations)
            snapshots.append(snap)
            if persist:
                prior = self.repository.get_latest_snapshot(target.strip().lower(), exclude_session_id=sid)
                if prior is not None:
                    diff = self.history.compare_snapshots(prior, snap)
                    if diff.changes:
                        self.repository.save_changes(diff.changes)

        sess = TechLifecycleSession(
            session_id=sid,
            target=target.strip().lower(),
            profile=cfg.profile,
            status="completed",
            as_of_date=cfg.as_of_date,
            config=cfg,
            observations=observations,
            evaluations=evaluations,
            provenance=provenance,
            conflicts=conflicts,
            snapshots=snapshots,
            refreshed_sources=refreshed_sources,
            warnings=warnings,
            completed_at=datetime.now(timezone.utc),
        )
        if cfg.enable_graph_integration is not False:
            sess.graph_metrics = self.graph_adapter.project(sess)

        self._sessions[sid] = sess
        if persist:
            self.repository.sync_catalogue(
                list(self.catalogue.products.values()),
                [p for lst in self.catalogue.policies.values() for p in lst],
                [r for lst in self.catalogue.releases.values() for r in lst],
            )
            self.repository.save_session(sess)
        return sess

    def evaluate_target(self, target: str, **kwargs) -> TechLifecycleSession:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None
        if loop and loop.is_running():
            raise RuntimeError("Use await service.evaluate_target_async(...) inside an active asyncio event loop.")
        return asyncio.run(self.evaluate_target_async(target, **kwargs))

    def cancel_session(self, session_id: str) -> bool:
        self._cancel_flags[session_id] = True
        sess = self.get_session(session_id)
        if sess:
            sess.cancelled = True
            sess.status = "cancelled"
            self.repository.save_session(sess)
            self._sessions[session_id] = sess
        return True

    # ── Session & Evaluation Queries, Diff & Export ───────────────────────────
    def get_session(self, session_id: str) -> Optional[TechLifecycleSession]:
        if session_id in self._sessions:
            return self._sessions[session_id]
        sess = self.repository.load_session(session_id)
        if sess:
            self._sessions[session_id] = sess
        return sess

    def list_sessions(self, *, target: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        return self.repository.list_sessions(target=target, limit=limit)

    def delete_session(self, session_id: str) -> bool:
        self._sessions.pop(session_id, None)
        return self.repository.delete_session(session_id)

    def query_evaluations(
        self,
        session_id: str,
        *,
        category: Optional[str] = None,
        vendor: Optional[str] = None,
        status: Optional[str] = None,
        search: Optional[str] = None,
        min_confidence: Optional[float] = None,
        has_conflict: Optional[bool] = None,
        only_unknown: bool = False,
    ) -> List[LifecycleEvaluation]:
        sess = self.get_session(session_id)
        if not sess:
            return []
        out = []
        s_low = (search or "").strip().lower()
        for e in sess.evaluations:
            if category and e.category.value != category.lower():
                continue
            if vendor and vendor.lower() not in e.vendor_name.lower():
                continue
            if status and e.lifecycle_status.value != status.lower():
                continue
            if min_confidence is not None and e.lifecycle_data_confidence < min_confidence:
                continue
            if has_conflict is True and not e.has_conflict:
                continue
            if only_unknown and e.lifecycle_status.value != "unknown" and not e.unknown_fields:
                continue
            if s_low and s_low not in e.product_name.lower() and s_low not in e.application.lower() and s_low not in (e.normalized_version or "").lower():
                continue
            out.append(e)
        return out

    def diff_sessions(self, baseline_session_id: str, current_session_id: str) -> LifecycleDiffReport:
        s1 = self.get_session(baseline_session_id)
        s2 = self.get_session(current_session_id)
        if not s1 or not s2:
            raise ValueError("Both baseline and current lifecycle sessions must exist to compare history.")
        sn1 = s1.snapshots[0] if s1.snapshots else self.history.create_snapshot(s1.session_id, s1.target, s1.evaluations)
        sn2 = s2.snapshots[0] if s2.snapshots else self.history.create_snapshot(s2.session_id, s2.target, s2.evaluations)
        return self.history.compare_snapshots(sn1, sn2)

    def export_session(
        self,
        session_id: str,
        fmt: str = "json",
        *,
        report_kind: str = "all",
        output_path: Optional[Path] = None,
    ) -> str:
        sess = self.get_session(session_id)
        if not sess:
            raise ValueError(f"Lifecycle session '{session_id}' not found.")
        rendered = TechLifecycleExporter.export(sess, fmt, report_kind=report_kind)
        if output_path is not None:
            safe_p = validate_safe_export_path(output_path)
            safe_p.parent.mkdir(parents=True, exist_ok=True)
            safe_p.write_text(rendered, encoding="utf-8")
        return rendered


tech_lifecycle_service = TechLifecycleService()
