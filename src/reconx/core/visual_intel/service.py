"""
ReconX Stage 48 — Visual & Content Intelligence Orchestration Service.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from sqlalchemy.engine import Engine

from reconx.core.visual_intel.brands import BrandAndProductIndicatorEngine
from reconx.core.visual_intel.capture import ScreenshotCaptureEngine
from reconx.core.visual_intel.catalogue import get_stage48_parameter_schema, resolve_visual_config
from reconx.core.visual_intel.classifier import PageContentAndInterfaceClassifier
from reconx.core.visual_intel.clustering import VisualSimilarityAndHistoryEngine
from reconx.core.visual_intel.correlator import VisualCorrelationEngine
from reconx.core.visual_intel.exporter import VisualIntelExporter
from reconx.core.visual_intel.fingerprints import compute_visual_fingerprint
from reconx.core.visual_intel.local_ai import LocalVisionAiAssistant
from reconx.core.visual_intel.models import (
    BrandIndicatorResult,
    CaptureStatus,
    OcrExtractionResult,
    PageClassificationResult,
    VisualArtifact,
    VisualCaptureRecord,
    VisualComparisonResult,
    VisualCorrelationOrAiRecord,
    VisualFingerprint,
    new_uid,
)
from reconx.core.visual_intel.ocr import OptionalOcrEngine
from reconx.core.visual_intel.persistence import VisualIntelRepository
from reconx.core.visual_intel.security import sanitize_workspace_id
from reconx.core.visual_intel.storage import VisualArtifactStore


class VisualIntelService:
    """Orchestrates capture, integrity, fingerprinting, classification, OCR, brands, clustering, history, AI & export."""

    def __init__(
        self,
        engine: Optional[Engine] = None,
        *,
        artifact_dir: Optional[Path] = None,
        ocr_runner: Optional[Callable[[bytes, str, int], Tuple[str, List[Dict[str, Any]], float]]] = None,
        ai_runner: Optional[Callable[[Dict[str, Any], int], Dict[str, Any]]] = None,
    ) -> None:
        self.engine = engine
        self.store = VisualIntelRepository(engine) if engine is not None else None
        self.artifact_store = VisualArtifactStore(artifact_dir)
        self.capture_engine = ScreenshotCaptureEngine(self.artifact_store)
        self.ocr_engine = OptionalOcrEngine(custom_runner=ocr_runner)
        self.ai_assistant = LocalVisionAiAssistant(local_runner=ai_runner)

    def _ensure_store(self) -> VisualIntelRepository:
        if self.store is not None:
            return self.store
        from reconx.core.database.session import sync_engine

        self.engine = sync_engine
        self.store = VisualIntelRepository(sync_engine)
        return self.store

    def run_visual_analysis(
        self,
        *,
        workspace_id: str = "default",
        target_scope: str = "default",
        profile: Optional[str] = None,
        overrides: Optional[Dict[str, Any]] = None,
        urls: Optional[List[str]] = None,
        offline_fixtures: Optional[List[Dict[str, Any]]] = None,
        snapshot_id: Optional[str] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
        actor: str = "system",
    ) -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        cfg, resolved_flags, warnings = resolve_visual_config(profile=profile, explicit_overrides=overrides)
        exec_id = new_uid("vjob")

        # Load prior captures per URL cleanly for Stage 45 comparison when persistence enabled
        prior_by_url: Dict[str, Dict[str, Any]] = {}
        prior_fps: Dict[str, Dict[str, Any]] = {}
        prior_arts: Dict[str, Dict[str, Any]] = {}
        if not cfg.dry_run and (self.engine is not None or self.store is not None):
            db = self._ensure_store()
            for c in db.list_table("vis_captures", workspace_id=ws, limit=500):
                if c.get("capture_status") in ("captured", "dedup_reused"):
                    prior_by_url[c["url"]] = c
            for fp in db.list_table("vis_fingerprints", workspace_id=ws, limit=500):
                prior_fps[fp["capture_id"]] = fp
            for ar in db.list_table("vis_artifacts", workspace_id=ws, limit=500):
                prior_arts[ar["artifact_id"]] = ar

        captures: List[VisualCaptureRecord] = []
        artifacts: List[VisualArtifact] = []
        fingerprints: List[VisualFingerprint] = []
        classifications: List[PageClassificationResult] = []
        ocrs: List[OcrExtractionResult] = []
        brands: List[BrandIndicatorResult] = []
        corrs_ai: List[VisualCorrelationOrAiRecord] = []
        comparisons: List[VisualComparisonResult] = []

        fp_by_cap: Dict[str, VisualFingerprint] = {}
        bytes_by_cap: Dict[str, bytes] = {}
        per_host_counts: Dict[str, int] = {}

        def _process_captured(cap: VisualCaptureRecord, art: Optional[VisualArtifact], dom_feats: Dict[str, Any]) -> None:
            captures.append(cap)
            if art is None:
                return
            artifacts.append(art)
            img_bytes = self.artifact_store.read_artifact_bytes(art.storage_rel_path)
            bytes_by_cap[cap.capture_id] = img_bytes

            # Fingerprinting
            fp = compute_visual_fingerprint(
                capture_id=cap.capture_id,
                artifact=art,
                image_bytes=img_bytes,
                enable_phash=cfg.enable_fingerprint_phash,
                enable_dhash=cfg.enable_fingerprint_dhash,
                enable_ahash=cfg.enable_fingerprint_ahash,
                enable_histogram=cfg.enable_histogram_analysis,
                enable_layout=cfg.enable_layout_features,
            )
            fingerprints.append(fp)
            fp_by_cap[cap.capture_id] = fp

            # OCR & Redacted Text Extraction
            ocr_res = self.ocr_engine.extract(
                capture_id=cap.capture_id,
                workspace_id=ws,
                image_bytes=img_bytes,
                dom_features=dom_feats,
                config=cfg,
            )
            ocrs.append(ocr_res)

            # Page Content, Login & Dashboard Classification
            cls_res = PageContentAndInterfaceClassifier.classify(
                capture_id=cap.capture_id,
                url=cap.final_url or cap.url,
                http_status=cap.http_status,
                dom_features=dom_feats,
                ocr_text=ocr_res.extracted_text_redacted,
                workspace_id=ws,
                target_scope=target_scope,
            )
            classifications.append(cls_res)

            # Conservative Brand/Product Indicators
            detected_brands = (
                BrandAndProductIndicatorEngine.detect(
                    capture_id=cap.capture_id,
                    dom_features=dom_feats,
                    ocr_text=ocr_res.extracted_text_redacted,
                    enable_fp_filter=cfg.enable_false_positive_filter,
                    workspace_id=ws,
                    target_scope=target_scope,
                )
                if cfg.enable_brand_indicators
                else []
            )
            brands.extend(detected_brands)

            # Technical Correlations + Optional Local AI Assessment
            if cfg.enable_technical_correlation:
                corrs_ai.extend(
                    VisualCorrelationEngine.build_correlations(
                        capture=cap,
                        classification=cls_res,
                        brands=detected_brands,
                        engine=self.engine,
                        workspace_id=ws,
                        target_scope=target_scope,
                    )
                )
            corrs_ai.append(
                self.ai_assistant.assess_capture(
                    capture=cap,
                    deterministic_cls=cls_res,
                    ocr_text_redacted=ocr_res.extracted_text_redacted,
                    config=cfg,
                    workspace_id=ws,
                    target_scope=target_scope,
                )
            )

            # Stage 45 Historical Comparison if prior capture exists for this URL
            if cfg.enable_historical_comparison and cap.url in prior_by_url:
                prev_row = prior_by_url[cap.url]
                prev_fp_row = prior_fps.get(prev_row["capture_id"])
                prev_art_row = prior_arts.get(prev_row.get("artifact_id") or "")
                prev_cap = VisualCaptureRecord(
                    capture_id=prev_row["capture_id"],
                    workspace_id=ws,
                    target_scope=prev_row.get("target_scope", target_scope),
                    snapshot_id=prev_row.get("snapshot_id"),
                    url=prev_row["url"],
                    artifact_id=prev_row.get("artifact_id"),
                    rendering_engine=prev_row.get("rendering_engine", "chromium_headless"),
                    viewport_width=int(prev_row.get("viewport_width") or 1280),
                    viewport_height=int(prev_row.get("viewport_height") or 720),
                )
                prev_fp = None
                if prev_fp_row:
                    import json as _j
                    prev_fp = VisualFingerprint(
                        capture_id=prev_cap.capture_id,
                        artifact_id=prev_fp_row["artifact_id"],
                        phash_hex=prev_fp_row["phash_hex"],
                        dhash_hex=prev_fp_row["dhash_hex"],
                        ahash_hex=prev_fp_row["ahash_hex"],
                        histogram=_j.loads(prev_fp_row.get("histogram_json") or "[]"),
                    )
                prev_bytes = None
                if prev_art_row:
                    try:
                        prev_bytes = self.artifact_store.read_artifact_bytes(prev_art_row["storage_rel_path"])
                    except Exception:
                        prev_bytes = None
                comparisons.append(
                    VisualSimilarityAndHistoryEngine.compare_snapshots(
                        baseline_cap=prev_cap,
                        baseline_fp=prev_fp,
                        baseline_bytes=prev_bytes,
                        current_cap=cap,
                        current_fp=fp,
                        current_bytes=img_bytes,
                        artifact_store=self.artifact_store,
                        generate_diff_overlay=cfg.generate_diff_overlay,
                        workspace_id=ws,
                        target_scope=target_scope,
                    )
                )

        # 1. Process live authorized URLs (strictly bounded by budgets)
        for u in urls or []:
            if len(captures) >= cfg.per_execution_budget:
                captures.append(VisualCaptureRecord(
                    workspace_id=ws, target_scope=target_scope, url=u,
                    capture_status=CaptureStatus.BUDGET_EXCEEDED, execution_id=exec_id,
                    error_message=f"Exceeded per_execution_budget ({cfg.per_execution_budget}).",
                ))
                continue
            host = (urlparse(u).hostname or "").lower()
            per_host_counts[host] = per_host_counts.get(host, 0) + 1
            if per_host_counts[host] > cfg.per_target_budget:
                captures.append(VisualCaptureRecord(
                    workspace_id=ws, target_scope=target_scope, url=u,
                    capture_status=CaptureStatus.BUDGET_EXCEEDED, execution_id=exec_id,
                    error_message=f"Exceeded per_target_budget ({cfg.per_target_budget}) for '{host}'.",
                ))
                continue
            cap, art, dom_feats = self.capture_engine.capture_url(
                url=u, config=cfg, workspace_id=ws, target_scope=target_scope,
                snapshot_id=snapshot_id, execution_id=exec_id, cancel_check=cancel_check,
            )
            _process_captured(cap, art, dom_feats)

        # 2. Process offline fixtures / deterministic HTML-PNG bundles
        for fx in offline_fixtures or []:
            if len(captures) >= cfg.per_execution_budget:
                break
            cap, art, dom_feats = self.capture_engine.ingest_offline_fixture(
                url=str(fx.get("url") or "https://fixture.example.com/"),
                image_bytes=fx.get("image_bytes"),
                html_content=str(fx.get("html_content") or ""),
                config=cfg,
                workspace_id=ws,
                target_scope=target_scope,
                snapshot_id=fx.get("snapshot_id") or snapshot_id,
                execution_id=exec_id,
                canonical_page_id=fx.get("canonical_page_id"),
                application_id=fx.get("application_id"),
                http_status=fx.get("http_status", 200),
                rendering_engine=str(fx.get("rendering_engine") or "offline_fixture"),
                engine_version=str(fx.get("engine_version") or "48.1.0"),
            )
            _process_captured(cap, art, dom_feats)

        clusters = (
            VisualSimilarityAndHistoryEngine.build_clusters(
                captures=captures,
                fingerprints_by_cap=fp_by_cap,
                bytes_by_cap=bytes_by_cap,
                threshold=cfg.similarity_threshold,
                workspace_id=ws,
                target_scope=target_scope,
            )
            if cfg.enable_similarity_clustering
            else []
        )

        counts = {
            "captures": len(captures),
            "captured_ok": sum(1 for c in captures if c.capture_status in (CaptureStatus.CAPTURED, CaptureStatus.DEDUP_REUSED)),
            "artifacts": len(artifacts),
            "fingerprints": len(fingerprints),
            "classifications": len(classifications),
            "login_portals": sum(1 for cl in classifications if "login" in cl.interface_subtype.value or "mfa" in cl.interface_subtype.value),
            "dashboards": sum(1 for cl in classifications if "dashboard" in cl.interface_subtype.value or cl.primary_category.value == "dashboard"),
            "brands": len(brands),
            "clusters": len(clusters),
            "comparisons": len(comparisons),
            "correlations_ai": len(corrs_ai),
        }

        if not cfg.dry_run and (self.engine is not None or self.store is not None):
            db = self._ensure_store()
            for art in artifacts:
                db.upsert_artifact(art)
            # Re-bind capture artifact_id after deduplication upsert cleanly
            sha_to_aid = {a.content_sha256: a.artifact_id for a in artifacts}
            for cap in captures:
                if cap.artifact_id:
                    for art in artifacts:
                        if art.artifact_id == cap.artifact_id:
                            cap.artifact_id = sha_to_aid.get(art.content_sha256, cap.artifact_id)
                            break
                db.insert_capture(cap)
            for fp in fingerprints:
                db.insert_fingerprint(fp)
            for cl in classifications:
                db.insert_classification(cl)
            for o in ocrs:
                db.insert_ocr(o)
            db.insert_brands(brands)
            db.insert_clusters(clusters)
            for cmp in comparisons:
                db.insert_comparison(cmp)
            db.insert_correlations_ai(corrs_ai)
            db.log_audit_or_job(
                workspace_id=ws, target_scope=target_scope, record_kind="job",
                status="completed", actor=actor, job_id=exec_id, profile=cfg.profile,
                target_ref=target_scope, detail=f"Stage 48 execution {exec_id}", counts=counts,
            )

        return {
            "execution_id": exec_id,
            "workspace_id": ws,
            "target_scope": target_scope,
            "profile": cfg.profile,
            "dry_run": cfg.dry_run,
            "counts": counts,
            "warnings": warnings,
            "captures": [c.model_dump(mode="json") for c in captures],
            "artifacts": [a.model_dump(mode="json") for a in artifacts],
            "fingerprints": [f.model_dump(mode="json") for f in fingerprints],
            "classifications": [cl.model_dump(mode="json") for cl in classifications],
            "ocr_results": [o.model_dump(mode="json") for o in ocrs],
            "brands": [b.model_dump(mode="json") for b in brands],
            "clusters": [c.model_dump(mode="json") for c in clusters],
            "comparisons": [cmp.model_dump(mode="json") for cmp in comparisons],
            "correlations_ai": [ca.model_dump(mode="json") for ca in corrs_ai],
            "resolved_flags": {k: v.model_dump() for k, v in resolved_flags.items()},
        }

    def compare_two_captures(self, *, baseline_capture_id: str, current_capture_id: str, workspace_id: str = "default") -> VisualComparisonResult:
        db = self._ensure_store()
        ws = sanitize_workspace_id(workspace_id)
        caps = {c["capture_id"]: c for c in db.list_table("vis_captures", workspace_id=ws, limit=1000)}
        fps = {f["capture_id"]: f for f in db.list_table("vis_fingerprints", workspace_id=ws, limit=1000)}
        arts = {a["artifact_id"]: a for a in db.list_table("vis_artifacts", workspace_id=ws, limit=1000)}
        ocrs = {o["capture_id"]: o for o in db.list_table("vis_ocr_results", workspace_id=ws, limit=1000)}

        ba = caps.get(baseline_capture_id)
        cb = caps.get(current_capture_id)
        cap_a = VisualCaptureRecord(**{**ba, "provenance": {}}) if ba else None
        cap_b = VisualCaptureRecord(**{**cb, "provenance": {}}) if cb else None

        import json as _j
        fp_a = VisualFingerprint(**{**fps[baseline_capture_id], "histogram": _j.loads(fps[baseline_capture_id].get("histogram_json") or "[]")}) if baseline_capture_id in fps else None
        fp_b = VisualFingerprint(**{**fps[current_capture_id], "histogram": _j.loads(fps[current_capture_id].get("histogram_json") or "[]")}) if current_capture_id in fps else None

        b_bytes = self.artifact_store.read_artifact_bytes(arts[ba["artifact_id"]]["storage_rel_path"]) if (ba and ba.get("artifact_id") in arts) else None
        c_bytes = self.artifact_store.read_artifact_bytes(arts[cb["artifact_id"]]["storage_rel_path"]) if (cb and cb.get("artifact_id") in arts) else None

        res = VisualSimilarityAndHistoryEngine.compare_snapshots(
            baseline_cap=cap_a, baseline_fp=fp_a, baseline_bytes=b_bytes,
            current_cap=cap_b, current_fp=fp_b, current_bytes=c_bytes,
            baseline_text=(ocrs.get(baseline_capture_id) or {}).get("extracted_text_redacted", ""),
            current_text=(ocrs.get(current_capture_id) or {}).get("extracted_text_redacted", ""),
            artifact_store=self.artifact_store, generate_diff_overlay=True, workspace_id=ws,
        )
        db.insert_comparison(res)
        return res

    def get_overview(self, *, workspace_id: str = "default") -> Dict[str, Any]:
        db = self._ensure_store()
        ws = sanitize_workspace_id(workspace_id)
        caps = db.list_table("vis_captures", workspace_id=ws, limit=500)
        arts = db.list_table("vis_artifacts", workspace_id=ws, limit=500)
        fps = db.list_table("vis_fingerprints", workspace_id=ws, limit=500)
        clss = db.list_table("vis_classifications", workspace_id=ws, limit=500)
        ocrs = db.list_table("vis_ocr_results", workspace_id=ws, limit=500)
        brds = db.list_table("vis_brand_indicators", workspace_id=ws, limit=500)
        clus = db.list_table("vis_similarity_clusters", workspace_id=ws, limit=500)
        cmps = db.list_table("vis_comparisons", workspace_id=ws, limit=500)
        cais = db.list_table("vis_correlations_ai", workspace_id=ws, limit=500)
        sch = get_stage48_parameter_schema()
        return {
            "workspace_id": ws,
            "kpis": {
                "captures": len(caps),
                "artifacts": len(arts),
                "fingerprints": len(fps),
                "classifications": len(clss),
                "login_interfaces": sum(1 for c in clss if "login" in str(c.get("interface_subtype")) or c.get("primary_category") == "login_page"),
                "dashboards": sum(1 for c in clss if "dashboard" in str(c.get("interface_subtype")) or c.get("primary_category") == "dashboard"),
                "brand_indicators": len(brds),
                "clusters": len(clus),
                "comparisons": len(cmps),
                "failures": sum(1 for c in caps if c.get("capture_status") not in ("captured", "dedup_reused")),
                "pending_reviews": sum(1 for c in clss if c.get("review_state") == "unreviewed"),
            },
            "captures": caps,
            "artifacts": arts,
            "classifications": clss,
            "ocr_results": ocrs,
            "brands": brds,
            "clusters": clus,
            "comparisons": cmps,
            "correlations_ai": cais,
            "schema_summary": {
                "total_parameters": sch.total_parameters,
                "boolean_count": sch.boolean_count,
                "non_boolean_count": sch.non_boolean_count,
            },
        }

    def export_report(self, *, workspace_id: str = "default", fmt: str = "json", actor: str = "system") -> str:
        ov = self.get_overview(workspace_id=workspace_id)
        self._ensure_store().log_audit_or_job(
            workspace_id=workspace_id, target_scope="all", record_kind="audit",
            status="ok", actor=actor, detail=f"export fmt={fmt}",
        )
        fl = fmt.lower().strip()
        if fl == "csv":
            return VisualIntelExporter.to_csv(ov)
        if fl in ("md", "markdown"):
            return VisualIntelExporter.to_markdown(ov)
        if fl == "html":
            return VisualIntelExporter.to_html(ov)
        return VisualIntelExporter.to_json(ov)
