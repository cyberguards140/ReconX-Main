"""
ReconX Stage 47 — Repository Intelligence Service Orchestrator.
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, List, Optional

from sqlalchemy.engine import Engine

from reconx.core.repo_intel.catalogue import get_stage47_parameter_schema, resolve_repo_config
from reconx.core.repo_intel.classifier import ExposureSensitivityClassifier
from reconx.core.repo_intel.correlator import RepoCorrelationEngine
from reconx.core.repo_intel.discovery import PassiveRepoDiscoveryEngine
from reconx.core.repo_intel.exporter import RepoIntelExporter
from reconx.core.repo_intel.models import RepoHistoryDelta, new_uid
from reconx.core.repo_intel.persistence import RepoIntelRepository
from reconx.core.repo_intel.providers import RepoPublicMetadataEnricher
from reconx.core.repo_intel.security import SecretSafeRedactor, sanitize_workspace_id

logger = logging.getLogger(__name__)


class RepoIntelService:
    """End-to-end passive discovery, classification, public enrichment, correlation, history & export."""

    def __init__(
        self,
        engine: Optional[Engine] = None,
        *,
        http_fetcher: Optional[Callable[[str, Dict[str, str], int], tuple[int, str]]] = None,
    ) -> None:
        self.engine = engine
        self.repo_store = RepoIntelRepository(engine) if engine is not None else None
        self.enricher = RepoPublicMetadataEnricher(http_fetcher=http_fetcher)

    def _ensure_store(self) -> RepoIntelRepository:
        if self.repo_store is not None:
            return self.repo_store
        from reconx.core.database.session import sync_engine

        self.engine = sync_engine
        self.repo_store = RepoIntelRepository(sync_engine)
        return self.repo_store

    def run_analysis(
        self,
        *,
        workspace_id: str = "default",
        target_scope: str = "default",
        profile: Optional[str] = None,
        overrides: Optional[Dict[str, Any]] = None,
        texts: Optional[List[Dict[str, Any]]] = None,
        manifests: Optional[List[Dict[str, str]]] = None,
        headers_observations: Optional[List[Dict[str, Any]]] = None,
        sourcemap_payloads: Optional[List[Dict[str, Any]]] = None,
        include_db_passive: bool = True,
        actor: str = "system",
    ) -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        cfg, resolved_flags, warnings = resolve_repo_config(profile=profile, explicit_overrides=overrides)
        job_id = new_uid("rjob")

        combined_texts = list(texts or [])
        if include_db_passive and (self.engine is not None):
            combined_texts.extend(PassiveRepoDiscoveryEngine.load_passive_db_texts(self.engine, workspace_id=ws))

        repos_map, refs, parsed_manifests, build_arts, classify_queue = PassiveRepoDiscoveryEngine.discover_from_inputs(
            config=cfg,
            workspace_id=ws,
            target_scope=target_scope,
            texts=combined_texts,
            manifests=manifests,
            headers_observations=headers_observations,
            sourcemap_payloads=sourcemap_payloads,
        )

        # Optional Stage 40 public enrichment (strictly read-only public metadata; skips private repos)
        if cfg.enable_provider_enrichment and not cfg.dry_run:
            for c_url, r_obj in repos_map.items():
                try:
                    self.enricher.enrich_repository(
                        r_obj,
                        timeout=cfg.request_timeout_seconds,
                        cache_ttl=cfg.cache_ttl_seconds,
                        allow_cache=cfg.allow_cache_reuse,
                    )
                except Exception as exc:
                    warnings.append(f"Enrichment skipped for {SecretSafeRedactor.redact_text(c_url)}: {exc}")

        repo_list = list(repos_map.values())
        primary_rid = repo_list[0].repo_id if len(repo_list) == 1 else None
        exposures = ExposureSensitivityClassifier.classify_artifacts(
            config=cfg,
            artifacts=classify_queue,
            workspace_id=ws,
            target_scope=target_scope,
            repo_id=primary_rid,
        )

        # Track existing DB repositories for Stage 45 history delta awareness
        history_events: List[RepoHistoryDelta] = []
        prior_by_url: Dict[str, Dict[str, Any]] = {}
        if not cfg.dry_run and (self.engine is not None or self.repo_store is not None):
            store = self._ensure_store()
            for pr in store.list_repositories(workspace_id=ws, limit=1000):
                prior_by_url[pr["canonical_url"]] = pr

            # Upsert repositories first so foreign keys stay clean and canonical repo_id matches prior records
            old_to_new_rid: Dict[str, str] = {}
            for r in repo_list:
                old_rid = r.repo_id
                real_rid = store.upsert_repository(r)
                old_to_new_rid[old_rid] = real_rid
                if r.canonical_url not in prior_by_url:
                    history_events.append(RepoHistoryDelta(
                        workspace_id=ws,
                        target_scope=target_scope,
                        repo_id=real_rid,
                        event_type="repository_discovered",
                        new_value=r.canonical_url,
                        change_summary=f"Newly discovered {r.platform.value} repository {r.canonical_url}.",
                    ))
                else:
                    prev = prior_by_url[r.canonical_url]
                    if prev.get("visibility") != r.visibility.value:
                        history_events.append(RepoHistoryDelta(
                            workspace_id=ws,
                            target_scope=target_scope,
                            repo_id=real_rid,
                            event_type="visibility_changed",
                            previous_value=str(prev.get("visibility")),
                            new_value=r.visibility.value,
                            change_summary=f"Visibility transitioned from {prev.get('visibility')} to {r.visibility.value}.",
                        ))
            for rf in refs:
                rf.repo_id = old_to_new_rid.get(rf.repo_id, rf.repo_id)
            for pm in parsed_manifests:
                if pm.repo_id:
                    pm.repo_id = old_to_new_rid.get(pm.repo_id, pm.repo_id)
                for dp in pm.dependencies:
                    if dp.repo_id:
                        dp.repo_id = old_to_new_rid.get(dp.repo_id, dp.repo_id)

        corrs = (
            RepoCorrelationEngine.build_correlations(
                workspace_id=ws,
                target_scope=target_scope,
                repos=repo_list,
                refs=refs,
                manifests=parsed_manifests,
                artifacts=build_arts,
                engine=self.engine,
            )
            if cfg.enable_correlator
            else []
        )

        deps_flat = [d for m in parsed_manifests for d in m.dependencies]
        counts = {
            "repositories": len(repo_list),
            "refs": len(refs),
            "manifests": len(parsed_manifests),
            "deps": len(deps_flat),
            "build_artifacts": len(build_arts),
            "exposures": len(exposures),
            "correlations": len(corrs),
            "history_events": len(history_events),
            "errors": 0,
        }

        if not cfg.dry_run and (self.engine is not None or self.repo_store is not None):
            store = self._ensure_store()
            store.insert_references(refs)
            store.insert_manifests_and_deps(parsed_manifests)
            store.insert_build_artifacts(build_arts)
            store.insert_exposures(exposures)
            store.insert_correlations(corrs)
            if cfg.enable_history_tracking:
                store.insert_history_events(history_events)
            store.record_job(
                job_id=job_id,
                workspace_id=ws,
                target_scope=target_scope,
                profile=cfg.profile,
                status="completed",
                dry_run=False,
                config=cfg.model_dump(exclude={"resolved_flags"}),
                counts=counts,
            )
            if cfg.audit_operations:
                store.log_audit(workspace_id=ws, action="run_analysis", actor=actor, target_ref=target_scope, detail=f"job={job_id} repos={len(repo_list)} exps={len(exposures)}")

        return SecretSafeRedactor.scrub_dict({
            "job_id": job_id,
            "workspace_id": ws,
            "target_scope": target_scope,
            "profile": cfg.profile,
            "dry_run": cfg.dry_run,
            "counts": counts,
            "warnings": warnings,
            "repositories": [r.model_dump(mode="json") for r in repo_list],
            "references": [r.model_dump(mode="json") for r in refs],
            "manifests": [m.model_dump(mode="json", exclude={"dependencies"}) for m in parsed_manifests],
            "dependencies": [d.model_dump(mode="json") for d in deps_flat],
            "build_artifacts": [a.model_dump(mode="json") for a in build_arts],
            "exposures": [e.model_dump(mode="json") for e in exposures],
            "correlations": [c.model_dump(mode="json") for c in corrs],
            "history_events": [h.model_dump(mode="json") for h in history_events],
            "resolved_flags": {k: v.model_dump() for k, v in resolved_flags.items()},
        })

    def get_overview(self, *, workspace_id: str = "default", target_scope: Optional[str] = None) -> Dict[str, Any]:
        store = self._ensure_store()
        repos = store.list_repositories(workspace_id=workspace_id, target_scope=target_scope, limit=500)
        refs = store.list_table("repo_references", workspace_id=workspace_id, limit=500)
        mans = store.list_table("repo_manifests", workspace_id=workspace_id, limit=500)
        deps = store.list_table("repo_dependencies", workspace_id=workspace_id, limit=1000)
        arts = store.list_table("repo_build_artifacts", workspace_id=workspace_id, limit=500)
        exps = store.list_table("repo_exposure_assessments", workspace_id=workspace_id, limit=500)
        corrs = store.list_table("repo_correlations", workspace_id=workspace_id, limit=500)
        hists = store.list_table("repo_history_events", workspace_id=workspace_id, limit=500)
        schema = get_stage47_parameter_schema()
        return {
            "workspace_id": sanitize_workspace_id(workspace_id),
            "target_scope": target_scope or "all",
            "kpis": {
                "repositories": len(repos),
                "public_verified": sum(1 for r in repos if r.get("visibility") == "public_verified"),
                "references": len(refs),
                "manifests": len(mans),
                "dependencies": len(deps),
                "build_artifacts": len(arts),
                "exposures": len(exps),
                "critical_exposures": sum(1 for e in exps if e.get("exposure_classification") == "critical_secret_exposure"),
                "correlations": len(corrs),
                "history_events": len(hists),
            },
            "repositories": repos,
            "manifests": mans,
            "dependencies": deps,
            "build_artifacts": arts,
            "exposures": exps,
            "correlations": corrs,
            "history_events": hists,
            "schema_summary": {
                "total_parameters": schema.total_parameters,
                "boolean_count": schema.boolean_count,
                "non_boolean_count": schema.non_boolean_count,
            },
        }

    def export_workspace_report(self, *, workspace_id: str = "default", fmt: str = "json", target_scope: Optional[str] = None, actor: str = "system") -> str:
        overview = self.get_overview(workspace_id=workspace_id, target_scope=target_scope)
        store = self._ensure_store()
        store.log_audit(workspace_id=workspace_id, action="export_report", actor=actor, target_ref=target_scope or "all", detail=f"fmt={fmt}")
        fmt_l = fmt.lower().strip()
        if fmt_l == "csv":
            return RepoIntelExporter.to_csv(overview)
        if fmt_l in ("md", "markdown"):
            return RepoIntelExporter.to_markdown(overview)
        if fmt_l == "html":
            return RepoIntelExporter.to_html(overview)
        return RepoIntelExporter.to_json(overview)
