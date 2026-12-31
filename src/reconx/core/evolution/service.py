"""
ReconX Stage 45 — Master Historical Asset Comparison, Change Detection & Evolution Service.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import threading
from typing import Any, Dict, List, Optional

from reconx.core.evolution.attributes import DEFAULT_COMPARISON_RULES
from reconx.core.evolution.catalogue import resolve_stage45_config
from reconx.core.evolution.comparator import SnapshotComparisonEngine
from reconx.core.evolution.exporter import EvolutionExporter
from reconx.core.evolution.models import (
    ComparisonResultRecord,
    EvolutionJobRecord,
    SnapshotCompleteness,
    SnapshotEntityEntry,
    SnapshotRecord,
    SnapshotRelationshipEntry,
    SnapshotSourceStatus,
)
from reconx.core.evolution.persistence import EvolutionRepository
from reconx.core.evolution.security import sanitize_scope, sanitize_workspace_id, stable_digest, validate_snapshot_id
from reconx.core.evolution.snapshots import SnapshotAssembler


def _now() -> datetime:
    return datetime.now(timezone.utc)


class HistoricalEvolutionService:
    """Orchestrates snapshot assembly, completeness evaluation, comparisons, timelines & safe backfill."""

    def __init__(self, repository: Optional[EvolutionRepository] = None) -> None:
        self._repository = repository
        self._bootstrapped = False
        self._bootstrap_lock = threading.Lock()
        self._cancelled_jobs: set[str] = set()
        if repository is not None:
            self._ensure_bootstrapped()

    def _ensure_bootstrapped(self) -> None:
        with self._bootstrap_lock:
            if self._repository is None:
                self._repository = EvolutionRepository()
            if not self._bootstrapped:
                self._repository.sync_comparison_rules(DEFAULT_COMPARISON_RULES)
                self._bootstrapped = True

    @property
    def repository(self) -> EvolutionRepository:
        self._ensure_bootstrapped()
        assert self._repository is not None
        return self._repository

    @repository.setter
    def repository(self, value: EvolutionRepository) -> None:
        self._repository = value
        self._bootstrapped = False

    # ------------------------------------------------------------------
    # Snapshot Assembly & Completeness
    # ------------------------------------------------------------------
    def create_snapshot(
        self,
        *,
        workspace_id: str = "default",
        target_scope: str = "default",
        entities: Optional[List[SnapshotEntityEntry | Dict[str, Any]]] = None,
        relationships: Optional[List[SnapshotRelationshipEntry | Dict[str, Any]]] = None,
        source_statuses: Optional[List[SnapshotSourceStatus | Dict[str, Any]]] = None,
        collection_status: str = "completed",
        completeness_override: Optional[SnapshotCompleteness] = None,
        scope_definition_ref: str = "default",
        collection_id: Optional[str] = None,
        execution_id: Optional[str] = None,
        source_tools: Optional[List[str]] = None,
        external_providers: Optional[List[str]] = None,
        enabled_stages: Optional[List[str]] = None,
        enabled_capabilities: Optional[List[str]] = None,
        unavailable_tools: Optional[List[str]] = None,
        rate_limited_providers: Optional[List[str]] = None,
        timed_out_sources: Optional[List[str]] = None,
        disabled_stages: Optional[List[str]] = None,
        errors: Optional[List[str]] = None,
        collection_started_at: Optional[datetime] = None,
        collection_ended_at: Optional[datetime] = None,
    ) -> SnapshotRecord:
        if entities is None:
            snap, ents, rels, srcs = SnapshotAssembler.reconstruct_from_host_db(
                engine=self.repository._engine,
                workspace_id=workspace_id,
                target_scope=target_scope,
            )
        else:
            snap, ents, rels, srcs = SnapshotAssembler.build_snapshot_from_inputs(
                workspace_id=workspace_id,
                target_scope=target_scope,
                entities=entities,
                relationships=relationships,
                source_statuses=source_statuses,
                collection_id=collection_id,
                execution_id=execution_id,
                scope_definition_ref=scope_definition_ref,
                collection_status=collection_status,
                completeness_override=completeness_override,
                source_tools=source_tools,
                external_providers=external_providers,
                enabled_stages=enabled_stages,
                enabled_capabilities=enabled_capabilities,
                unavailable_tools=unavailable_tools,
                rate_limited_providers=rate_limited_providers,
                timed_out_sources=timed_out_sources,
                disabled_stages=disabled_stages,
                errors=errors,
                collection_started_at=collection_started_at,
                collection_ended_at=collection_ended_at,
            )
        self.repository.save_snapshot_bundle(snap, ents, rels, srcs)
        return snap

    def list_snapshots(self, **kwargs: Any) -> List[SnapshotRecord]:
        return self.repository.list_snapshots(**kwargs)

    def get_snapshot_detail(self, snapshot_id: str, *, workspace_id: str = "default") -> Optional[Dict[str, Any]]:
        sid = validate_snapshot_id(snapshot_id)
        bundle = self.repository.get_snapshot_bundle(sid, workspace_id=workspace_id)
        if not bundle:
            return None
        snap, ents, rels, srcs = bundle
        return {
            "snapshot": snap.model_dump(mode="json"),
            "entities_count": len(ents),
            "relationships_count": len(rels),
            "sources": [s.model_dump(mode="json") for s in srcs],
            "entities_preview": [e.model_dump(mode="json") for e in ents[:100]],
        }

    # ------------------------------------------------------------------
    # Historical Snapshot Comparison
    # ------------------------------------------------------------------
    def compare_snapshots(
        self,
        *,
        workspace_id: str = "default",
        baseline_snapshot_id: Optional[str] = None,
        current_snapshot_id: Optional[str] = None,
        profile: Optional[str] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        dry_run: Optional[bool] = None,
        entity_focus: Optional[str] = None,
        app_focus: Optional[str] = None,
    ) -> Dict[str, Any]:
        ov = dict(explicit_overrides or {})
        ws = sanitize_workspace_id(workspace_id)
        ov["workspace_id"] = ws
        if dry_run is not None:
            ov["dry_run"] = dry_run
        cfg, _, warnings = resolve_stage45_config(profile=profile, explicit_overrides=ov)

        b_id = baseline_snapshot_id or cfg.baseline_snapshot_id or None
        c_id = current_snapshot_id or cfg.current_snapshot_id or None
        if not b_id or not c_id:
            snaps = self.repository.list_snapshots(
                workspace_id=ws,
                target_scope=cfg.target_scope if cfg.target_scope != "default" else None,
                completeness_state="complete" if cfg.compare_complete_only else None,
                limit=50,
            )
            if len(snaps) < 2:
                raise ValueError("Need at least two compatible snapshots in workspace to compare.")
            c_id = c_id or snaps[0].snapshot_id
            if not b_id:
                curr_snap_tmp = next((s for s in snaps if s.snapshot_id == c_id), snaps[0])
                match = next(
                    (s for s in snaps if s.snapshot_id != c_id and s.target_scope == curr_snap_tmp.target_scope and s.scope_definition_ref == curr_snap_tmp.scope_definition_ref),
                    None,
                )
                if not match:
                    raise ValueError("No compatible baseline snapshot found matching current target and scope definition.")
                b_id = match.snapshot_id

        validate_snapshot_id(b_id)
        validate_snapshot_id(c_id)
        b_bundle = self.repository.get_snapshot_bundle(b_id, workspace_id=ws)
        c_bundle = self.repository.get_snapshot_bundle(c_id, workspace_id=ws)
        if not b_bundle or not c_bundle:
            raise KeyError(f"One or both snapshot IDs ('{b_id}', '{c_id}') not found in workspace '{ws}'.")

        base_snap, base_ents, base_rels, _ = b_bundle
        curr_snap, curr_ents, curr_rels, _ = c_bundle

        prior_abs, miss_counts = self.repository.get_prior_absence_and_miss_maps(ws)
        comp_rec, changes, attr_deltas, gdelta, pres_updates = SnapshotComparisonEngine.compare(
            baseline=base_snap,
            baseline_entities=base_ents,
            baseline_rels=base_rels,
            current=curr_snap,
            current_entities=curr_ents,
            current_rels=curr_rels,
            cfg=cfg,
            prior_absence_map=prior_abs,
            consecutive_misses_map=miss_counts,
            entity_focus=entity_focus,
            app_focus=app_focus,
        )
        if not cfg.dry_run:
            self.repository.save_comparison_bundle(comp_rec, changes, attr_deltas, gdelta, pres_updates)

        return {
            "dry_run": cfg.dry_run,
            "warnings": warnings,
            "comparison": comp_rec.model_dump(mode="json"),
            "changes": [c.model_dump(mode="json") for c in changes],
            "graph_delta": gdelta.model_dump(mode="json"),
        }

    # ------------------------------------------------------------------
    # Backfill, Checkpointing & Cancellation (Never Auto-Run on Startup)
    # ------------------------------------------------------------------
    async def run_backfill_async(
        self,
        *,
        workspace_id: str = "default",
        target_scope: str = "default",
        profile: Optional[str] = "dry_run_backfill",
        dry_run: Optional[bool] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        resume_job_id: Optional[str] = None,
    ) -> EvolutionJobRecord:
        ws = sanitize_workspace_id(workspace_id)
        scope = sanitize_scope(target_scope)
        ov = dict(explicit_overrides or {})
        ov["workspace_id"] = ws
        ov["target_scope"] = scope
        if dry_run is not None:
            ov["dry_run"] = dry_run
        cfg, _, _ = resolve_stage45_config(profile=profile, explicit_overrides=ov)

        if resume_job_id and (prev := self.repository.get_job(resume_job_id)):
            job = prev
            job.status = "running"
        else:
            job = EvolutionJobRecord(
                workspace_id=ws,
                job_kind="backfill",
                profile=cfg.profile,
                status="running",
                dry_run=cfg.dry_run,
                config=cfg.model_dump(mode="json", exclude={"resolved_flags"}),
                before_snapshot=self.repository.get_overview_metrics(ws),
            )
            self.repository.save_job(job)

        if not cfg.allow_reconstructed_snapshots:
            job.status = "completed"
            job.completed_at = _now()
            self.repository.save_job(job)
            return job

        try:
            snap, ents, rels, srcs = await asyncio.to_thread(
                SnapshotAssembler.reconstruct_from_host_db,
                engine=self.repository._engine,
                workspace_id=ws,
                target_scope=scope,
                max_records=cfg.max_backfill_records,
            )
            job.total_items = len(ents)
            if job.job_id in self._cancelled_jobs:
                job.cancelled = True
                job.status = "cancelled"
            elif not cfg.dry_run:
                self.repository.save_snapshot_bundle(snap, ents, rels, srcs)
                job.processed_items = len(ents)
                existing_snaps = self.repository.list_snapshots(workspace_id=ws, target_scope=scope, limit=5)
                if len(existing_snaps) >= 2:
                    cmp_res = self.compare_snapshots(
                        workspace_id=ws,
                        baseline_snapshot_id=existing_snaps[1].snapshot_id,
                        current_snapshot_id=existing_snaps[0].snapshot_id,
                        dry_run=False,
                    )
                    job.changes_detected = cmp_res["comparison"]["total_changes"]
            else:
                job.processed_items = len(ents)

            job.checkpoints.append({
                "ckpt_id": f"hck_{stable_digest(f'{job.job_id}:{job.processed_items}', 12)}",
                "batch_index": 1,
                "processed_count": job.processed_items,
            })
        except Exception as exc:
            job.errors_count += 1
            job.errors.append({
                "err_id": f"herr_{stable_digest(f'{job.job_id}:{exc}', 12)}",
                "stage_name": "backfill",
                "error_type": type(exc).__name__,
                "error_message": str(exc)[:500],
            })
            job.status = "failed"
            job.completed_at = _now()
            self.repository.save_job(job)
            return job

        if not job.cancelled:
            job.status = "completed"
        job.completed_at = _now()
        job.after_snapshot = self.repository.get_overview_metrics(ws)
        self.repository.save_job(job)
        return job

    def run_backfill(self, **kwargs: Any) -> EvolutionJobRecord:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(self.run_backfill_async(**kwargs))
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(lambda: asyncio.run(self.run_backfill_async(**kwargs))).result()

    def cancel_job(self, job_id: str) -> bool:
        self._cancelled_jobs.add(job_id)
        job = self.repository.get_job(job_id)
        if not job:
            return False
        job.cancelled = True
        job.status = "cancelled"
        job.completed_at = _now()
        self.repository.save_job(job)
        return True

    # ------------------------------------------------------------------
    # Queries, Timelines, Reversible Assessments & Exports
    # ------------------------------------------------------------------
    def get_overview(self, workspace_id: str = "default") -> Dict[str, Any]:
        return self.repository.get_overview_metrics(workspace_id)

    def list_comparisons(self, **kwargs: Any) -> List[ComparisonResultRecord]:
        return self.repository.list_comparisons(**kwargs)

    def query_changes(self, **kwargs: Any) -> Dict[str, Any]:
        return self.repository.query_changes(**kwargs)

    def get_change_detail(self, change_id: str, *, workspace_id: str = "default") -> Optional[Dict[str, Any]]:
        return self.repository.get_change_detail(change_id, workspace_id=workspace_id)

    def reverse_assessment(self, change_id: str, **kwargs: Any) -> Dict[str, Any]:
        return self.repository.reverse_change_assessment(change_id, **kwargs)

    def get_entity_timeline(self, entity: str, *, workspace_id: str = "default", limit: int = 200) -> Dict[str, Any]:
        return self.repository.get_entity_timeline(entity, workspace_id=workspace_id, limit=limit)

    def get_graph_delta(self, comparison_id: str, *, workspace_id: str = "default") -> Optional[Dict[str, Any]]:
        return self.repository.get_graph_delta(comparison_id, workspace_id=workspace_id)

    def list_jobs(self, workspace_id: str = "default", limit: int = 50) -> List[EvolutionJobRecord]:
        return self.repository.list_jobs(workspace_id=workspace_id, limit=limit)

    def get_job(self, job_id: str) -> Optional[EvolutionJobRecord]:
        return self.repository.get_job(job_id)

    def export_report(self, *, workspace_id: str = "default", fmt: str = "json") -> str:
        ws = sanitize_workspace_id(workspace_id)
        return EvolutionExporter.export(
            snapshots=self.repository.list_snapshots(workspace_id=ws, limit=200),
            comparisons=self.repository.list_comparisons(workspace_id=ws, limit=50),
            changes=self.repository.query_changes(workspace_id=ws, limit=500)["items"],
            metrics=self.repository.get_overview_metrics(ws),
            fmt=fmt,
        )


evolution_service = HistoricalEvolutionService()
