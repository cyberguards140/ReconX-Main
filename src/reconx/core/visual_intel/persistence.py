"""
ReconX Stage 48 — SQLite / SQLAlchemy Persistence Layer for the 10 `vis_*` Tables.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import text
from sqlalchemy.engine import Engine

from reconx.core.visual_intel.models import (
    BrandIndicatorResult,
    OcrExtractionResult,
    PageClassificationResult,
    VisualArtifact,
    VisualCaptureRecord,
    VisualComparisonResult,
    VisualCorrelationOrAiRecord,
    VisualFingerprint,
    VisualSimilarityCluster,
    new_uid,
    utc_now,
)
from reconx.core.visual_intel.security import redact_visual_text, sanitize_workspace_id


def _iso(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


class VisualIntelRepository:
    """Transactional CRUD repository over Stage 48's 10 `vis_*` tables."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def upsert_artifact(self, art: VisualArtifact) -> str:
        ws = sanitize_workspace_id(art.workspace_id)
        with self.engine.begin() as conn:
            row = conn.execute(
                text("SELECT artifact_id FROM vis_artifacts WHERE workspace_id=:ws AND content_sha256=:sha"),
                {"ws": ws, "sha": art.content_sha256},
            ).fetchone()
            if row:
                art.artifact_id = str(row[0])
                return art.artifact_id
            conn.execute(
                text(
                    "INSERT INTO vis_artifacts (artifact_id, workspace_id, content_sha256, storage_rel_path, "
                    "thumb_rel_path, image_format, width, height, file_size_bytes, is_valid, integrity_status, created_at) "
                    "VALUES (:aid, :ws, :sha, :rel, :trel, :fmt, :w, :h, :sz, :val, :ist, :cat)"
                ),
                {
                    "aid": art.artifact_id, "ws": ws, "sha": art.content_sha256,
                    "rel": art.storage_rel_path, "trel": art.thumb_rel_path,
                    "fmt": art.image_format, "w": art.width, "h": art.height,
                    "sz": art.file_size_bytes, "val": 1 if art.is_valid else 0,
                    "ist": art.integrity_status, "cat": _iso(art.created_at),
                },
            )
            return art.artifact_id

    def insert_capture(self, cap: VisualCaptureRecord) -> None:
        ws = sanitize_workspace_id(cap.workspace_id)
        title_clean, _ = redact_visual_text(cap.page_title or "", redact_pii=True)
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO vis_captures (capture_id, workspace_id, target_scope, canonical_page_id, application_id, "
                    "snapshot_id, execution_id, url, final_url, artifact_id, capture_status, capture_mode, rendering_engine, "
                    "engine_version, viewport_width, viewport_height, device_scale_factor, full_page, http_status, page_title, "
                    "error_message, evidence_ref, provenance_json, captured_at) "
                    "VALUES (:cid, :ws, :ts, :cpid, :aid, :sid, :eid, :url, :furl, :artid, :st, :cm, :re, :ev, :vw, :vh, "
                    ":dpr, :fp, :hs, :pt, :err, :eref, :prov, :cat)"
                ),
                {
                    "cid": cap.capture_id, "ws": ws, "ts": cap.target_scope,
                    "cpid": cap.canonical_page_id, "aid": cap.application_id,
                    "sid": cap.snapshot_id, "eid": cap.execution_id,
                    "url": cap.url, "furl": cap.final_url, "artid": cap.artifact_id,
                    "st": cap.capture_status.value, "cm": cap.capture_mode.value,
                    "re": cap.rendering_engine, "ev": cap.engine_version,
                    "vw": cap.viewport_width, "vh": cap.viewport_height,
                    "dpr": cap.device_scale_factor, "fp": 1 if cap.full_page else 0,
                    "hs": cap.http_status, "pt": title_clean[:500] if title_clean else None,
                    "err": redact_visual_text(cap.error_message or "", redact_pii=False)[0] if cap.error_message else None,
                    "eref": cap.evidence_ref, "prov": json.dumps(cap.provenance, default=str),
                    "cat": _iso(cap.captured_at),
                },
            )

    def insert_fingerprint(self, fp: VisualFingerprint) -> None:
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO vis_fingerprints (fp_id, capture_id, artifact_id, workspace_id, algorithm_name, algorithm_version, "
                    "phash_hex, dhash_hex, ahash_hex, histogram_json, dominant_colors_json, layout_signature_json, params_json, generation_ms, created_at) "
                    "VALUES (:fid, :cid, :aid, :ws, :an, :av, :ph, :dh, :ah, :hist, :dom, :lay, :prm, :ms, :cat)"
                ),
                {
                    "fid": fp.fp_id, "cid": fp.capture_id, "aid": fp.artifact_id,
                    "ws": sanitize_workspace_id(fp.workspace_id), "an": fp.algorithm_name, "av": fp.algorithm_version,
                    "ph": fp.phash_hex, "dh": fp.dhash_hex, "ah": fp.ahash_hex,
                    "hist": json.dumps(fp.histogram), "dom": json.dumps(fp.dominant_colors),
                    "lay": json.dumps(fp.layout_signature), "prm": json.dumps(fp.params),
                    "ms": fp.generation_ms, "cat": _iso(fp.created_at),
                },
            )

    def insert_classification(self, cls_r: PageClassificationResult) -> None:
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO vis_classifications (cls_id, capture_id, workspace_id, target_scope, primary_category, "
                    "interface_subtype, alternatives_json, supporting_signals_json, contradictory_signals_json, rules_matched_json, "
                    "confidence_score, rule_version, review_state, evidence_refs_json, classified_at) "
                    "VALUES (:clid, :cid, :ws, :ts, :pc, :isub, :alt, :sup, :con, :rm, :conf, :rv, :rs, :erefs, :cat)"
                ),
                {
                    "clid": cls_r.cls_id, "cid": cls_r.capture_id,
                    "ws": sanitize_workspace_id(cls_r.workspace_id), "ts": cls_r.target_scope,
                    "pc": cls_r.primary_category.value, "isub": cls_r.interface_subtype.value,
                    "alt": json.dumps(cls_r.alternatives), "sup": json.dumps(cls_r.supporting_signals),
                    "con": json.dumps(cls_r.contradictory_signals), "rm": json.dumps(cls_r.rules_matched),
                    "conf": float(cls_r.confidence_score), "rv": cls_r.rule_version,
                    "rs": cls_r.review_state, "erefs": json.dumps(cls_r.evidence_refs), "cat": _iso(cls_r.classified_at),
                },
            )

    def insert_ocr(self, ocr: OcrExtractionResult) -> None:
        clean_txt, _ = redact_visual_text(ocr.extracted_text_redacted, redact_pii=True)
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO vis_ocr_results (ocr_id, capture_id, workspace_id, engine_name, engine_version, source_mode, "
                    "extracted_text_redacted, boxes_json, detected_language, confidence_score, truncated, redactions_applied, extracted_at) "
                    "VALUES (:oid, :cid, :ws, :en, :ev, :sm, :txt, :bx, :lang, :conf, :tr, :red, :eat)"
                ),
                {
                    "oid": ocr.ocr_id, "cid": ocr.capture_id, "ws": sanitize_workspace_id(ocr.workspace_id),
                    "en": ocr.engine_name, "ev": ocr.engine_version, "sm": ocr.source_mode,
                    "txt": clean_txt, "bx": json.dumps(ocr.boxes), "lang": ocr.detected_language,
                    "conf": float(ocr.confidence_score), "tr": 1 if ocr.truncated else 0,
                    "red": int(ocr.redactions_applied), "eat": _iso(ocr.extracted_at),
                },
            )

    def insert_brands(self, brands: List[BrandIndicatorResult]) -> None:
        if not brands:
            return
        with self.engine.begin() as conn:
            for b in brands:
                conn.execute(
                    text(
                        "INSERT INTO vis_brand_indicators (brand_id, capture_id, workspace_id, target_scope, brand_name, "
                        "product_family, indicator_kind, evidence_signals_json, competing_candidates_json, confidence_score, "
                        "verification_status, ownership_claimed, rule_version, detected_at) "
                        "VALUES (:bid, :cid, :ws, :ts, :bn, :pf, :ik, :es, :cc, :conf, :vs, 0, :rv, :dat)"
                    ),
                    {
                        "bid": b.brand_id, "cid": b.capture_id, "ws": sanitize_workspace_id(b.workspace_id),
                        "ts": b.target_scope, "bn": b.brand_name, "pf": b.product_family,
                        "ik": b.indicator_kind, "es": json.dumps(b.evidence_signals),
                        "cc": json.dumps(b.competing_candidates), "conf": float(b.confidence_score),
                        "vs": b.verification_status, "rv": b.rule_version, "dat": _iso(b.detected_at),
                    },
                )

    def insert_clusters(self, clusters: List[VisualSimilarityCluster]) -> None:
        if not clusters:
            return
        with self.engine.begin() as conn:
            for c in clusters:
                conn.execute(
                    text(
                        "INSERT INTO vis_similarity_clusters (cluster_id, workspace_id, target_scope, cluster_label, "
                        "similarity_level, threshold_used, member_capture_ids_json, member_hosts_json, feature_explanation, review_state, created_at) "
                        "VALUES (:clid, :ws, :ts, :lbl, :lvl, :thr, :mids, :mhosts, :expl, :rs, :cat)"
                    ),
                    {
                        "clid": c.cluster_id, "ws": sanitize_workspace_id(c.workspace_id),
                        "ts": c.target_scope, "lbl": c.cluster_label,
                        "lvl": c.similarity_level.value, "thr": float(c.threshold_used),
                        "mids": json.dumps(c.member_capture_ids), "mhosts": json.dumps(c.member_hosts),
                        "expl": c.feature_explanation, "rs": c.review_state, "cat": _iso(c.created_at),
                    },
                )

    def insert_comparison(self, cmp: VisualComparisonResult) -> None:
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO vis_comparisons (cmp_id, workspace_id, target_scope, baseline_capture_id, current_capture_id, "
                    "snapshot_baseline_id, snapshot_current_id, similarity_score, phash_distance, dhash_distance, histogram_similarity, "
                    "pixel_diff_ratio, change_classification, diff_rel_path, changed_regions_json, environment_diff_notes, "
                    "comparable, evidence_summary, compared_at) "
                    "VALUES (:cid, :ws, :ts, :bc, :cc, :sb, :sc, :ss, :pd, :dd, :hs, :pr, :chg, :drp, :creg, :en, :comp, :esum, :cat)"
                ),
                {
                    "cid": cmp.cmp_id, "ws": sanitize_workspace_id(cmp.workspace_id), "ts": cmp.target_scope,
                    "bc": cmp.baseline_capture_id, "cc": cmp.current_capture_id,
                    "sb": cmp.snapshot_baseline_id, "sc": cmp.snapshot_current_id,
                    "ss": float(cmp.similarity_score), "pd": int(cmp.phash_distance),
                    "dd": int(cmp.dhash_distance), "hs": float(cmp.histogram_similarity),
                    "pr": float(cmp.pixel_diff_ratio), "chg": cmp.change_classification.value,
                    "drp": cmp.diff_rel_path, "creg": json.dumps(cmp.changed_regions),
                    "en": cmp.environment_diff_notes, "comp": 1 if cmp.comparable else 0,
                    "esum": cmp.evidence_summary, "cat": _iso(cmp.compared_at),
                },
            )

    def insert_correlations_ai(self, items: List[VisualCorrelationOrAiRecord]) -> None:
        if not items:
            return
        with self.engine.begin() as conn:
            for it in items:
                clean_expl, _ = redact_visual_text(it.explanation, redact_pii=True)
                conn.execute(
                    text(
                        "INSERT INTO vis_correlations_ai (vc_id, workspace_id, target_scope, capture_id, record_kind, "
                        "entity_canonical_id, entity_type, relationship_type, evidence_kind, model_name, model_version, "
                        "prompt_version, ai_generated, confidence_score, explanation, reviewed_state, created_at) "
                        "VALUES (:vid, :ws, :ts, :cid, :rk, :ecid, :et, :rt, :ek, :mn, :mv, :pv, :aig, :conf, :expl, :rs, :cat)"
                    ),
                    {
                        "vid": it.vc_id, "ws": sanitize_workspace_id(it.workspace_id), "ts": it.target_scope,
                        "cid": it.capture_id, "rk": it.record_kind, "ecid": it.entity_canonical_id,
                        "et": it.entity_type, "rt": it.relationship_type, "ek": it.evidence_kind.value,
                        "mn": it.model_name, "mv": it.model_version, "pv": it.prompt_version,
                        "aig": 1 if it.ai_generated else 0, "conf": float(it.confidence_score),
                        "expl": clean_expl, "rs": it.reviewed_state, "cat": _iso(it.created_at),
                    },
                )

    def log_audit_or_job(self, *, workspace_id: str, target_scope: str, record_kind: str, status: str, actor: str = "system", job_id: Optional[str] = None, profile: Optional[str] = None, target_ref: Optional[str] = None, detail: str = "", counts: Optional[Dict[str, Any]] = None) -> None:
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO vis_audit_jobs (vaud_id, workspace_id, target_scope, record_kind, job_id, profile, "
                    "status, actor, target_ref, detail, counts_json, recorded_at) "
                    "VALUES (:vid, :ws, :ts, :rk, :jid, :prof, :st, :act, :tr, :det, :cnt, :rat)"
                ),
                {
                    "vid": new_uid("vaud"), "ws": sanitize_workspace_id(workspace_id), "ts": target_scope,
                    "rk": record_kind, "jid": job_id, "prof": profile, "st": status, "act": actor,
                    "tr": target_ref, "det": redact_visual_text(detail, redact_pii=True)[0][:500],
                    "cnt": json.dumps(counts or {}, default=str), "rat": _iso(utc_now()),
                },
            )

    def list_table(self, table_name: str, *, workspace_id: str = "default", capture_id: Optional[str] = None, limit: int = 250) -> List[Dict[str, Any]]:
        allowed = {
            "vis_artifacts", "vis_captures", "vis_fingerprints", "vis_classifications",
            "vis_ocr_results", "vis_brand_indicators", "vis_similarity_clusters",
            "vis_comparisons", "vis_correlations_ai", "vis_audit_jobs",
        }
        if table_name not in allowed:
            raise ValueError(f"Unsupported visual table '{table_name}'")
        ws = sanitize_workspace_id(workspace_id)
        q = f"SELECT * FROM {table_name} WHERE workspace_id=:ws"
        params: Dict[str, Any] = {"ws": ws, "lim": int(limit)}
        if capture_id and table_name in ("vis_fingerprints", "vis_classifications", "vis_ocr_results", "vis_brand_indicators", "vis_correlations_ai"):
            q += " AND capture_id=:cid"
            params["cid"] = capture_id
        q += " LIMIT :lim"
        with self.engine.connect() as conn:
            return [dict(r) for r in conn.execute(text(q), params).mappings().all()]
