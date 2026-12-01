"""
ReconX Stage 48 — Visual-to-Technical Correlation Engine (Stage 43/44/45/46/47 Integration).

Safeguards:
- Never treats repeated identical screenshots as independent evidence
- Never infers domain ownership or backend technology solely from frontend visual appearance
"""

from __future__ import annotations

from typing import List
from urllib.parse import urlparse

from sqlalchemy import text
from sqlalchemy.engine import Engine

from reconx.core.visual_intel.models import (
    BrandIndicatorResult,
    EvidenceKind,
    PageCategory,
    PageClassificationResult,
    VisualCaptureRecord,
    VisualCorrelationOrAiRecord,
)
from reconx.core.visual_intel.security import sanitize_workspace_id


class VisualCorrelationEngine:
    """Connects visual evidence cleanly with domains, apps, technologies, repos & Stage 43/44 entities."""

    @staticmethod
    def build_correlations(
        *,
        capture: VisualCaptureRecord,
        classification: PageClassificationResult,
        brands: List[BrandIndicatorResult],
        engine: Engine | None = None,
        workspace_id: str = "default",
        target_scope: str = "default",
    ) -> List[VisualCorrelationOrAiRecord]:
        ws = sanitize_workspace_id(workspace_id)
        corrs: List[VisualCorrelationOrAiRecord] = []
        seen: set[tuple[str, str]] = set()

        def _add(ecid: str, etype: str, rtype: str, ev: EvidenceKind, conf: float, expl: str) -> None:
            k = (ecid, rtype)
            if k in seen:
                return
            seen.add(k)
            corrs.append(
                VisualCorrelationOrAiRecord(
                    workspace_id=ws,
                    target_scope=target_scope,
                    capture_id=capture.capture_id,
                    record_kind="correlation",
                    entity_canonical_id=ecid,
                    entity_type=etype,
                    relationship_type=rtype,
                    evidence_kind=ev,
                    ai_generated=False,
                    confidence_score=conf,
                    explanation=expl,
                    reviewed_state="system_verified" if ev == EvidenceKind.DIRECTLY_OBSERVED else "unreviewed",
                )
            )

        host = (urlparse(capture.final_url or capture.url).hostname or "").lower()
        if host:
            _add(
                f"host:{host}",
                "hostname",
                "screenshot_captured_host",
                EvidenceKind.DIRECTLY_OBSERVED,
                0.92,
                f"Screenshot capture {capture.capture_id} directly observed on host {host}.",
            )
        if capture.canonical_page_id:
            _add(
                capture.canonical_page_id,
                "web_page",
                "screenshot_represents_page",
                EvidenceKind.DIRECTLY_OBSERVED,
                0.94,
                f"Capture linked to canonical page {capture.canonical_page_id}.",
            )
        if capture.application_id:
            _add(
                capture.application_id,
                "application",
                "page_belongs_to_application",
                EvidenceKind.DERIVED,
                0.85,
                f"Page visual evidence associated with application {capture.application_id}.",
            )
        if classification.primary_category != PageCategory.UNKNOWN:
            _add(
                f"category:{classification.primary_category.value}",
                "page_classification",
                "page_classified_as",
                EvidenceKind.DERIVED,
                classification.confidence_score,
                f"Classified as {classification.primary_category.value} via {', '.join(classification.rules_matched[:3])}.",
            )
        if classification.primary_category == PageCategory.API_DOCUMENTATION:
            _add(
                f"api_docs:{host or capture.url}",
                "api_documentation",
                "visible_api_docs_discovered",
                EvidenceKind.DERIVED,
                classification.confidence_score,
                f"Visible API documentation UI detected at {capture.url}.",
            )
        for br in brands:
            _add(
                f"brand:{br.brand_name.lower()}",
                "brand_indicator",
                "visual_contains_brand_indicator",
                EvidenceKind.INFERRED,
                br.confidence_score,
                f"Unverified product/brand indicator '{br.brand_name}' ({', '.join(br.evidence_signals[:3])}); ownership not claimed.",
            )

        # Optional cross-stage SQLite links (Stage 47 repo_records / Stage 43 dedup_records / Stage 38 tech)
        if engine is not None and host:
            try:
                with engine.connect() as conn:
                    tbls = {r[0] for r in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()}
                    if "repo_records" in tbls:
                        rows = conn.execute(
                            text("SELECT repo_id, canonical_url FROM repo_records WHERE workspace_id=:ws AND (target_scope=:ts OR LOWER(canonical_url) LIKE :pat) LIMIT 3"),
                            {"ws": ws, "ts": target_scope, "pat": f"%{host.split('.')[0]}%"},
                        ).fetchall()
                        for rid, curl in rows:
                            _add(
                                str(rid),
                                "repository",
                                "visual_correlated_repository",
                                EvidenceKind.INFERRED,
                                0.65,
                                f"Co-scoped Stage 47 repository {curl} in workspace '{ws}'.",
                            )
            except Exception:
                pass

        return corrs
