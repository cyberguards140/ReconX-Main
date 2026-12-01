"""
ReconX Stage 38 — Passive Multi-Stage Technology Evidence Collector & Rule Evaluator.

Passively harvests and reuses Stage 24 (`technology_fingerprint_engine`, headers, cookies),
Stage 30 (HTML/pages/apps), Stage 31 (assets, `ThirdPartyLibraryIdentifier`, `CdnHostingCorrelator`),
Stage 32 (manifests, bundlers, frameworks), Stage 33 (JS imports & clients),
Stage 34–35 (API specs & styles), Stage 36 (parameter conventions), Stage 37 (app comm relations),
plus optional certificates/services/HTTPX metadata and local HTML/JS/CSS samples.
Zero active HTTP requests or untrusted code execution.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Optional, Tuple

from reconx.core.api_intelligence.service import api_intel_service
from reconx.core.api_parameters.service import api_param_service
from reconx.core.api_schema.service import api_schema_service
from reconx.core.app_communication.service import app_comm_service
from reconx.core.app_structure.service import application_structure_service
from reconx.core.assets.cdn import CdnHostingCorrelator
from reconx.core.assets.libraries import ThirdPartyLibraryIdentifier
from reconx.core.assets.service import asset_intelligence_service
from reconx.core.certificates.models import CertificateDossier
from reconx.core.http.fingerprint import technology_fingerprint_engine
from reconx.core.http.models import CookieMetadata, HttpResponseObservation
from reconx.core.js_discovery.service import js_discovery_service
from reconx.core.js_endpoints.service import js_endpoint_service
from reconx.core.services.models import ServiceObservation
from reconx.core.tech_intel.models import (
    RuleMatchingMethod,
    TechCategory,
    TechEvidenceRecord,
    TechEvidenceSource,
    TechIdentity,
    TechIntelConfig,
    TechScopeLevel,
    VersionMatchingPolicy,
    VersionPrecision,
)
from reconx.core.tech_intel.rules import TechRuleCatalogue, tech_rule_catalogue
from reconx.core.tech_intel.security import (
    hosts_match_boundary,
    normalize_tech_identity,
    normalize_version_string,
    parse_origin_parts,
    redact_excerpt,
    sanitize_header_pair,
    sanitize_source_location,
)


_META_TAG_RE = re.compile(
    r"<meta[^>]+name=[\"']?generator[\"']?[^>]+content=[\"']([^\"'>]{1,200})[\"']",
    re.IGNORECASE,
)
_HTML_ASSET_URL_RE = re.compile(
    r"<(?:script|link)\b[^>]*(?:src|href)=[\"']([^\"'>\s]{1,500})[\"']",
    re.IGNORECASE,
)


def _category_enabled(cat: TechCategory, cfg: TechIntelConfig) -> bool:
    mapping = {
        TechCategory.WEB_SERVER: cfg.enable_web_server_detection,
        TechCategory.REVERSE_PROXY: cfg.enable_web_server_detection,
        TechCategory.FRONTEND_FRAMEWORK: cfg.enable_frontend_framework_detection,
        TechCategory.JS_LIBRARY: cfg.enable_js_library_detection,
        TechCategory.CSS_UI_FRAMEWORK: cfg.enable_css_framework_detection,
        TechCategory.BACKEND_FRAMEWORK: cfg.enable_backend_framework_detection,
        TechCategory.CMS_PLATFORM: cfg.enable_cms_detection,
        TechCategory.BUILD_TOOL_BUNDLER: cfg.enable_build_tool_detection,
        TechCategory.API_TECHNOLOGY: cfg.enable_api_tech_detection,
        TechCategory.AUTH_IDENTITY: cfg.enable_auth_tech_detection,
        TechCategory.DATABASE_STORAGE: cfg.enable_database_signal_detection,
        TechCategory.CDN_HOSTING_EDGE: cfg.enable_cdn_hosting_correlation,
        TechCategory.ANALYTICS_MONITORING: cfg.enable_analytics_integration_detection,
        TechCategory.LANGUAGE_RUNTIME: cfg.enable_language_runtime_detection,
        TechCategory.UNKNOWN_UNCLASSIFIED: cfg.enable_unknown_retention,
    }
    val = mapping.get(cat, True)
    return val is not False


def _scope_for_category(cat: TechCategory, preferred: TechScopeLevel) -> TechScopeLevel:
    if cat in (TechCategory.ANALYTICS_MONITORING,) or (cat == TechCategory.AUTH_IDENTITY and preferred == TechScopeLevel.THIRD_PARTY_INTEGRATION):
        return TechScopeLevel.THIRD_PARTY_INTEGRATION
    if cat == TechCategory.CDN_HOSTING_EDGE:
        return TechScopeLevel.HOSTING_CDN
    if cat in (TechCategory.WEB_SERVER, TechCategory.REVERSE_PROXY):
        return TechScopeLevel.INFRASTRUCTURE_GLOBAL if preferred == TechScopeLevel.INFRASTRUCTURE_GLOBAL else TechScopeLevel.APPLICATION
    return preferred


RawHit = Tuple[TechIdentity, TechEvidenceRecord, TechScopeLevel, str, Optional[str], Optional[str], Optional[str], Optional[str]]


class StageTechnologyIngestor:
    """Passively collects technology signals across existing ReconX stages & rules."""

    def __init__(self, rule_catalogue: Optional[TechRuleCatalogue] = None) -> None:
        self.rules = rule_catalogue or tech_rule_catalogue

    def collect_all(
        self,
        *,
        target: str,
        config: TechIntelConfig,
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
        is_cancelled: Optional[Callable[[], bool]] = None,
    ) -> List[RawHit]:
        _cancelled = is_cancelled or (lambda: False)
        hits: List[RawHit] = []
        seed_origin, seed_host, _, _ = parse_origin_parts(target)
        wildcard = target.strip() in ("*", "all", "default", "inline", "local")
        max_bytes = max(1024, config.max_response_metadata_bytes)
        max_rules = max(10, config.max_rules_per_run)
        rules_evaluated = 0

        def emit(
            raw_name: str,
            fallback_cat: TechCategory,
            vendor_hint: str,
            *,
            rule_id: str,
            rule_ver: str,
            source_stage: str,
            evidence_source: TechEvidenceSource,
            matching_method: RuleMatchingMethod,
            source_location: str,
            matched_pattern: str,
            raw_excerpt: Optional[str] = None,
            extracted_version: Optional[str] = None,
            version_precision: VersionPrecision = VersionPrecision.UNKNOWN,
            weight: float = 0.75,
            spoofable: bool = False,
            scope_level: TechScopeLevel = TechScopeLevel.APPLICATION,
            app_origin: Optional[str] = None,
            page_url: Optional[str] = None,
            asset_url: Optional[str] = None,
            endpoint_path: Optional[str] = None,
        ) -> None:
            nonlocal rules_evaluated
            ident = normalize_tech_identity(
                raw_name,
                fallback_category=fallback_cat,
                vendor_hint=vendor_hint,
                enable_aliases=config.enable_alias_normalization is not False,
            )
            if not _category_enabled(ident.category, config):
                return
            if config.enable_unknown_retention is False and ident.category == TechCategory.UNKNOWN_UNCLASSIFIED:
                return
            if config.enable_page_level_detection is False and scope_level == TechScopeLevel.PAGE:
                scope_level = TechScopeLevel.APPLICATION
            if config.enable_asset_level_detection is False and scope_level == TechScopeLevel.ASSET:
                scope_level = TechScopeLevel.APPLICATION

            ver_val = normalize_version_string(extracted_version) if config.enable_version_extraction is not False else None
            ver_prec = version_precision if ver_val else VersionPrecision.UNKNOWN
            if config.version_matching_policy == VersionMatchingPolicy.STRICT_DISCLOSED_ONLY and ver_prec != VersionPrecision.EXPLICIT_DISCLOSED:
                ver_val = None
                ver_prec = VersionPrecision.UNKNOWN

            app_orig = app_origin or seed_origin or f"https://{seed_host}"
            final_scope = _scope_for_category(ident.category, scope_level)
            ev = TechEvidenceRecord(
                rule_id=rule_id,
                rule_version=rule_ver,
                source_stage=source_stage,
                evidence_source=evidence_source,
                matching_method=matching_method,
                source_location=sanitize_source_location(source_location) or app_orig,
                matched_pattern=redact_excerpt(matched_pattern, max_len=160),
                raw_excerpt_redacted=redact_excerpt(raw_excerpt, max_len=config.max_source_excerpt_length) if raw_excerpt else None,
                extracted_version=ver_val,
                version_precision=ver_prec,
                confidence_contribution=max(0.05, min(0.99, float(weight))),
                is_spoofable_signal=spoofable,
            )
            hits.append((ident, ev, final_scope, app_orig, page_url, asset_url, endpoint_path, ver_val))

        def _scan_headers_and_body(
            url_str: str,
            headers: Dict[str, Any],
            cookies: List[str],
            body: str,
            meta_gen: Optional[str],
            stage_label: str,
            default_scope: TechScopeLevel,
        ) -> None:
            nonlocal rules_evaluated
            orig, _, _, _ = parse_origin_parts(url_str, seed_host)
            bounded_body = (body or "")[:max_bytes]

            # 1. Stage 24 technology_fingerprint_engine reuse (only when raw HTTP observations aren't pre-populated)
            cookie_objs = [CookieMetadata(name=c.strip(), value="[REDACTED]") for c in cookies if c and c.strip()]
            s24_obs = technology_fingerprint_engine.fingerprint(
                {str(k): str(v) for k, v in (headers or {}).items()},
                cookie_objs,
                body_text=bounded_body,
            )
            for tobs in s24_obs:
                src_map = {
                    "HEADER": (TechEvidenceSource.HTTP_HEADER, RuleMatchingMethod.HEADER_REGEX, True),
                    "COOKIE": (TechEvidenceSource.HTTP_COOKIE_NAME, RuleMatchingMethod.COOKIE_NAME, False),
                    "META_TAG": (TechEvidenceSource.HTTP_META_TAG, RuleMatchingMethod.HTML_META_REGEX, False),
                    "BODY_PATTERN": (TechEvidenceSource.HTTP_BODY_HTML, RuleMatchingMethod.HTML_STRUCTURAL_REGEX, False),
                }
                esrc, rmethod, spf = src_map.get(tobs.evidence_source, (TechEvidenceSource.HTTP_RESPONSE_METADATA, RuleMatchingMethod.RESPONSE_METADATA_MATCH, False))
                vprec = VersionPrecision.EXPLICIT_DISCLOSED if tobs.version_hint else VersionPrecision.UNKNOWN
                emit(
                    tobs.technology_name,
                    TechCategory.UNKNOWN_UNCLASSIFIED,
                    "Independent",
                    rule_id=f"stage24.native.{tobs.evidence_source.lower()}",
                    rule_ver="1.0.0",
                    source_stage=stage_label,
                    evidence_source=esrc,
                    matching_method=rmethod,
                    source_location=url_str,
                    matched_pattern=tobs.matched_pattern,
                    extracted_version=tobs.version_hint,
                    version_precision=vprec,
                    weight=min(0.88, tobs.confidence * (config.header_evidence_weight if esrc == TechEvidenceSource.HTTP_HEADER else config.body_evidence_weight)),
                    spoofable=spf,
                    scope_level=default_scope,
                    app_origin=orig,
                    page_url=url_str if default_scope == TechScopeLevel.PAGE else None,
                )

            # 2. Structured Stage 38 Header Rules (indexed O(1) by lowercase header name)
            for raw_hk, raw_hv in (headers or {}).items():
                if rules_evaluated >= max_rules or _cancelled():
                    break
                hname, safe_hval = sanitize_header_pair(str(raw_hk), str(raw_hv))
                if safe_hval == "[REDACTED]":
                    continue
                for rule in self.rules.header_rules_for(hname):
                    if not rule.is_builtin and config.allow_user_rules is False:
                        continue
                    rules_evaluated += 1
                    pat = self.rules.get_compiled(rule.rule_id)
                    if not pat:
                        continue
                    m = pat.search(safe_hval)
                    if m:
                        ver = self.rules.extract_version(rule, safe_hval, m)
                        emit(
                            rule.technology_name,
                            rule.category,
                            rule.vendor,
                            rule_id=rule.rule_id,
                            rule_ver=rule.rule_version,
                            source_stage=stage_label,
                            evidence_source=rule.evidence_source,
                            matching_method=rule.matching_method,
                            source_location=url_str,
                            matched_pattern=f"{hname}: {m.group(0)[:120]}",
                            raw_excerpt=f"{hname}: {safe_hval}",
                            extracted_version=ver,
                            version_precision=VersionPrecision.EXPLICIT_DISCLOSED if ver else VersionPrecision.UNKNOWN,
                            weight=rule.confidence_weight * config.header_evidence_weight,
                            spoofable=rule.spoofable,
                            scope_level=default_scope,
                            app_origin=orig,
                        )

            # 3. Cookies (names ONLY, never values)
            for c_raw in cookies:
                c_name = c_raw.split("=", 1)[0].strip()
                if not c_name:
                    continue
                for rule in self.rules.method_rules(RuleMatchingMethod.COOKIE_NAME):
                    if not rule.is_builtin and config.allow_user_rules is False:
                        continue
                    rules_evaluated += 1
                    pat = self.rules.get_compiled(rule.rule_id)
                    if pat and pat.search(c_name):
                        emit(
                            rule.technology_name,
                            rule.category,
                            rule.vendor,
                            rule_id=rule.rule_id,
                            rule_ver=rule.rule_version,
                            source_stage=stage_label,
                            evidence_source=TechEvidenceSource.HTTP_COOKIE_NAME,
                            matching_method=RuleMatchingMethod.COOKIE_NAME,
                            source_location=url_str,
                            matched_pattern=f"cookie:{c_name}",
                            weight=rule.confidence_weight,
                            scope_level=default_scope,
                            app_origin=orig,
                        )

            # 4. Meta generator tags & HTML structural signatures
            gens = [meta_gen] if meta_gen else []
            if bounded_body:
                for gm in _META_TAG_RE.finditer(bounded_body[:65536]):
                    gens.append(gm.group(1))
            for gval in gens:
                if not gval:
                    continue
                for rule in self.rules.method_rules(RuleMatchingMethod.HTML_META_REGEX):
                    if not rule.is_builtin and config.allow_user_rules is False:
                        continue
                    rules_evaluated += 1
                    pat = self.rules.get_compiled(rule.rule_id)
                    if pat:
                        m = pat.search(gval)
                        if m:
                            ver = self.rules.extract_version(rule, gval, m)
                            emit(
                                rule.technology_name,
                                rule.category,
                                rule.vendor,
                                rule_id=rule.rule_id,
                                rule_ver=rule.rule_version,
                                source_stage=stage_label,
                                evidence_source=TechEvidenceSource.HTTP_META_TAG,
                                matching_method=RuleMatchingMethod.HTML_META_REGEX,
                                source_location=url_str,
                                matched_pattern=f"meta[generator]: {m.group(0)[:100]}",
                                raw_excerpt=gval,
                                extracted_version=ver,
                                version_precision=VersionPrecision.EXPLICIT_DISCLOSED if ver else VersionPrecision.UNKNOWN,
                                weight=rule.confidence_weight,
                                scope_level=TechScopeLevel.PAGE,
                                app_origin=orig,
                                page_url=url_str,
                            )

            if bounded_body:
                for method in (RuleMatchingMethod.HTML_STRUCTURAL_REGEX, RuleMatchingMethod.RESPONSE_METADATA_MATCH):
                    for rule in self.rules.method_rules(method):
                        if rules_evaluated >= max_rules or _cancelled():
                            break
                        if not rule.is_builtin and config.allow_user_rules is False:
                            continue
                        rules_evaluated += 1
                        pat = self.rules.get_compiled(rule.rule_id)
                        if pat:
                            m = pat.search(bounded_body)
                            if m:
                                ver = self.rules.extract_version(rule, m.group(0), m)
                                emit(
                                    rule.technology_name,
                                    rule.category,
                                    rule.vendor,
                                    rule_id=rule.rule_id,
                                    rule_ver=rule.rule_version,
                                    source_stage=stage_label,
                                    evidence_source=rule.evidence_source,
                                    matching_method=method,
                                    source_location=url_str,
                                    matched_pattern=m.group(0)[:120],
                                    raw_excerpt=m.group(0)[:config.max_source_excerpt_length],
                                    extracted_version=ver,
                                    version_precision=VersionPrecision.EXPLICIT_DISCLOSED if ver else VersionPrecision.UNKNOWN,
                                    weight=rule.confidence_weight * config.body_evidence_weight,
                                    scope_level=TechScopeLevel.PAGE if default_scope == TechScopeLevel.PAGE else TechScopeLevel.APPLICATION,
                                    app_origin=orig,
                                    page_url=url_str if default_scope == TechScopeLevel.PAGE else None,
                                )

                # Evaluate asset path signatures on embedded <script src> and <link href> URLs
                for idx_ref, am in enumerate(_HTML_ASSET_URL_RE.finditer(bounded_body[:131072])):
                    if idx_ref >= 64 or rules_evaluated >= max_rules or _cancelled():
                        break
                    ref_url = am.group(1).strip()
                    ref_orig = parse_origin_parts(ref_url, seed_host)[0] if "://" in ref_url else orig
                    for rule in self.rules.method_rules(RuleMatchingMethod.ASSET_PATH_REGEX):
                        if not rule.is_builtin and config.allow_user_rules is False:
                            continue
                        rules_evaluated += 1
                        pat = self.rules.get_compiled(rule.rule_id)
                        if pat:
                            rm = pat.search(ref_url)
                            if rm:
                                rver = self.rules.extract_version(rule, ref_url, rm)
                                rprec = VersionPrecision.PARTIALLY_IDENTIFIED if rver else VersionPrecision.UNKNOWN
                                emit(
                                    rule.technology_name,
                                    rule.category,
                                    rule.vendor,
                                    rule_id=rule.rule_id,
                                    rule_ver=rule.rule_version,
                                    source_stage=stage_label,
                                    evidence_source=rule.evidence_source,
                                    matching_method=RuleMatchingMethod.ASSET_PATH_REGEX,
                                    source_location=url_str,
                                    matched_pattern=rm.group(0)[:120],
                                    raw_excerpt=ref_url[: config.max_source_excerpt_length],
                                    extracted_version=rver,
                                    version_precision=rprec,
                                    weight=rule.confidence_weight * config.asset_evidence_weight,
                                    scope_level=TechScopeLevel.ASSET,
                                    app_origin=ref_orig,
                                    asset_url=ref_url,
                                )

        def _scan_asset_text(asset_url: str, content_text: str, stage_label: str, *, is_css: bool = False) -> None:
            nonlocal rules_evaluated
            orig, _, _, _ = parse_origin_parts(asset_url, seed_host)
            bounded = (content_text or "")[:max_bytes]

            # 1. Reuse Stage 31 ThirdPartyLibraryIdentifier cleanly!
            lib_hits = ThirdPartyLibraryIdentifier.identify_libraries(
                asset_id="stage38",
                asset_url=asset_url,
                content_text=bounded,
            )
            for lh in lib_hits:
                is_banner = any("banner comment" in e.lower() for e in lh.evidence)
                vprec = VersionPrecision.EXPLICIT_DISCLOSED if (lh.version and is_banner) else (VersionPrecision.PARTIALLY_IDENTIFIED if lh.version else VersionPrecision.UNKNOWN)
                emit(
                    lh.name,
                    TechCategory.UNKNOWN_UNCLASSIFIED,
                    "Independent",
                    rule_id=f"stage31.lib.{lh.name.lower().replace(' ', '_')}",
                    rule_ver=lh.rule_version,
                    source_stage=stage_label,
                    evidence_source=TechEvidenceSource.JS_BANNER if is_banner else TechEvidenceSource.JS_ASSET,
                    matching_method=RuleMatchingMethod.JS_BANNER_REGEX if is_banner else RuleMatchingMethod.JS_GLOBAL_REGEX,
                    source_location=asset_url,
                    matched_pattern="; ".join(lh.evidence)[:140],
                    extracted_version=lh.version,
                    version_precision=vprec,
                    weight=lh.confidence * config.asset_evidence_weight,
                    scope_level=TechScopeLevel.ASSET,
                    app_origin=orig,
                    asset_url=asset_url,
                )

            # 2. Conservative Stage 31 CDN correlation on asset URL hostname
            cdn_rel = CdnHostingCorrelator.correlate_hosting("s38", asset_url, seed_host)
            if cdn_rel.cdn_provider:
                emit(
                    cdn_rel.cdn_provider,
                    TechCategory.CDN_HOSTING_EDGE,
                    cdn_rel.cdn_provider,
                    rule_id="stage31.cdn.hostname",
                    rule_ver="1.0.0",
                    source_stage=stage_label,
                    evidence_source=TechEvidenceSource.DNS_HOSTING_METADATA,
                    matching_method=RuleMatchingMethod.DNS_HOSTING_MATCH,
                    source_location=asset_url,
                    matched_pattern="; ".join(cdn_rel.evidence)[:140],
                    weight=0.86,
                    scope_level=TechScopeLevel.HOSTING_CDN,
                    app_origin=orig,
                    asset_url=asset_url,
                )

            # 3. Structured Stage 38 JS/CSS/Bundler/Asset rules
            methods = (
                (RuleMatchingMethod.CSS_PATTERN_REGEX, RuleMatchingMethod.ASSET_PATH_REGEX)
                if is_css
                else (
                    RuleMatchingMethod.JS_BANNER_REGEX,
                    RuleMatchingMethod.JS_GLOBAL_REGEX,
                    RuleMatchingMethod.JS_MODULE_REGEX,
                    RuleMatchingMethod.BUNDLE_CHUNK_REGEX,
                    RuleMatchingMethod.CSS_PATTERN_REGEX,
                    RuleMatchingMethod.ASSET_PATH_REGEX,
                )
            )
            for method in methods:
                for rule in self.rules.method_rules(method):
                    if rules_evaluated >= max_rules or _cancelled():
                        break
                    if not rule.is_builtin and config.allow_user_rules is False:
                        continue
                    rules_evaluated += 1
                    pat = self.rules.get_compiled(rule.rule_id)
                    if not pat:
                        continue
                    target_str = asset_url if method == RuleMatchingMethod.ASSET_PATH_REGEX else bounded
                    m = pat.search(target_str)
                    if m:
                        ver = self.rules.extract_version(rule, target_str if method == RuleMatchingMethod.ASSET_PATH_REGEX else m.group(0), m)
                        if ver:
                            vprec = VersionPrecision.EXPLICIT_DISCLOSED if method == RuleMatchingMethod.JS_BANNER_REGEX else (
                                VersionPrecision.PARTIALLY_IDENTIFIED if method == RuleMatchingMethod.ASSET_PATH_REGEX else VersionPrecision.STRONGLY_INFERRED
                            )
                        else:
                            vprec = VersionPrecision.UNKNOWN
                        emit(
                            rule.technology_name,
                            rule.category,
                            rule.vendor,
                            rule_id=rule.rule_id,
                            rule_ver=rule.rule_version,
                            source_stage=stage_label,
                            evidence_source=rule.evidence_source,
                            matching_method=method,
                            source_location=asset_url,
                            matched_pattern=m.group(0)[:120],
                            raw_excerpt=m.group(0)[:config.max_source_excerpt_length],
                            extracted_version=ver,
                            version_precision=vprec,
                            weight=rule.confidence_weight * config.asset_evidence_weight,
                            scope_level=TechScopeLevel.ASSET,
                            app_origin=orig,
                            asset_url=asset_url,
                        )

        # === SOURCE 1: Stage 24 HttpResponseObservation ===
        for obs in (http_observations or []):
            if _cancelled():
                break
            url_s = obs.final_url or obs.requested_url
            orig, ohost, _, _ = parse_origin_parts(url_s, seed_host)
            if not wildcard and not hosts_match_boundary(ohost, seed_host):
                continue
            hdrs = dict(obs.headers or {})
            for ho in obs.header_observations:
                hdrs.setdefault(ho.original_name or ho.name, ho.value)
            cookie_names = [c.name for c in obs.cookies]
            # Already computed Stage 24 observations
            for tobs in obs.technologies:
                emit(
                    tobs.technology_name,
                    TechCategory.UNKNOWN_UNCLASSIFIED,
                    "Independent",
                    rule_id=f"stage24.obs.{tobs.evidence_source.lower()}",
                    rule_ver="1.0.0",
                    source_stage="stage24",
                    evidence_source=TechEvidenceSource.HTTP_HEADER if tobs.evidence_source == "HEADER" else TechEvidenceSource.HTTP_RESPONSE_METADATA,
                    matching_method=RuleMatchingMethod.HEADER_REGEX if tobs.evidence_source == "HEADER" else RuleMatchingMethod.RESPONSE_METADATA_MATCH,
                    source_location=url_s,
                    matched_pattern=tobs.matched_pattern,
                    extracted_version=tobs.version_hint,
                    version_precision=VersionPrecision.EXPLICIT_DISCLOSED if tobs.version_hint else VersionPrecision.UNKNOWN,
                    weight=tobs.confidence,
                    spoofable=(tobs.evidence_source == "HEADER"),
                    scope_level=TechScopeLevel.APPLICATION,
                    app_origin=orig,
                )
            _scan_headers_and_body(url_s, hdrs, cookie_names, "", None, "stage24", TechScopeLevel.APPLICATION)

        # Manual / raw HTTP responses
        for rr in (raw_http_responses or [])[: config.max_assets_processed]:
            if _cancelled():
                break
            _scan_headers_and_body(
                str(rr.get("url") or seed_origin or target),
                dict(rr.get("headers") or {}),
                list(rr.get("cookies") or []),
                str(rr.get("body") or ""),
                rr.get("meta_generator"),
                str(rr.get("stage") or "manual_http"),
                TechScopeLevel.PAGE,
            )

        # Manual / HTML pages
        for p_url, p_html in (raw_html_pages or [])[: config.max_assets_processed]:
            if _cancelled():
                break
            _scan_headers_and_body(p_url, {}, [], p_html, None, "manual_html", TechScopeLevel.PAGE)

        # === SOURCE 2: Stage 30 Application Structure ===
        s30_snaps = [application_structure_service.get_snapshot(stage30_snapshot_id)] if stage30_snapshot_id else application_structure_service.list_snapshots()
        for snap in [s for s in s30_snaps if s]:
            _, shost, _, _ = parse_origin_parts(snap.target)
            if not wildcard and not hosts_match_boundary(shost, seed_host):
                continue
            for page in application_structure_service.get_pages(snap.snapshot_id)[: config.max_assets_processed]:
                _scan_headers_and_body(
                    page.normalized_url,
                    {},
                    [],
                    " ".join(page.technologies_hinted + page.referenced_resources),
                    None,
                    "stage30",
                    TechScopeLevel.PAGE,
                )

        # === SOURCE 3: Stage 31 Static Assets ===
        s31_list = [asset_intelligence_service._sessions.get(stage31_session_id)] if stage31_session_id else list(asset_intelligence_service._sessions.values())
        for s31 in [s for s in s31_list if s]:
            _, shost, _, _ = parse_origin_parts(s31.target)
            if not wildcard and not hosts_match_boundary(shost, seed_host):
                continue
            for lib in s31.libraries[: config.max_assets_processed]:
                emit(
                    lib.name,
                    TechCategory.UNKNOWN_UNCLASSIFIED,
                    "Independent",
                    rule_id="stage31.library_id",
                    rule_ver=lib.rule_version,
                    source_stage="stage31",
                    evidence_source=TechEvidenceSource.JS_ASSET,
                    matching_method=RuleMatchingMethod.STAGE_SIGNAL_MAP,
                    source_location=s31.target,
                    matched_pattern="; ".join(lib.evidence)[:140],
                    extracted_version=lib.version,
                    version_precision=VersionPrecision.STRONGLY_INFERRED if lib.version else VersionPrecision.UNKNOWN,
                    weight=lib.confidence,
                    scope_level=TechScopeLevel.ASSET,
                    app_origin=parse_origin_parts(s31.target, seed_host)[0],
                )
            for asset in s31.assets[: config.max_assets_processed]:
                _scan_asset_text(asset.normalized_url, "", "stage31", is_css=(asset.category.value == "css"))

        # === SOURCE 4: Stage 32 JS Discovery & Build Manifests ===
        s32_list = [js_discovery_service.get_session(stage32_session_id)] if stage32_session_id else list(js_discovery_service._sessions.values())
        for s32 in [s for s in s32_list if s]:
            _, shost, _, _ = parse_origin_parts(s32.target)
            if not wildcard and not hosts_match_boundary(shost, seed_host):
                continue
            for item in s32.items[: config.max_assets_processed]:
                orig, _, _, _ = parse_origin_parts(item.origin or s32.target, seed_host)
                if item.framework and item.framework != "unknown":
                    emit(
                        item.framework,
                        TechCategory.FRONTEND_FRAMEWORK,
                        "Independent",
                        rule_id="stage32.js_framework",
                        rule_ver="1.0.0",
                        source_stage="stage32",
                        evidence_source=TechEvidenceSource.JS_ASSET,
                        matching_method=RuleMatchingMethod.STAGE_SIGNAL_MAP,
                        source_location=item.normalized_url,
                        matched_pattern=f"stage32 framework={item.framework}",
                        weight=item.confidence * 0.90,
                        scope_level=TechScopeLevel.ASSET,
                        app_origin=orig,
                        asset_url=item.normalized_url,
                    )
                if item.build_tool and item.build_tool.value != "unknown":
                    emit(
                        item.build_tool.value,
                        TechCategory.BUILD_TOOL_BUNDLER,
                        "Independent",
                        rule_id="stage32.build_tool",
                        rule_ver="1.0.0",
                        source_stage="stage32",
                        evidence_source=TechEvidenceSource.BUILD_MANIFEST,
                        matching_method=RuleMatchingMethod.STAGE_SIGNAL_MAP,
                        source_location=item.normalized_url,
                        matched_pattern=f"build_tool={item.build_tool.value}",
                        weight=0.90,
                        scope_level=TechScopeLevel.ASSET,
                        app_origin=orig,
                        asset_url=item.normalized_url,
                    )
                if item.cdn_provider:
                    emit(
                        item.cdn_provider,
                        TechCategory.CDN_HOSTING_EDGE,
                        item.cdn_provider,
                        rule_id="stage32.cdn_provider",
                        rule_ver="1.0.0",
                        source_stage="stage32",
                        evidence_source=TechEvidenceSource.DNS_HOSTING_METADATA,
                        matching_method=RuleMatchingMethod.DNS_HOSTING_MATCH,
                        source_location=item.normalized_url,
                        matched_pattern=f"cdn={item.cdn_provider}",
                        weight=0.86,
                        scope_level=TechScopeLevel.HOSTING_CDN,
                        app_origin=orig,
                        asset_url=item.normalized_url,
                    )
                if item.has_source_map and item.source_map_url:
                    _scan_asset_text(item.source_map_url, item.source_map_url, "stage32")
            for man in s32.manifests[:200]:
                if man.manifest_type.value != "unknown":
                    emit(
                        man.manifest_type.value,
                        TechCategory.BUILD_TOOL_BUNDLER,
                        "Independent",
                        rule_id="stage32.manifest_type",
                        rule_ver="1.0.0",
                        source_stage="stage32",
                        evidence_source=TechEvidenceSource.BUILD_MANIFEST,
                        matching_method=RuleMatchingMethod.STAGE_SIGNAL_MAP,
                        source_location=man.manifest_url,
                        matched_pattern=f"manifest={man.manifest_type.value}",
                        weight=0.93,
                        scope_level=TechScopeLevel.ASSET,
                        app_origin=parse_origin_parts(man.manifest_url, seed_host)[0],
                        asset_url=man.manifest_url,
                    )

        # === SOURCE 5: Stage 33 JS Endpoint & Client References ===
        s33_list = [js_endpoint_service.get_session(stage33_session_id)] if stage33_session_id else list(js_endpoint_service._sessions.values())
        for s33 in [s for s in s33_list if s]:
            _, shost, _, _ = parse_origin_parts(s33.target)
            if not wildcard and not hosts_match_boundary(shost, seed_host):
                continue
            for gql in s33.graphql_refs[:200]:
                emit(
                    "GraphQL",
                    TechCategory.API_TECHNOLOGY,
                    "GraphQL Foundation",
                    rule_id="stage33.graphql",
                    rule_ver="1.0.0",
                    source_stage="stage33",
                    evidence_source=TechEvidenceSource.API_ENDPOINT_PATTERN,
                    matching_method=RuleMatchingMethod.STAGE_SIGNAL_MAP,
                    source_location=gql.source_script_url,
                    matched_pattern=f"graphql op={gql.operation_type.value}",
                    weight=0.90,
                    scope_level=TechScopeLevel.API_ENDPOINT,
                    app_origin=parse_origin_parts(s33.target, seed_host)[0],
                    asset_url=gql.source_script_url,
                    endpoint_path=gql.endpoint_url,
                )
            for ws in s33.websocket_refs[:200]:
                emit(
                    "WebSocket",
                    TechCategory.API_TECHNOLOGY,
                    "IETF",
                    rule_id="stage33.websocket",
                    rule_ver="1.0.0",
                    source_stage="stage33",
                    evidence_source=TechEvidenceSource.API_ENDPOINT_PATTERN,
                    matching_method=RuleMatchingMethod.STAGE_SIGNAL_MAP,
                    source_location=ws.source_script_url,
                    matched_pattern=f"ws url={ws.url}",
                    weight=0.90,
                    scope_level=TechScopeLevel.API_ENDPOINT,
                    app_origin=parse_origin_parts(s33.target, seed_host)[0],
                    asset_url=ws.source_script_url,
                    endpoint_path=ws.url,
                )

        # Manual JS & CSS assets
        for a_url, a_js in (raw_js_assets or [])[: config.max_assets_processed]:
            if _cancelled():
                break
            _scan_asset_text(a_url, a_js, "manual_js", is_css=False)
        for c_url, c_css in (raw_css_assets or [])[: config.max_assets_processed]:
            if _cancelled():
                break
            _scan_asset_text(c_url, c_css, "manual_css", is_css=True)

        # === SOURCE 6: Stages 34–35 API Intelligence & OpenAPI Specs ===
        s35_list = [api_schema_service.get_session(stage35_session_id)] if stage35_session_id else [
            api_schema_service.get_session(sm["session_id"]) for sm in api_schema_service.list_sessions(limit=25)
        ]
        for s35 in [s for s in s35_list if s]:
            _, shost, _, _ = parse_origin_parts(s35.target)
            if not wildcard and not hosts_match_boundary(shost, seed_host):
                continue
            orig35 = parse_origin_parts(s35.target, seed_host)[0]
            for doc in s35.specs:
                doc_loc = doc.canonical_url or doc.source_location or s35.target
                emit(
                    "OpenAPI / Swagger UI",
                    TechCategory.API_TECHNOLOGY,
                    "OpenAPI Initiative",
                    rule_id="stage35.openapi_spec",
                    rule_ver="1.0.0",
                    source_stage="stage35",
                    evidence_source=TechEvidenceSource.OPENAPI_SPECIFICATION,
                    matching_method=RuleMatchingMethod.SPEC_METADATA_MATCH,
                    source_location=doc_loc,
                    matched_pattern=f"spec format={doc.detected_format.value}",
                    extracted_version=doc.declared_version,
                    version_precision=VersionPrecision.EXPLICIT_DISCLOSED if doc.declared_version else VersionPrecision.UNKNOWN,
                    weight=0.94,
                    scope_level=TechScopeLevel.API_ENDPOINT,
                    app_origin=orig35,
                )
                if doc.title and "fastapi" in doc.title.lower():
                    emit(
                        "FastAPI",
                        TechCategory.BACKEND_FRAMEWORK,
                        "Tiangolo",
                        rule_id="stage35.fastapi_title",
                        rule_ver="1.0.0",
                        source_stage="stage35",
                        evidence_source=TechEvidenceSource.OPENAPI_SPECIFICATION,
                        matching_method=RuleMatchingMethod.SPEC_METADATA_MATCH,
                        source_location=doc_loc,
                        matched_pattern=f"title={doc.title}",
                        weight=0.78,
                        scope_level=TechScopeLevel.API_ENDPOINT,
                        app_origin=orig35,
                    )
                for sec in doc.security_schemes:
                    stype = sec.scheme_type.lower()
                    if stype == "oauth2":
                        emit("OAuth 2.0", TechCategory.AUTH_IDENTITY, "IETF", rule_id="stage35.sec.oauth2", rule_ver="1.0.0", source_stage="stage35", evidence_source=TechEvidenceSource.OPENAPI_SPECIFICATION, matching_method=RuleMatchingMethod.SPEC_METADATA_MATCH, source_location=s35.target, matched_pattern=f"securityScheme={sec.scheme_name} (oauth2)", weight=0.92, scope_level=TechScopeLevel.API_ENDPOINT, app_origin=orig35)
                    elif stype == "openidconnect":
                        emit("OpenID Connect", TechCategory.AUTH_IDENTITY, "OpenID Foundation", rule_id="stage35.sec.oidc", rule_ver="1.0.0", source_stage="stage35", evidence_source=TechEvidenceSource.OPENAPI_SPECIFICATION, matching_method=RuleMatchingMethod.SPEC_METADATA_MATCH, source_location=s35.target, matched_pattern=f"securityScheme={sec.scheme_name} (openIdConnect)", weight=0.94, scope_level=TechScopeLevel.API_ENDPOINT, app_origin=orig35)

        s34_list = [api_intel_service.get_session(stage34_session_id)] if stage34_session_id else [
            api_intel_service.get_session(sm["session_id"]) for sm in api_intel_service.list_sessions()[:25]
        ]
        for s34 in [s for s in s34_list if s]:
            _, shost, _, _ = parse_origin_parts(s34.target)
            if not wildcard and not hosts_match_boundary(shost, seed_host):
                continue
            for ep in s34.endpoints[:300]:
                if ep.style.value == "graphql":
                    emit("GraphQL", TechCategory.API_TECHNOLOGY, "GraphQL Foundation", rule_id="stage34.graphql", rule_ver="1.0.0", source_stage="stage34", evidence_source=TechEvidenceSource.API_ENDPOINT_PATTERN, matching_method=RuleMatchingMethod.STAGE_SIGNAL_MAP, source_location=ep.canonical_url, matched_pattern=f"endpoint style=graphql", weight=0.88, scope_level=TechScopeLevel.API_ENDPOINT, app_origin=parse_origin_parts(ep.base_url, seed_host)[0], endpoint_path=ep.canonical_path)
                elif ep.style.value in ("grpc", "grpc_web"):
                    emit("gRPC", TechCategory.API_TECHNOLOGY, "CNCF", rule_id="stage34.grpc", rule_ver="1.0.0", source_stage="stage34", evidence_source=TechEvidenceSource.API_ENDPOINT_PATTERN, matching_method=RuleMatchingMethod.STAGE_SIGNAL_MAP, source_location=ep.canonical_url, matched_pattern=f"endpoint style={ep.style.value}", weight=0.88, scope_level=TechScopeLevel.API_ENDPOINT, app_origin=parse_origin_parts(ep.base_url, seed_host)[0], endpoint_path=ep.canonical_path)

        # === SOURCE 7: Stage 37 Application Communication Relationships ===
        s37_list = [app_comm_service.get_session(stage37_session_id)] if stage37_session_id else [
            app_comm_service.get_session(sm["session_id"]) for sm in app_comm_service.list_sessions(limit=25)
        ]
        for s37 in [s for s in s37_list if s]:
            _, shost, _, _ = parse_origin_parts(s37.target)
            if not wildcard and not hosts_match_boundary(shost, seed_host):
                continue
            for cli in s37.clients[:200]:
                if cli.library and cli.library not in ("unknown", "config_constant", "custom_client"):
                    emit(
                        cli.library,
                        TechCategory.JS_LIBRARY,
                        "Independent",
                        rule_id="stage37.client_lib",
                        rule_ver="1.0.0",
                        source_stage="stage37",
                        evidence_source=TechEvidenceSource.APP_COMMUNICATION_RELATION,
                        matching_method=RuleMatchingMethod.STAGE_SIGNAL_MAP,
                        source_location=cli.source_location,
                        matched_pattern=f"frontend_client={cli.library}",
                        weight=0.85,
                        scope_level=TechScopeLevel.ASSET,
                        app_origin=parse_origin_parts(s37.target, seed_host)[0],
                        asset_url=cli.source_location,
                    )
            for rel in s37.relationships[:400]:
                if rel.protocol.value in ("websocket", "secure_websocket"):
                    emit("WebSocket", TechCategory.API_TECHNOLOGY, "IETF", rule_id="stage37.rel.ws", rule_ver="1.0.0", source_stage="stage37", evidence_source=TechEvidenceSource.APP_COMMUNICATION_RELATION, matching_method=RuleMatchingMethod.STAGE_SIGNAL_MAP, source_location=rel.endpoint_url, matched_pattern=f"protocol={rel.protocol.value}", weight=0.88, scope_level=TechScopeLevel.API_ENDPOINT, app_origin=parse_origin_parts(s37.target, seed_host)[0], endpoint_path=rel.endpoint_path)
                elif rel.protocol.value == "server_sent_events":
                    emit("Server-Sent Events", TechCategory.API_TECHNOLOGY, "WHATWG", rule_id="stage37.rel.sse", rule_ver="1.0.0", source_stage="stage37", evidence_source=TechEvidenceSource.APP_COMMUNICATION_RELATION, matching_method=RuleMatchingMethod.STAGE_SIGNAL_MAP, source_location=rel.endpoint_url, matched_pattern="protocol=server_sent_events", weight=0.88, scope_level=TechScopeLevel.API_ENDPOINT, app_origin=parse_origin_parts(s37.target, seed_host)[0], endpoint_path=rel.endpoint_path)

        # === SOURCE 8: Stage 17 Certs, Stage 19 Services & Optional HTTPX Adapter Outputs ===
        for cert_dos in (certificate_dossiers or []):
            cert_recs = ([cert_dos.active_certificate] if getattr(cert_dos, "active_certificate", None) else []) + list(
                getattr(cert_dos, "certificate_chain", []) or []
            )
            for rec in cert_recs[:50]:
                issuer = getattr(rec, "issuer_org", None) or getattr(rec, "issuer_cn", None)
                if issuer:
                    emit(
                        issuer,
                        TechCategory.UNKNOWN_UNCLASSIFIED,
                        issuer,
                        rule_id="stage17.cert_issuer",
                        rule_ver="1.0.0",
                        source_stage="stage17",
                        evidence_source=TechEvidenceSource.TLS_CERTIFICATE_METADATA,
                        matching_method=RuleMatchingMethod.TLS_CERT_MATCH,
                        source_location=cert_dos.target,
                        matched_pattern=f"TLS issuer={issuer}",
                        weight=0.60,
                        scope_level=TechScopeLevel.INFRASTRUCTURE_GLOBAL,
                        app_origin=parse_origin_parts(cert_dos.target, seed_host)[0],
                    )

        for sobs in (service_observations or []):
            prod = sobs.product or sobs.banner
            ver_hint = getattr(sobs, "version_hint", None)
            if prod:
                ident_cand = normalize_tech_identity(sobs.product or "", TechCategory.UNKNOWN_UNCLASSIFIED, sobs.vendor or "Independent")
                if ident_cand.is_builtin or config.enable_unknown_retention is not False:
                    emit(
                        sobs.product or sobs.service_name,
                        ident_cand.category,
                        sobs.vendor or "Independent",
                        rule_id="stage19.service_banner",
                        rule_ver="1.0.0",
                        source_stage="stage19",
                        evidence_source=TechEvidenceSource.NETWORK_SERVICE_BANNER,
                        matching_method=RuleMatchingMethod.RESPONSE_METADATA_MATCH,
                        source_location=f"{sobs.target}:{sobs.port}",
                        matched_pattern=f"port={sobs.port} service={sobs.service_name}",
                        raw_excerpt=sobs.banner,
                        extracted_version=ver_hint,
                        version_precision=VersionPrecision.EXPLICIT_DISCLOSED if ver_hint else VersionPrecision.UNKNOWN,
                        weight=0.84,
                        scope_level=TechScopeLevel.INFRASTRUCTURE_GLOBAL,
                        app_origin=parse_origin_parts(sobs.target, seed_host)[0],
                    )

        if config.enable_external_adapter_ingestion is not False:
            for ext in (external_tech_signals or []):
                tname = str(ext.get("technology") or "").strip()
                if not tname:
                    continue
                tloc = str(ext.get("url") or seed_origin or target)
                emit(
                    tname,
                    TechCategory(str(ext.get("category") or "unknown_unclassified")),
                    str(ext.get("vendor") or "External Tool"),
                    rule_id=f"external.{str(ext.get('tool') or 'httpx')}",
                    rule_ver=str(ext.get("tool_version") or "1.0.0"),
                    source_stage=str(ext.get("tool") or "httpx"),
                    evidence_source=TechEvidenceSource.EXTERNAL_ADAPTER_HTTPX,
                    matching_method=RuleMatchingMethod.STAGE_SIGNAL_MAP,
                    source_location=tloc,
                    matched_pattern=f"{ext.get('tool', 'httpx')} detected {tname}",
                    extracted_version=ext.get("version"),
                    version_precision=VersionPrecision.STRONGLY_INFERRED if ext.get("version") else VersionPrecision.UNKNOWN,
                    weight=0.78,
                    scope_level=TechScopeLevel.APPLICATION,
                    app_origin=parse_origin_parts(tloc, seed_host)[0],
                )

        # Suppress unused import warning on api_param_service by inspecting conventions passively
        s36_list = [api_param_service.get_session(stage36_session_id)] if stage36_session_id else [
            api_param_service.get_session(sm["session_id"]) for sm in api_param_service.list_sessions(limit=10)
        ]
        for s36 in [s for s in s36_list if s]:
            _, shost, _, _ = parse_origin_parts(s36.target)
            if not wildcard and not hosts_match_boundary(shost, seed_host):
                continue
            for prec in s36.parameters[:200]:
                if prec.location.value in ("graphql_variable", "graphql_argument"):
                    emit("GraphQL", TechCategory.API_TECHNOLOGY, "GraphQL Foundation", rule_id="stage36.graphql_param", rule_ver="1.0.0", source_stage="stage36", evidence_source=TechEvidenceSource.PARAMETER_CONVENTION, matching_method=RuleMatchingMethod.STAGE_SIGNAL_MAP, source_location=prec.endpoint_path, matched_pattern=f"param={prec.structural_path} loc={prec.location.value}", weight=0.86, scope_level=TechScopeLevel.API_ENDPOINT, app_origin=parse_origin_parts(s36.target, seed_host)[0], endpoint_path=prec.endpoint_path)

        return hits
