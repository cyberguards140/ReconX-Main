"""
ReconX Stage 41 — Cross-Stage Evidence Collector (`StageLifecycleIngestor`).

Safely ingests technology detections and hosting/asset associations from:
- Stage 38 (`tech_intel_service`: TechDetectionRecord, TechVersionRecord)
- Stage 39 (`infra_intel_service`: InfraClassificationRecord)
- Stage 37 (`app_communication`: AppCommSession frontend/backend associations)
- Stage 20 (`ServiceVersionObservation`)
- Explicit raw detection fixtures (CLI/API testing without live network calls)
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from reconx.core.infra_intel.service import infra_intel_service
from reconx.core.tech_intel.models import TechDetectionRecord, VersionPrecision
from reconx.core.tech_intel.service import tech_intel_service
from reconx.core.tech_lifecycle.catalogue import VendorProductCatalogue
from reconx.core.tech_lifecycle.models import (
    TechLifecycleCategory,
    TechLifecycleConfig,
    VersionObservationRecord,
)
from reconx.core.tech_lifecycle.version_engine import LifecycleVersionEngine
from reconx.core.versions.models import ServiceVersionObservation


_STAGE38_TO_STAGE41_CAT = {
    "web_server": TechLifecycleCategory.WEB_SERVER,
    "reverse_proxy": TechLifecycleCategory.REVERSE_PROXY,
    "frontend_framework": TechLifecycleCategory.FRONTEND_FRAMEWORK,
    "js_library": TechLifecycleCategory.JS_LIBRARY,
    "css_ui_framework": TechLifecycleCategory.CSS_UI_FRAMEWORK,
    "backend_framework": TechLifecycleCategory.BACKEND_FRAMEWORK,
    "cms_platform": TechLifecycleCategory.CMS_PLATFORM,
    "build_tool_bundler": TechLifecycleCategory.BUILD_SYSTEM_BUNDLER,
    "api_technology": TechLifecycleCategory.API_FRAMEWORK_GATEWAY,
    "auth_identity": TechLifecycleCategory.AUTH_IDENTITY,
    "database_storage": TechLifecycleCategory.DATABASE_STORAGE,
    "cdn_hosting_edge": TechLifecycleCategory.CDN_EDGE,
    "analytics_monitoring": TechLifecycleCategory.MONITORING_ANALYTICS,
    "language_runtime": TechLifecycleCategory.PROGRAMMING_LANGUAGE_RUNTIME,
}


def _category_allowed(cat: TechLifecycleCategory, cfg: TechLifecycleConfig) -> bool:
    if cfg.selected_categories:
        wanted = {c.strip().lower() for c in cfg.selected_categories.split(",") if c.strip()}
        if cat.value not in wanted:
            return False
    if cat in (TechLifecycleCategory.WEB_SERVER, TechLifecycleCategory.REVERSE_PROXY) and cfg.include_web_servers is False:
        return False
    if (
        cat
        in (
            TechLifecycleCategory.FRONTEND_FRAMEWORK,
            TechLifecycleCategory.JS_LIBRARY,
            TechLifecycleCategory.CSS_UI_FRAMEWORK,
            TechLifecycleCategory.BACKEND_FRAMEWORK,
            TechLifecycleCategory.PROGRAMMING_LANGUAGE_RUNTIME,
            TechLifecycleCategory.API_FRAMEWORK_GATEWAY,
        )
        and cfg.include_frameworks_runtimes is False
    ):
        return False
    if cat in (TechLifecycleCategory.CMS_PLATFORM, TechLifecycleCategory.DATABASE_STORAGE) and cfg.include_cms_databases is False:
        return False
    if cat in (TechLifecycleCategory.CDN_EDGE, TechLifecycleCategory.HOSTING_CLOUD) and cfg.include_edge_cloud is False:
        return False
    if (
        cat
        in (
            TechLifecycleCategory.BUILD_SYSTEM_BUNDLER,
            TechLifecycleCategory.PACKAGE_MANAGER,
            TechLifecycleCategory.AUTH_IDENTITY,
            TechLifecycleCategory.MONITORING_ANALYTICS,
            TechLifecycleCategory.SERVER_SIDE_PLATFORM,
            TechLifecycleCategory.OTHER_FINGERPRINTABLE,
        )
        and cfg.include_other_technologies is False
    ):
        return False
    return True


class StageLifecycleIngestor:
    """Ingests upstream Stage 20/37/38/39 detections & versions cleanly into normalized Stage 41 records."""

    def __init__(self, catalogue: VendorProductCatalogue) -> None:
        self.catalogue = catalogue

    def collect(
        self,
        *,
        target: str,
        session_id: str,
        config: TechLifecycleConfig,
        stage38_session_id: Optional[str] = None,
        stage39_session_id: Optional[str] = None,
        stage37_session_id: Optional[str] = None,
        stage20_observations: Optional[List[ServiceVersionObservation]] = None,
        raw_detections: Optional[List[Dict[str, Any]]] = None,
    ) -> List[VersionObservationRecord]:
        clean_t = target.strip().lower()
        out: List[VersionObservationRecord] = []

        # Build optional Stage 39 infra context map {domain -> provider_name}
        infra_by_app: Dict[str, str] = {}
        if config.ingest_stage39_infrastructure is not False:
            s39_sessions = []
            if stage39_session_id:
                s = infra_intel_service.get_session(stage39_session_id)
                if s:
                    s39_sessions.append(s)
            else:
                for s in list(getattr(infra_intel_service, "_sessions", {}).values()):
                    if clean_t in s.target.lower():
                        s39_sessions.append(s)
            for s in s39_sessions:
                for c in s.classifications:
                    if not c.is_false_positive:
                        infra_by_app.setdefault(c.domain.lower(), f"{c.provider_name} ({c.infra_role.value})")

        # Build optional Stage 37 frontend/backend map
        frontend_by_target: List[str] = []
        backend_by_target: List[str] = []
        if config.ingest_stage37_app_comm is not False and stage37_session_id:
            try:
                from reconx.core.app_communication.service import app_communication_service

                s37 = app_communication_service.get_session(stage37_session_id)
                if s37:
                    frontend_by_target = [getattr(a, "asset_url", "") for a in getattr(s37, "frontend_assets", [])[:20]]
                    backend_by_target = [getattr(b, "base_url", "") for b in getattr(s37, "backend_services", [])[:20]]
            except Exception:
                pass

        # 1. Stage 38 Tech Fingerprinting Detections
        if config.ingest_stage38_detections is not False:
            s38_sessions = []
            if stage38_session_id:
                s = tech_intel_service.get_session(stage38_session_id)
                if s:
                    s38_sessions.append(s)
            else:
                for s in list(getattr(tech_intel_service, "_sessions", {}).values()):
                    if clean_t in s.target.lower():
                        s38_sessions.append(s)
            for s38 in s38_sessions:
                for d in s38.detections:
                    if d.is_false_positive:
                        continue
                    if d.confidence < config.min_confidence_threshold:
                        continue
                    cat = _STAGE38_TO_STAGE41_CAT.get(d.category.value, TechLifecycleCategory.OTHER_FINGERPRINTABLE)
                    if not _category_allowed(cat, config):
                        continue
                    prod = self.catalogue.match_product(d.canonical_name)
                    ver_str = d.version_summary
                    src_prec = "explicit_disclosed" if any(vc.version_precision == VersionPrecision.EXPLICIT_DISCLOSED for vc in d.version_candidates) else "inferred"
                    detail = LifecycleVersionEngine.parse_version(
                        ver_str,
                        product_hint=prod.canonical_name if prod else d.canonical_name,
                        version_scheme_hint=prod.versioning_scheme if prod else None,
                        source_confidence_kind=src_prec,
                    )
                    out.append(
                        VersionObservationRecord(
                            session_id=session_id,
                            application=d.application,
                            raw_tech_name=d.canonical_name,
                            product_id=prod.product_id if prod else None,
                            canonical_name=prod.canonical_name if prod else d.canonical_name,
                            category=prod.category if prod else cat,
                            detail=detail,
                            tech_confidence=d.confidence,
                            source_stage="stage38",
                            source_location=d.evidence_records[0].source_location if d.evidence_records else d.application,
                            infra_context=infra_by_app.get(d.application.lower()),
                            frontend_asset=(d.asset_associations[0] if d.asset_associations else (frontend_by_target[0] if frontend_by_target else None)),
                            backend_service=(backend_by_target[0] if backend_by_target else None),
                        )
                    )

        # 2. Stage 20 ServiceVersionObservation records
        if config.ingest_stage20_versions is not False and stage20_observations:
            for sv in stage20_observations:
                if not sv.product:
                    continue
                if sv.confidence_score < config.min_confidence_threshold:
                    continue
                prod = self.catalogue.match_product(sv.product)
                cat = prod.category if prod else TechLifecycleCategory.SERVER_SIDE_PLATFORM
                if not _category_allowed(cat, config):
                    continue
                detail = LifecycleVersionEngine.parse_version(
                    sv.original_version,
                    product_hint=prod.canonical_name if prod else sv.product,
                    version_scheme_hint=prod.versioning_scheme if prod else None,
                    source_confidence_kind=sv.disclosure_state.value,
                )
                out.append(
                    VersionObservationRecord(
                        session_id=session_id,
                        application=f"{sv.target}:{sv.port}",
                        raw_tech_name=sv.product,
                        product_id=prod.product_id if prod else None,
                        canonical_name=prod.canonical_name if prod else sv.product,
                        category=cat,
                        detail=detail,
                        tech_confidence=sv.confidence_score,
                        source_stage="stage20",
                        source_location=f"{sv.canonical_ip}:{sv.port}/{sv.transport}",
                        infra_context=infra_by_app.get(sv.target.lower()),
                    )
                )

        # 3. Direct / CLI / API Raw Detection Fixtures
        for item in raw_detections or []:
            if not isinstance(item, dict):
                continue
            raw_name = str(item.get("technology") or item.get("product") or item.get("name") or "").strip()
            if not raw_name:
                continue
            conf = float(item.get("confidence", 0.85))
            if conf < config.min_confidence_threshold:
                continue
            prod = self.catalogue.match_product(raw_name)
            raw_cat = str(item.get("category") or "").strip().lower()
            try:
                cat = prod.category if prod else (TechLifecycleCategory(raw_cat) if raw_cat else TechLifecycleCategory.OTHER_FINGERPRINTABLE)
            except ValueError:
                cat = TechLifecycleCategory.OTHER_FINGERPRINTABLE
            if not _category_allowed(cat, config):
                continue
            raw_ver = item.get("version")
            detail = LifecycleVersionEngine.parse_version(
                str(raw_ver) if raw_ver is not None else None,
                product_hint=prod.canonical_name if prod else raw_name,
                version_scheme_hint=prod.versioning_scheme if prod else None,
                source_confidence_kind=str(item.get("version_source_kind") or "direct"),
            )
            app = str(item.get("application") or target)
            out.append(
                VersionObservationRecord(
                    session_id=session_id,
                    application=app,
                    raw_tech_name=raw_name,
                    product_id=prod.product_id if prod else None,
                    canonical_name=prod.canonical_name if prod else raw_name,
                    category=cat,
                    detail=detail,
                    tech_confidence=conf,
                    source_stage=str(item.get("source_stage") or "direct_input"),
                    source_location=item.get("source_location") or app,
                    infra_context=infra_by_app.get(app.lower()) or item.get("infra_context"),
                    frontend_asset=item.get("frontend_asset"),
                    backend_service=item.get("backend_service"),
                )
            )

        return out[: max(1, config.max_technologies)]
