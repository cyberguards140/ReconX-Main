"""
ReconX Stage 40 — Provider Adapter Implementations Across All 8 Intelligence Categories.

Reuses documented endpoints for existing ReconX sources (crt.sh, AlienVault OTX,
urlscan.io, Wayback CDX, CommonCrawl, HackerTarget, ThreatMiner, RDAP.org) alongside
new normalized adapters (Google DNS DoH, Cloudflare DoH, RIPEstat, ipinfo, IP2Location,
Cert Spotter, SecurityTrails, WhoisXML, DNSdumpster, Shodan, Censys, VirusTotal,
AbuseIPDB, URLhaus, ThreatFox) plus non-default reference profiles (MaxMind, ZoomEye, FOFA,
DomainTools, BGPView).
"""

from __future__ import annotations

import base64
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import quote

from reconx.core.external_intel.models import (
    AuthScheme,
    CacheRetentionPolicy,
    ExternalIntelResult,
    ProviderCapabilitySpec,
    ProviderCategory,
    ProviderProfile,
    ProviderSuitability,
    QueryType,
)
from reconx.core.external_intel.providers.base import BaseExternalProviderAdapter, ProviderHttpRequest


def _cap(qt: QueryType, ep: str, method: str = "GET", *, cost: int = 1, pag: bool = False, disc: bool = False, desc: str = "") -> ProviderCapabilitySpec:
    return ProviderCapabilitySpec(
        query_type=qt,
        endpoint_path=ep,
        http_method=method,
        supports_pagination=pag,
        estimated_credit_cost=cost,
        requires_disclosure_optin=disc,
        description=desc,
    )


def _now_parse(raw: Optional[str]) -> Optional[datetime]:
    if not raw or not isinstance(raw, str):
        return None
    clean = raw.strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(clean)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None


# =============================================================================
# 1. Existing ReconX Source Bridges (Reused Cleanly with Unified Normalization)
# =============================================================================


class CrtshAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="crtsh",
        display_name="Certificate Transparency (crt.sh)",
        vendor="Sectigo / crt.sh",
        primary_category=ProviderCategory.CERTIFICATE_TRANSPARENCY,
        secondary_categories=[ProviderCategory.DOMAIN_SUBDOMAIN],
        adapter_id="crtsh",
        api_version="json-v1",
        base_url="https://crt.sh",
        allowed_hosts=["crt.sh"],
        documentation_url="https://crt.sh",
        enabled=True,
        is_reused_existing=True,
        existing_module_ref="reconx.core.certificates.ct.CertificateTransparencyEngine & subdomains.collectors.ct",
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.EXISTING_REUSE,
        capabilities=[_cap(QueryType.CT_LOGS, "/?output=json"), _cap(QueryType.SUBDOMAIN_ENUM, "/?output=json")],
        supported_query_types=[QueryType.CT_LOGS, QueryType.SUBDOMAIN_ENUM],
        default_rpm_limit=12,
        rate_limit_notes="No official limit; >=5s spacing recommended due to shared public PostgreSQL DB.",
        free_tier_notes="Free unauthenticated community CT index.",
        default_cache_ttl_seconds=86400,
        limitations="Community PostgreSQL may emit transient 502/504 under heavy wildcard queries.",
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        q = quote(f"%.{identifier}", safe="%.")
        url = self._safe_url(f"https://crt.sh/?q={q}&output=json")
        return ProviderHttpRequest("GET", url, headers={"Accept": "application/json", "User-Agent": "ReconX-ExtIntel/4.0"})

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        rows = parsed_payload if isinstance(parsed_payload, list) else []
        out: List[ExternalIntelResult] = []
        seen = set()
        for row in rows[:max_results]:
            if not isinstance(row, dict):
                continue
            raw_names = str(row.get("name_value") or row.get("common_name") or "").splitlines()
            for nm in raw_names:
                clean = nm.strip().lower().rstrip(".")
                if not clean or (clean, str(row.get("id", ""))) in seen:
                    continue
                seen.add((clean, str(row.get("id", ""))))
                out.append(
                    self._make_result(
                        session_id=session_id,
                        query_type=query_type,
                        query_identifier=query_identifier,
                        normalized_entity=clean,
                        attributes={
                            "common_name": row.get("common_name"),
                            "issuer_name": row.get("issuer_name"),
                            "serial_number": row.get("serial_number"),
                            "not_before": row.get("not_before"),
                            "not_after": row.get("not_after"),
                        },
                        original_ref=str(row.get("id") or clean),
                        observed_at=_now_parse(row.get("entry_timestamp")),
                    )
                )
        return out[:max_results]


class AlienVaultOtxBridgeAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="alienvault_otx",
        display_name="AlienVault OTX",
        vendor="AT&T Cybersecurity / LevelBlue",
        primary_category=ProviderCategory.REPUTATION_THREAT,
        secondary_categories=[ProviderCategory.DOMAIN_SUBDOMAIN, ProviderCategory.URL_HISTORICAL],
        adapter_id="alienvault_otx",
        api_version="v1",
        base_url="https://otx.alienvault.com/api/v1",
        allowed_hosts=["otx.alienvault.com"],
        documentation_url="https://otx.alienvault.com/api",
        enabled=True,
        is_reused_existing=True,
        existing_module_ref="reconx.core.subdomains.collectors.passive_dns & archive.sources.otx",
        auth_scheme=AuthScheme.HEADER_KEY,
        credential_fields=["api_key"],
        env_var_hints=["RECONX_EXT_OTX_KEY", "OTX_API_KEY"],
        requires_credentials=False,
        suitability=ProviderSuitability.EXISTING_REUSE,
        capabilities=[
            _cap(QueryType.SUBDOMAIN_ENUM, "/indicators/domain/{domain}/passive_dns"),
            _cap(QueryType.URL_HISTORY, "/indicators/domain/{domain}/url_list", pag=True),
            _cap(QueryType.REPUTATION, "/indicators/{kind}/{target}/general"),
            _cap(QueryType.DOMAIN_INFO, "/indicators/domain/{domain}/general"),
            _cap(QueryType.IP_LOOKUP, "/indicators/IPv4/{ip}/general"),
        ],
        supported_query_types=[
            QueryType.SUBDOMAIN_ENUM,
            QueryType.URL_HISTORY,
            QueryType.REPUTATION,
            QueryType.DOMAIN_INFO,
            QueryType.IP_LOOKUP,
        ],
        default_rpm_limit=60,
        rate_limit_notes="Community API rate limits; key improves reliability.",
        free_tier_notes="Free community account; optional unauthenticated public endpoints.",
        default_cache_ttl_seconds=3600,
        limitations="OTX pulses reflect community threat observations, not confirmed target compromise.",
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        headers = {"User-Agent": "ReconX-ExtIntel/4.0"}
        if secret_fields and secret_fields.get("api_key"):
            headers["X-OTX-API-KEY"] = secret_fields["api_key"]
        if query_type == QueryType.SUBDOMAIN_ENUM:
            ep = f"https://otx.alienvault.com/api/v1/indicators/domain/{identifier}/passive_dns"
        elif query_type == QueryType.URL_HISTORY:
            ep = f"https://otx.alienvault.com/api/v1/indicators/domain/{identifier}/url_list?page={page}&limit={page_size}"
        elif query_type == QueryType.IP_LOOKUP or ("." in identifier and identifier.replace(".", "").isdigit()):
            ep = f"https://otx.alienvault.com/api/v1/indicators/IPv4/{identifier}/general"
        else:
            ep = f"https://otx.alienvault.com/api/v1/indicators/domain/{identifier}/general"
        return ProviderHttpRequest("GET", self._safe_url(ep), headers=headers)

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        data = parsed_payload if isinstance(parsed_payload, dict) else {}
        out: List[ExternalIntelResult] = []
        if query_type != QueryType.REPUTATION and "passive_dns" in data and data.get("passive_dns"):
            for item in (data.get("passive_dns") or [])[:max_results]:
                h = str(item.get("hostname") or "").strip().lower()
                if not h:
                    continue
                out.append(
                    self._make_result(
                        session_id=session_id,
                        query_type=query_type,
                        query_identifier=query_identifier,
                        normalized_entity=h,
                        attributes={"address": item.get("address"), "record_type": item.get("record_type"), "asset_type": item.get("asset_type")},
                        observed_at=_now_parse(item.get("last")),
                    )
                )
        elif query_type != QueryType.REPUTATION and "url_list" in data and data.get("url_list"):
            for item in (data.get("url_list") or [])[:max_results]:
                u = str(item.get("url") or "").strip()
                if not u:
                    continue
                out.append(
                    self._make_result(
                        session_id=session_id,
                        query_type=query_type,
                        query_identifier=query_identifier,
                        normalized_entity=u,
                        attributes={"httpcode": item.get("httpcode"), "domain": item.get("domain")},
                        observed_at=_now_parse(item.get("date")),
                    )
                )
        else:
            pulse_info = data.get("pulse_info") or {}
            pulse_cnt = int(pulse_info.get("count") or 0)
            out.append(
                self._make_result(
                    session_id=session_id,
                    query_type=query_type,
                    query_identifier=query_identifier,
                    normalized_entity=query_identifier.lower(),
                    attributes={"pulse_count": pulse_cnt, "asn": data.get("asn"), "country_code": data.get("country_code"), "reputation": data.get("reputation")},
                    conf_raw=str(pulse_cnt),
                    conf_sem="Count of OTX community threat pulses referencing this indicator (non-definitive).",
                )
            )
        return out[:max_results]


class UrlscanBridgeAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="urlscan",
        display_name="urlscan.io",
        vendor="urlscan GmbH",
        primary_category=ProviderCategory.URL_HISTORICAL,
        secondary_categories=[ProviderCategory.TECHNOLOGY_INFRA, ProviderCategory.REPUTATION_THREAT],
        adapter_id="urlscan",
        api_version="v1",
        base_url="https://urlscan.io/api/v1",
        allowed_hosts=["urlscan.io"],
        documentation_url="https://urlscan.io/docs/api/",
        enabled=True,
        is_reused_existing=True,
        existing_module_ref="reconx.core.archive.sources.urlscan.UrlscanAdapter",
        auth_scheme=AuthScheme.HEADER_KEY,
        credential_fields=["api_key"],
        env_var_hints=["RECONX_EXT_URLSCAN_KEY", "URLSCAN_API_KEY"],
        requires_credentials=False,
        suitability=ProviderSuitability.EXISTING_REUSE,
        capabilities=[
            _cap(QueryType.URL_HISTORY, "/search/"),
            _cap(QueryType.TECH_LOOKUP, "/search/"),
            _cap(QueryType.URL_SCAN_SUBMIT, "/scan/", "POST", disc=True, desc="Requires explicit public disclosure opt-in"),
        ],
        supported_query_types=[QueryType.URL_HISTORY, QueryType.TECH_LOOKUP, QueryType.URL_SCAN_SUBMIT],
        default_rpm_limit=60,
        rate_limit_notes="Public search index 60 req/min documented; submission quotas tiered by key.",
        free_tier_notes="Free public index search; API key needed for active scan submission.",
        default_cache_ttl_seconds=3600,
        limitations="Active scan submission exposes target URL publicly unless account-level private scan is configured.",
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        headers: Dict[str, str] = {"Accept": "application/json"}
        if secret_fields and secret_fields.get("api_key"):
            headers["API-Key"] = secret_fields["api_key"]
        if query_type == QueryType.URL_SCAN_SUBMIT:
            url = self._safe_url("https://urlscan.io/api/v1/scan/")
            return ProviderHttpRequest("POST", url, headers=headers, json_body={"url": identifier, "visibility": "unlisted"})
        q = quote(f"domain:{identifier}", safe=":")
        url = self._safe_url(f"https://urlscan.io/api/v1/search/?q={q}&size={min(100, page_size)}")
        return ProviderHttpRequest("GET", url, headers=headers)

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        data = parsed_payload if isinstance(parsed_payload, dict) else {}
        out: List[ExternalIntelResult] = []
        if query_type == QueryType.URL_SCAN_SUBMIT:
            if data.get("uuid"):
                out.append(
                    self._make_result(
                        session_id=session_id,
                        query_type=query_type,
                        query_identifier=query_identifier,
                        normalized_entity=query_identifier,
                        attributes={"scan_uuid": data.get("uuid"), "visibility": data.get("visibility"), "api": data.get("api")},
                    )
                )
            return out
        for res in (data.get("results") or [])[:max_results]:
            page_info = res.get("page") or {}
            task_info = res.get("task") or {}
            u = str(page_info.get("url") or task_info.get("url") or "").strip()
            if not u:
                continue
            out.append(
                self._make_result(
                    session_id=session_id,
                    query_type=query_type,
                    query_identifier=query_identifier,
                    normalized_entity=u,
                    attributes={"ip": page_info.get("ip"), "asn": page_info.get("asn"), "server": page_info.get("server"), "status": page_info.get("status")},
                    source_url=res.get("result"),
                    observed_at=_now_parse(task_info.get("time")),
                )
            )
        return out


class WaybackBridgeAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="wayback",
        display_name="Internet Archive Wayback Machine CDX",
        vendor="Internet Archive",
        primary_category=ProviderCategory.URL_HISTORICAL,
        adapter_id="wayback",
        api_version="cdx-v2",
        base_url="https://web.archive.org",
        allowed_hosts=["web.archive.org"],
        documentation_url="https://github.com/internetarchive/wayback/tree/master/wayback-cdx-server",
        enabled=True,
        is_reused_existing=True,
        existing_module_ref="reconx.core.archive.sources.wayback.WaybackMachineAdapter",
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.EXISTING_REUSE,
        capabilities=[_cap(QueryType.URL_HISTORY, "/cdx/search/cdx")],
        supported_query_types=[QueryType.URL_HISTORY],
        default_rpm_limit=15,
        rate_limit_notes="15 req/min recommended community limit.",
        default_cache_ttl_seconds=86400,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        q = quote(f"*.{identifier}/*", safe="*./")
        url = self._safe_url(f"https://web.archive.org/cdx/search/cdx?url={q}&output=json&limit={min(500, page_size)}&collapse=urlkey")
        return ProviderHttpRequest("GET", url)

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        rows = parsed_payload if isinstance(parsed_payload, list) else []
        if rows and isinstance(rows[0], list) and "original" in rows[0]:
            hdr = rows[0]
            rows = [dict(zip(hdr, r)) for r in rows[1:] if isinstance(r, list)]
        out: List[ExternalIntelResult] = []
        for row in rows[:max_results]:
            if not isinstance(row, dict):
                continue
            u = str(row.get("original") or "").strip()
            if u:
                out.append(
                    self._make_result(
                        session_id=session_id,
                        query_type=query_type,
                        query_identifier=query_identifier,
                        normalized_entity=u,
                        attributes={"mimetype": row.get("mimetype"), "statuscode": row.get("statuscode"), "timestamp": row.get("timestamp")},
                    )
                )
        return out


class CommonCrawlBridgeAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="commoncrawl",
        display_name="Common Crawl Index",
        vendor="Common Crawl Foundation",
        primary_category=ProviderCategory.URL_HISTORICAL,
        adapter_id="commoncrawl",
        api_version="index-cdx",
        base_url="https://index.commoncrawl.org",
        allowed_hosts=["index.commoncrawl.org"],
        documentation_url="https://commoncrawl.org/overview/",
        enabled=True,
        is_reused_existing=True,
        existing_module_ref="reconx.core.archive.sources.commoncrawl.CommonCrawlAdapter",
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.EXISTING_REUSE,
        capabilities=[_cap(QueryType.URL_HISTORY, "/CC-MAIN-2026-04-index")],
        supported_query_types=[QueryType.URL_HISTORY],
        default_rpm_limit=15,
        default_cache_ttl_seconds=86400,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        idx = (config_overrides or {}).get("index_name", "CC-MAIN-2026-04-index")
        url = self._safe_url(f"https://index.commoncrawl.org/{idx}?url=*.{identifier}/*&output=json&limit={min(200, page_size)}")
        return ProviderHttpRequest("GET", url)

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        rows = parsed_payload if isinstance(parsed_payload, list) else ([parsed_payload] if isinstance(parsed_payload, dict) and parsed_payload.get("url") else [])
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(r.get("url")),
                attributes={"mime": r.get("mime"), "status": r.get("status"), "timestamp": r.get("timestamp")},
            )
            for r in rows[:max_results]
            if isinstance(r, dict) and r.get("url")
        ]


class HackerTargetBridgeAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="hackertarget",
        display_name="HackerTarget Host Search",
        vendor="HackerTarget",
        primary_category=ProviderCategory.DOMAIN_SUBDOMAIN,
        adapter_id="hackertarget",
        api_version="v1",
        base_url="https://api.hackertarget.com",
        allowed_hosts=["api.hackertarget.com"],
        documentation_url="https://hackertarget.com/ip-tools/",
        enabled=True,
        is_reused_existing=True,
        existing_module_ref="reconx.core.subdomains.collectors.passive_dns.PassiveDNSCollector",
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.OPTIONAL,
        capabilities=[_cap(QueryType.SUBDOMAIN_ENUM, "/hostsearch/")],
        supported_query_types=[QueryType.SUBDOMAIN_ENUM],
        default_rpm_limit=20,
        default_cache_ttl_seconds=3600,
    )

    def parse_response(self, raw_body: str, status_code: int) -> Any:
        if status_code >= 400:
            raise ValueError(f"HTTP {status_code} from hackertarget")
        txt = (raw_body or "").strip()
        if txt.startswith("{") or txt.startswith("["):
            return super().parse_response(txt, status_code)
        return {"csv_lines": txt.splitlines()}

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        return ProviderHttpRequest("GET", self._safe_url(f"https://api.hackertarget.com/hostsearch/?q={identifier}"))

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        lines = parsed_payload.get("csv_lines", []) if isinstance(parsed_payload, dict) else []
        out: List[ExternalIntelResult] = []
        for ln in lines[:max_results]:
            parts = str(ln).split(",")
            if len(parts) >= 2 and parts[0].strip():
                out.append(
                    self._make_result(
                        session_id=session_id,
                        query_type=query_type,
                        query_identifier=query_identifier,
                        normalized_entity=parts[0].strip().lower(),
                        attributes={"ip": parts[1].strip()},
                    )
                )
        return out


class ThreatMinerBridgeAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="threatminer",
        display_name="ThreatMiner Passive DNS",
        vendor="ThreatMiner",
        primary_category=ProviderCategory.DOMAIN_SUBDOMAIN,
        secondary_categories=[ProviderCategory.REPUTATION_THREAT],
        adapter_id="threatminer",
        api_version="v2",
        base_url="https://api.threatminer.org/v2",
        allowed_hosts=["api.threatminer.org"],
        documentation_url="https://www.threatminer.org/api.php",
        enabled=True,
        is_reused_existing=True,
        existing_module_ref="reconx.core.subdomains.collectors.passive_dns.PassiveDNSCollector",
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.OPTIONAL,
        capabilities=[_cap(QueryType.SUBDOMAIN_ENUM, "/domain.php?rt=5")],
        supported_query_types=[QueryType.SUBDOMAIN_ENUM],
        default_rpm_limit=10,
        default_cache_ttl_seconds=3600,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        return ProviderHttpRequest("GET", self._safe_url(f"https://api.threatminer.org/v2/domain.php?q={identifier}&rt=5"))

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        rows = parsed_payload.get("results", []) if isinstance(parsed_payload, dict) else []
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(h).strip().lower(),
                attributes={"parent_domain": query_identifier, "source": "threatminer_passive_dns"},
            )
            for h in rows[:max_results]
            if str(h).strip()
        ]


class RdapOrgBridgeAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="rdap_org",
        display_name="RDAP.org Public Registry",
        vendor="ICANN / RIR RDAP Bootstrap",
        primary_category=ProviderCategory.DOMAIN_SUBDOMAIN,
        secondary_categories=[ProviderCategory.IP_ASN],
        adapter_id="rdap_org",
        api_version="rfc7480",
        base_url="https://rdap.org",
        allowed_hosts=["rdap.org"],
        documentation_url="https://about.rdap.org/",
        enabled=True,
        is_reused_existing=True,
        existing_module_ref="reconx.core.domain.registration.RegistrationIntelligence",
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.EXISTING_REUSE,
        capabilities=[_cap(QueryType.DOMAIN_INFO, "/domain/{domain}"), _cap(QueryType.IP_LOOKUP, "/ip/{ip}")],
        supported_query_types=[QueryType.DOMAIN_INFO, QueryType.IP_LOOKUP],
        default_rpm_limit=30,
        default_cache_ttl_seconds=43200,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        kind = "ip" if query_type == QueryType.IP_LOOKUP else "domain"
        return ProviderHttpRequest("GET", self._safe_url(f"https://rdap.org/{kind}/{identifier}"), headers={"Accept": "application/rdap+json, application/json"})

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        d = parsed_payload if isinstance(parsed_payload, dict) else {}
        if not d:
            return []
        ns = [n.get("ldhName") for n in (d.get("nameservers") or []) if isinstance(n, dict) and n.get("ldhName")]
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(d.get("ldhName") or d.get("handle") or query_identifier).lower(),
                attributes={"handle": d.get("handle"), "name": d.get("name"), "nameservers": ns, "status": d.get("status"), "country": d.get("country")},
            )
        ]


# =============================================================================
# 2. New Stage 40 Documented External Adapters Across All Categories
# =============================================================================


class GoogleDnsAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="google_dns",
        display_name="Google Public DNS (DoH JSON)",
        vendor="Google",
        primary_category=ProviderCategory.DNS_INTELLIGENCE,
        adapter_id="google_dns",
        api_version="dns-json-v1",
        base_url="https://dns.google",
        allowed_hosts=["dns.google"],
        documentation_url="https://developers.google.com/speed/public-dns/docs/doh/json",
        enabled=True,
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.RECOMMENDED,
        capabilities=[_cap(QueryType.DNS_LIVE, "/resolve")],
        supported_query_types=[QueryType.DNS_LIVE],
        default_rpm_limit=120,
        rate_limit_notes="Public DoH JSON resolver; subject to acceptable-use automated caps.",
        free_tier_notes="Free public resolver endpoint (live DNS resolution, NOT passive DNS history).",
        retention_policy=CacheRetentionPolicy.SHORT_VOLATILE,
        default_cache_ttl_seconds=300,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        rrtype = (config_overrides or {}).get("record_type", "A")
        return ProviderHttpRequest("GET", self._safe_url(self._build_query_url("https://dns.google/resolve", {"name": identifier, "type": rrtype})))

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        d = parsed_payload if isinstance(parsed_payload, dict) else {}
        answers = d.get("Answer") or []
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(a.get("data") or query_identifier).rstrip("."),
                attributes={"name": str(a.get("name") or "").rstrip("."), "rrtype": a.get("type"), "ttl": a.get("TTL"), "ad_dnssec": d.get("AD"), "status": d.get("Status")},
            )
            for a in answers[:max_results]
            if isinstance(a, dict)
        ]


class CloudflareDohAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="cloudflare_doh",
        display_name="Cloudflare DNS over HTTPS (JSON)",
        vendor="Cloudflare",
        primary_category=ProviderCategory.DNS_INTELLIGENCE,
        adapter_id="cloudflare_doh",
        api_version="doh-json",
        base_url="https://cloudflare-dns.com",
        allowed_hosts=["cloudflare-dns.com", "1.1.1.1"],
        documentation_url="https://developers.cloudflare.com/1.1.1.1/encryption/dns-over-https/make-api-requests/dns-json/",
        enabled=True,
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.RECOMMENDED,
        capabilities=[_cap(QueryType.DNS_LIVE, "/dns-query")],
        supported_query_types=[QueryType.DNS_LIVE],
        default_rpm_limit=120,
        free_tier_notes="Free public DoH JSON endpoint (live DNS resolution, NOT historical passive DNS).",
        retention_policy=CacheRetentionPolicy.SHORT_VOLATILE,
        default_cache_ttl_seconds=300,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        rrtype = (config_overrides or {}).get("record_type", "A")
        url = self._safe_url(self._build_query_url("https://cloudflare-dns.com/dns-query", {"name": identifier, "type": rrtype}))
        return ProviderHttpRequest("GET", url, headers={"Accept": "application/dns-json"})

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        d = parsed_payload if isinstance(parsed_payload, dict) else {}
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(a.get("data") or query_identifier).rstrip("."),
                attributes={"name": str(a.get("name") or "").rstrip("."), "rrtype": a.get("type"), "ttl": a.get("TTL"), "ad_dnssec": d.get("AD"), "status": d.get("Status")},
            )
            for a in (d.get("Answer") or [])[:max_results]
            if isinstance(a, dict)
        ]


class RipestatAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="ripestat",
        display_name="RIPEstat Data API",
        vendor="RIPE NCC",
        primary_category=ProviderCategory.IP_ASN,
        secondary_categories=[ProviderCategory.TECHNOLOGY_INFRA],
        adapter_id="ripestat",
        api_version="data-api-v1",
        base_url="https://stat.ripe.net/data",
        allowed_hosts=["stat.ripe.net"],
        documentation_url="https://stat.ripe.net/docs/02.data-api/",
        enabled=True,
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.RECOMMENDED,
        capabilities=[_cap(QueryType.IP_LOOKUP, "/network-info/data.json"), _cap(QueryType.ASN_LOOKUP, "/announced-prefixes/data.json")],
        supported_query_types=[QueryType.IP_LOOKUP, QueryType.ASN_LOOKUP],
        default_rpm_limit=60,
        free_tier_notes="Free public RIR routing & prefix intelligence (supersedes legacy BGPView).",
        default_cache_ttl_seconds=21600,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        if query_type == QueryType.ASN_LOOKUP or str(identifier).upper().startswith("AS"):
            url = self._safe_url(f"https://stat.ripe.net/data/announced-prefixes/data.json?resource={identifier}")
        else:
            url = self._safe_url(f"https://stat.ripe.net/data/network-info/data.json?resource={identifier}")
        return ProviderHttpRequest("GET", url)

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        d = parsed_payload.get("data", {}) if isinstance(parsed_payload, dict) else {}
        if not isinstance(d, dict):
            return []
        if "prefixes" in d and isinstance(d["prefixes"], list):
            return [
                self._make_result(
                    session_id=session_id,
                    query_type=query_type,
                    query_identifier=query_identifier,
                    normalized_entity=str(p.get("prefix")),
                    attributes={"resource": d.get("resource"), "timelines": p.get("timelines")},
                )
                for p in d["prefixes"][:max_results]
                if isinstance(p, dict) and p.get("prefix")
            ]
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=query_identifier,
                attributes={"prefix": d.get("prefix"), "asns": d.get("asns", [])},
            )
        ]


class IpinfoAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="ipinfo",
        display_name="IPinfo.io",
        vendor="IPinfo",
        primary_category=ProviderCategory.IP_ASN,
        secondary_categories=[ProviderCategory.TECHNOLOGY_INFRA],
        adapter_id="ipinfo",
        api_version="v1",
        base_url="https://ipinfo.io",
        allowed_hosts=["ipinfo.io"],
        documentation_url="https://ipinfo.io/developers",
        enabled=True,
        auth_scheme=AuthScheme.BEARER_TOKEN,
        credential_fields=["api_key"],
        env_var_hints=["RECONX_EXT_IPINFO_TOKEN", "IPINFO_TOKEN"],
        requires_credentials=True,
        suitability=ProviderSuitability.RECOMMENDED,
        capabilities=[_cap(QueryType.IP_LOOKUP, "/{ip}/json"), _cap(QueryType.ASN_LOOKUP, "/{asn}/json")],
        supported_query_types=[QueryType.IP_LOOKUP, QueryType.ASN_LOOKUP],
        default_rpm_limit=60,
        default_monthly_limit=50000,
        free_tier_notes="IPinfo Lite free plan grants 50,000 req/month (100k w/ attribution); keyless shared IP limit 1,000/day prone to 429.",
        default_cache_ttl_seconds=43200,
        limitations="Provider-reported org/geolocation differs from authoritative RIR RDAP ownership.",
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        tok = (secret_fields or {}).get("api_key", "")
        headers = {"Authorization": f"Bearer {tok}"} if tok else {}
        return ProviderHttpRequest("GET", self._safe_url(f"https://ipinfo.io/{identifier}/json"), headers=headers)

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        d = parsed_payload if isinstance(parsed_payload, dict) else {}
        if not d:
            return []
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(d.get("ip") or query_identifier),
                attributes={
                    "hostname": d.get("hostname"),
                    "org": d.get("org"),
                    "country": d.get("country"),
                    "region": d.get("region"),
                    "city": d.get("city"),
                    "anycast": d.get("anycast"),
                    "asn": (d.get("asn") or {}).get("asn") if isinstance(d.get("asn"), dict) else None,
                },
            )
        ]


class Ip2LocationAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="ip2location",
        display_name="IP2Location.io",
        vendor="IP2Location",
        primary_category=ProviderCategory.IP_ASN,
        adapter_id="ip2location",
        api_version="v2",
        base_url="https://api.ip2location.io",
        allowed_hosts=["api.ip2location.io"],
        documentation_url="https://www.ip2location.io/ip2location-documentation",
        enabled=True,
        auth_scheme=AuthScheme.HEADER_KEY,
        credential_fields=["api_key"],
        env_var_hints=["RECONX_EXT_IP2LOCATION_KEY", "IP2LOCATIONIO_API_KEY"],
        requires_credentials=True,
        suitability=ProviderSuitability.OPTIONAL,
        capabilities=[_cap(QueryType.IP_LOOKUP, "/v2/")],
        supported_query_types=[QueryType.IP_LOOKUP],
        default_monthly_limit=50000,
        free_tier_notes="Free account key: 50,000 req/month; keyless limited to 1,000/day.",
        default_cache_ttl_seconds=43200,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        headers = {"ip2location-api-key": (secret_fields or {}).get("api_key", "")}
        return ProviderHttpRequest("GET", self._safe_url(f"https://api.ip2location.io/v2/?ip={identifier}"), headers=headers)

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        d = parsed_payload if isinstance(parsed_payload, dict) else {}
        if not d:
            return []
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(d.get("ip") or query_identifier),
                attributes={"asn": d.get("asn"), "as": d.get("as"), "country_code": d.get("country_code"), "is_proxy": d.get("is_proxy")},
            )
        ]


class CertSpotterAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="certspotter",
        display_name="SSLMate Cert Spotter",
        vendor="SSLMate",
        primary_category=ProviderCategory.CERTIFICATE_TRANSPARENCY,
        adapter_id="certspotter",
        api_version="v1",
        base_url="https://api.certspotter.com/v1",
        allowed_hosts=["api.certspotter.com"],
        documentation_url="https://sslmate.com/help/reference/ct_search_api_v1",
        enabled=True,
        auth_scheme=AuthScheme.BEARER_TOKEN,
        credential_fields=["api_key"],
        env_var_hints=["RECONX_EXT_CERTSPOTTER_KEY", "CERTSPOTTER_API_KEY"],
        requires_credentials=False,
        suitability=ProviderSuitability.RECOMMENDED,
        capabilities=[_cap(QueryType.CT_LOGS, "/issuances")],
        supported_query_types=[QueryType.CT_LOGS],
        default_rpm_limit=15,
        free_tier_notes="Limited evaluation unauthenticated; production tiers via SSLMate API key.",
        default_cache_ttl_seconds=43200,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        tok = (secret_fields or {}).get("api_key")
        headers = {"Authorization": f"Bearer {tok}"} if tok else {}
        url = self._safe_url(f"https://api.certspotter.com/v1/issuances?domain={identifier}&include_subdomains=true&expand=dns_names")
        return ProviderHttpRequest("GET", url, headers=headers)

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        rows = parsed_payload if isinstance(parsed_payload, list) else []
        out: List[ExternalIntelResult] = []
        for r in rows[:max_results]:
            if not isinstance(r, dict):
                continue
            for dns_n in (r.get("dns_names") or []):
                out.append(
                    self._make_result(
                        session_id=session_id,
                        query_type=query_type,
                        query_identifier=query_identifier,
                        normalized_entity=str(dns_n).lower().rstrip("."),
                        attributes={"cert_id": r.get("id"), "cert_sha256": r.get("cert_sha256"), "not_before": r.get("not_before"), "not_after": r.get("not_after")},
                        original_ref=str(r.get("id") or dns_n),
                    )
                )
        return out[:max_results]


class SecurityTrailsAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="securitytrails",
        display_name="SecurityTrails API v1",
        vendor="Recorded Future / SecurityTrails",
        primary_category=ProviderCategory.DOMAIN_SUBDOMAIN,
        secondary_categories=[ProviderCategory.DNS_INTELLIGENCE, ProviderCategory.TECHNOLOGY_INFRA],
        adapter_id="securitytrails",
        api_version="v1",
        base_url="https://api.securitytrails.com/v1",
        allowed_hosts=["api.securitytrails.com"],
        documentation_url="https://docs.securitytrails.com/reference/getting-started",
        enabled=True,
        auth_scheme=AuthScheme.HEADER_KEY,
        credential_fields=["api_key"],
        env_var_hints=["RECONX_EXT_SECURITYTRAILS_KEY", "SECURITYTRAILS_API_KEY"],
        requires_credentials=True,
        suitability=ProviderSuitability.RECOMMENDED,
        capabilities=[
            _cap(QueryType.DOMAIN_INFO, "/domain/{domain}"),
            _cap(QueryType.SUBDOMAIN_ENUM, "/domain/{domain}/subdomains"),
            _cap(QueryType.DNS_HISTORY, "/history/{domain}/dns/a", pag=True),
        ],
        supported_query_types=[QueryType.DOMAIN_INFO, QueryType.SUBDOMAIN_ENUM, QueryType.DNS_HISTORY],
        default_monthly_limit=50,
        rate_limit_notes="HTTP 429 on rate or quota exceedance; /v1/account/usage exposes quota metadata.",
        free_tier_notes="Limited evaluation tier upon verified registration; commercial plans for scale.",
        default_cache_ttl_seconds=43200,
    )

    def build_health_request(self, *, secret_fields=None):
        if not secret_fields or not secret_fields.get("api_key"):
            return None
        return ProviderHttpRequest("GET", self._safe_url("https://api.securitytrails.com/v1/ping"), headers={"APIKEY": secret_fields["api_key"]})

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        headers = {"APIKEY": (secret_fields or {}).get("api_key", ""), "Accept": "application/json"}
        if query_type == QueryType.SUBDOMAIN_ENUM:
            ep = f"https://api.securitytrails.com/v1/domain/{identifier}/subdomains"
        elif query_type == QueryType.DNS_HISTORY:
            rtype = (config_overrides or {}).get("record_type", "a").lower()
            ep = f"https://api.securitytrails.com/v1/history/{identifier}/dns/{rtype}?page={page}"
        else:
            ep = f"https://api.securitytrails.com/v1/domain/{identifier}"
        return ProviderHttpRequest("GET", self._safe_url(ep), headers=headers)

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        d = parsed_payload if isinstance(parsed_payload, dict) else {}
        if "subdomains" in d and isinstance(d["subdomains"], list):
            return [
                self._make_result(
                    session_id=session_id,
                    query_type=query_type,
                    query_identifier=query_identifier,
                    normalized_entity=f"{sub.strip().lower()}.{query_identifier}".strip("."),
                    attributes={"sub_label": sub, "root_domain": query_identifier},
                )
                for sub in d["subdomains"][:max_results]
                if sub
            ]
        if "records" in d and isinstance(d["records"], list):
            return [
                self._make_result(
                    session_id=session_id,
                    query_type=query_type,
                    query_identifier=query_identifier,
                    normalized_entity=query_identifier,
                    attributes={"first_seen": r.get("first_seen"), "last_seen": r.get("last_seen"), "organizations": r.get("organizations"), "values": r.get("values")},
                    observed_at=_now_parse(r.get("last_seen")),
                )
                for r in d["records"][:max_results]
                if isinstance(r, dict)
            ]
        if d:
            return [
                self._make_result(
                    session_id=session_id,
                    query_type=query_type,
                    query_identifier=query_identifier,
                    normalized_entity=str(d.get("hostname") or query_identifier).lower(),
                    attributes={"alexa_rank": d.get("alexa_rank"), "current_dns": d.get("current_dns"), "apex_domain": d.get("apex_domain")},
                )
            ]
        return []


class WhoisXmlAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="whoisxml",
        display_name="WhoisXML API",
        vendor="WhoisXML API",
        primary_category=ProviderCategory.DOMAIN_SUBDOMAIN,
        secondary_categories=[ProviderCategory.DNS_INTELLIGENCE],
        adapter_id="whoisxml",
        api_version="v1",
        base_url="https://subdomains-api.whoisxmlapi.com/api/v1",
        allowed_hosts=["subdomains-api.whoisxmlapi.com", "dnshistory.whoisxmlapi.com"],
        documentation_url="https://subdomains.whoisxmlapi.com/api/documentation/making-requests",
        enabled=True,
        auth_scheme=AuthScheme.HEADER_KEY,
        credential_fields=["api_key"],
        env_var_hints=["RECONX_EXT_WHOISXML_KEY", "WHOISXML_API_KEY"],
        requires_credentials=True,
        suitability=ProviderSuitability.OPTIONAL,
        capabilities=[_cap(QueryType.SUBDOMAIN_ENUM, "/api/v1", cost=4)],
        supported_query_types=[QueryType.SUBDOMAIN_ENUM],
        default_daily_limit=100,
        free_tier_notes="500 free signup credits (subdomains cost ~4-5 credits/call).",
        default_cache_ttl_seconds=43200,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        key = (secret_fields or {}).get("api_key", "")
        url = self._safe_url(f"https://subdomains-api.whoisxmlapi.com/api/v1?apiKey={quote(key)}&domainName={quote(identifier)}")
        return ProviderHttpRequest("GET", url)

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        recs = ((parsed_payload or {}).get("result") or {}).get("records", []) if isinstance(parsed_payload, dict) else []
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(r.get("domain")).lower(),
                attributes={"firstSeen": r.get("firstSeen"), "lastSeen": r.get("lastSeen")},
            )
            for r in recs[:max_results]
            if isinstance(r, dict) and r.get("domain")
        ]


class DnsDumpsterAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="dnsdumpster",
        display_name="DNSdumpster Official API",
        vendor="HackerTarget / DNSdumpster",
        primary_category=ProviderCategory.DOMAIN_SUBDOMAIN,
        secondary_categories=[ProviderCategory.DNS_INTELLIGENCE],
        adapter_id="dnsdumpster",
        api_version="v1",
        base_url="https://api.dnsdumpster.com",
        allowed_hosts=["api.dnsdumpster.com"],
        documentation_url="https://dnsdumpster.com/developer/",
        enabled=True,
        auth_scheme=AuthScheme.HEADER_KEY,
        credential_fields=["api_key"],
        env_var_hints=["RECONX_EXT_DNSDUMPSTER_KEY", "DNSDUMPSTER_API_KEY"],
        requires_credentials=True,
        suitability=ProviderSuitability.OPTIONAL,
        capabilities=[_cap(QueryType.DOMAIN_INFO, "/domain/{domain}"), _cap(QueryType.SUBDOMAIN_ENUM, "/domain/{domain}")],
        supported_query_types=[QueryType.DOMAIN_INFO, QueryType.SUBDOMAIN_ENUM],
        default_daily_limit=50,
        rate_limit_notes="Free API tier capped at 50 req/day & 50 records/req; Plus adds higher caps.",
        terms_notes="Attribution to DNSdumpster required in commercial/published reports.",
        default_cache_ttl_seconds=21600,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        headers = {"X-API-Key": (secret_fields or {}).get("api_key", "")}
        return ProviderHttpRequest("GET", self._safe_url(f"https://api.dnsdumpster.com/domain/{identifier}"), headers=headers)

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        d = parsed_payload if isinstance(parsed_payload, dict) else {}
        out: List[ExternalIntelResult] = []
        for r in (d.get("a") or [])[:max_results]:
            if isinstance(r, dict) and r.get("host"):
                out.append(
                    self._make_result(
                        session_id=session_id,
                        query_type=query_type,
                        query_identifier=query_identifier,
                        normalized_entity=str(r["host"]).lower(),
                        attributes={"ips": r.get("ips")},
                    )
                )
        return out


class ShodanAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="shodan",
        display_name="Shodan REST API",
        vendor="Shodan",
        primary_category=ProviderCategory.INTERNET_ASSET,
        secondary_categories=[ProviderCategory.TECHNOLOGY_INFRA],
        adapter_id="shodan",
        api_version="v1",
        base_url="https://api.shodan.io",
        allowed_hosts=["api.shodan.io"],
        documentation_url="https://developer.shodan.io/api",
        enabled=True,
        auth_scheme=AuthScheme.QUERY_PARAM,
        credential_fields=["api_key"],
        env_var_hints=["RECONX_EXT_SHODAN_KEY", "SHODAN_API_KEY"],
        requires_credentials=True,
        requires_subscription=True,
        suitability=ProviderSuitability.REQUIRES_CREDENTIALS,
        capabilities=[
            _cap(QueryType.HOST_ASSETS, "/shodan/host/{ip}"),
            _cap(QueryType.IP_LOOKUP, "/shodan/host/{ip}"),
            _cap(QueryType.SUBDOMAIN_ENUM, "/dns/domain/{domain}"),
            _cap(QueryType.TECH_LOOKUP, "/shodan/host/search", pag=True),
        ],
        supported_query_types=[QueryType.HOST_ASSETS, QueryType.IP_LOOKUP, QueryType.SUBDOMAIN_ENUM, QueryType.TECH_LOOKUP],
        default_rpm_limit=60,
        rate_limit_notes="/api-info returns documented query_credits and scan_credits.",
        free_tier_notes="Basic free registration often cannot use advanced filter searches without membership/credits.",
        default_cache_ttl_seconds=43200,
    )

    def build_health_request(self, *, secret_fields=None):
        if not secret_fields or not secret_fields.get("api_key"):
            return None
        return ProviderHttpRequest("GET", self._safe_url(f"https://api.shodan.io/api-info?key={quote(secret_fields['api_key'])}"))

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        key = quote((secret_fields or {}).get("api_key", ""))
        if query_type == QueryType.SUBDOMAIN_ENUM:
            url = f"https://api.shodan.io/dns/domain/{quote(identifier)}?key={key}"
        elif query_type == QueryType.TECH_LOOKUP:
            url = f"https://api.shodan.io/shodan/host/search?key={key}&query={quote(f'hostname:{identifier}')}&page={page}"
        else:
            url = f"https://api.shodan.io/shodan/host/{quote(identifier)}?key={key}"
        return ProviderHttpRequest("GET", self._safe_url(url))

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        d = parsed_payload if isinstance(parsed_payload, dict) else {}
        if "subdomains" in d and isinstance(d["subdomains"], list):
            return [
                self._make_result(
                    session_id=session_id,
                    query_type=query_type,
                    query_identifier=query_identifier,
                    normalized_entity=f"{s}.{query_identifier}".strip("."),
                    attributes={"tags": d.get("tags", [])},
                )
                for s in d["subdomains"][:max_results]
                if s
            ]
        matches = d.get("matches") if "matches" in d else ([d] if d.get("ip_str") else [])
        out: List[ExternalIntelResult] = []
        for m in (matches or [])[:max_results]:
            if not isinstance(m, dict):
                continue
            out.append(
                self._make_result(
                    session_id=session_id,
                    query_type=query_type,
                    query_identifier=query_identifier,
                    normalized_entity=str(m.get("ip_str") or query_identifier),
                    attributes={"ports": m.get("ports"), "port": m.get("port"), "org": m.get("org"), "asn": m.get("asn"), "product": m.get("product"), "version": m.get("version"), "isp": m.get("isp")},
                    observed_at=_now_parse(m.get("last_update") or m.get("timestamp")),
                )
            )
        return out


class CensysAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="censys",
        display_name="Censys Search API v2",
        vendor="Censys",
        primary_category=ProviderCategory.INTERNET_ASSET,
        secondary_categories=[ProviderCategory.CERTIFICATE_TRANSPARENCY],
        adapter_id="censys",
        api_version="v2",
        base_url="https://search.censys.io/api",
        allowed_hosts=["search.censys.io"],
        documentation_url="https://search.censys.io/api",
        enabled=True,
        auth_scheme=AuthScheme.BASIC_AUTH,
        credential_fields=["api_id", "api_secret"],
        env_var_hints=["RECONX_EXT_CENSYS_CREDENTIALS", "CENSYS_API_ID"],
        requires_credentials=True,
        suitability=ProviderSuitability.REQUIRES_CREDENTIALS,
        capabilities=[
            _cap(QueryType.HOST_ASSETS, "/v2/hosts/{ip}"),
            _cap(QueryType.IP_LOOKUP, "/v2/hosts/{ip}"),
            _cap(QueryType.CT_LOGS, "/v2/certificates/search", pag=True),
        ],
        supported_query_types=[QueryType.HOST_ASSETS, QueryType.IP_LOOKUP, QueryType.CT_LOGS],
        default_rpm_limit=30,
        rate_limit_notes="25 RPS IP leaky bucket (HTTP 503); tier concurrency cap returns HTTP 429.",
        free_tier_notes="Starter free accounts support bounded concurrency (1 req); paid scales concurrency.",
        default_cache_ttl_seconds=43200,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        sf = secret_fields or {}
        headers = {"Authorization": self._basic_auth_header(sf.get("api_id", ""), sf.get("api_secret", "")), "Accept": "application/json"}
        if query_type == QueryType.CT_LOGS:
            url = self._safe_url(f"https://search.censys.io/api/v2/certificates/search?q={quote(identifier)}&per_page={min(50, page_size)}")
        else:
            url = self._safe_url(f"https://search.censys.io/api/v2/hosts/{quote(identifier)}")
        return ProviderHttpRequest("GET", url, headers=headers)

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        res = (parsed_payload or {}).get("result", parsed_payload) if isinstance(parsed_payload, dict) else {}
        if not isinstance(res, dict):
            return []
        hits = res.get("hits") if "hits" in res else ([res] if res.get("ip") else [])
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(h.get("ip") or h.get("fingerprint_sha256") or query_identifier),
                attributes={"autonomous_system": h.get("autonomous_system"), "services": [s.get("port") for s in (h.get("services") or []) if isinstance(s, dict)], "names": h.get("names")},
                observed_at=_now_parse(h.get("last_updated_at")),
            )
            for h in (hits or [])[:max_results]
            if isinstance(h, dict)
        ]


class VirusTotalAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="virustotal",
        display_name="VirusTotal API v3",
        vendor="Google / Chronicle",
        primary_category=ProviderCategory.REPUTATION_THREAT,
        secondary_categories=[ProviderCategory.DOMAIN_SUBDOMAIN, ProviderCategory.DNS_INTELLIGENCE],
        adapter_id="virustotal",
        api_version="v3",
        base_url="https://www.virustotal.com/api/v3",
        allowed_hosts=["www.virustotal.com"],
        documentation_url="https://docs.virustotal.com/reference/overview",
        enabled=True,
        auth_scheme=AuthScheme.HEADER_KEY,
        credential_fields=["api_key"],
        env_var_hints=["RECONX_EXT_VIRUSTOTAL_KEY", "VT_API_KEY", "VIRUSTOTAL_API_KEY"],
        requires_credentials=True,
        suitability=ProviderSuitability.REQUIRES_CREDENTIALS,
        capabilities=[
            _cap(QueryType.REPUTATION, "/domains/{domain}"),
            _cap(QueryType.DOMAIN_INFO, "/domains/{domain}"),
            _cap(QueryType.IP_LOOKUP, "/ip_addresses/{ip}"),
            _cap(QueryType.URL_SCAN_SUBMIT, "/urls", "POST", disc=True),
        ],
        supported_query_types=[QueryType.REPUTATION, QueryType.DOMAIN_INFO, QueryType.IP_LOOKUP, QueryType.URL_SCAN_SUBMIT],
        default_rpm_limit=4,
        default_daily_limit=500,
        rate_limit_notes="Public/Free tier: strictly 4 requests/min and 500 requests/day.",
        free_tier_notes="Free public key; commercial tiers for higher limits.",
        retention_policy=CacheRetentionPolicy.STANDARD_TTL,
        default_cache_ttl_seconds=21600,
        limitations="Vendor detections/reputation are third-party verdicts and NEVER proof of target compromise.",
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        headers = {"x-apikey": (secret_fields or {}).get("api_key", ""), "Accept": "application/json"}
        if query_type == QueryType.URL_SCAN_SUBMIT:
            return ProviderHttpRequest("POST", self._safe_url("https://www.virustotal.com/api/v3/urls"), headers=headers, data_body={"url": identifier})
        if query_type == QueryType.IP_LOOKUP or ("." in identifier and identifier.replace(".", "").isdigit()):
            ep = f"https://www.virustotal.com/api/v3/ip_addresses/{identifier}"
        elif "://" in identifier:
            uid = base64.urlsafe_b64encode(identifier.encode("utf-8")).decode("ascii").rstrip("=")
            ep = f"https://www.virustotal.com/api/v3/urls/{uid}"
        else:
            ep = f"https://www.virustotal.com/api/v3/domains/{identifier}"
        return ProviderHttpRequest("GET", self._safe_url(ep), headers=headers)

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        data = (parsed_payload or {}).get("data", {}) if isinstance(parsed_payload, dict) else {}
        if not isinstance(data, dict) or not data:
            return []
        attrs = data.get("attributes") or {}
        stats = attrs.get("last_analysis_stats") or {}
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(data.get("id") or query_identifier),
                attributes={"last_analysis_stats": stats, "reputation": attrs.get("reputation"), "categories": attrs.get("categories"), "registrar": attrs.get("registrar")},
                conf_raw=f"malicious={stats.get('malicious', 0)}/harmless={stats.get('harmless', 0)}",
                conf_sem="VirusTotal third-party engine detection breakdown (informational reputation verdict only).",
            )
        ]


class AbuseIpdbAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="abuseipdb",
        display_name="AbuseIPDB v2",
        vendor="AbuseIPDB",
        primary_category=ProviderCategory.REPUTATION_THREAT,
        secondary_categories=[ProviderCategory.IP_ASN],
        adapter_id="abuseipdb",
        api_version="v2",
        base_url="https://api.abuseipdb.com/api/v2",
        allowed_hosts=["api.abuseipdb.com"],
        documentation_url="https://docs.abuseipdb.com/#check-endpoint",
        enabled=True,
        auth_scheme=AuthScheme.HEADER_KEY,
        credential_fields=["api_key"],
        env_var_hints=["RECONX_EXT_ABUSEIPDB_KEY", "ABUSEIPDB_API_KEY"],
        requires_credentials=True,
        suitability=ProviderSuitability.REQUIRES_CREDENTIALS,
        capabilities=[_cap(QueryType.REPUTATION, "/check"), _cap(QueryType.IP_LOOKUP, "/check")],
        supported_query_types=[QueryType.REPUTATION, QueryType.IP_LOOKUP],
        default_daily_limit=1000,
        free_tier_notes="Free tier provides daily check quota; read-only `/check` implemented cleanly.",
        default_cache_ttl_seconds=14400,
        limitations="Abuse confidence score measures historical crowd reports and does not equal exploitability.",
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        headers = {"Key": (secret_fields or {}).get("api_key", ""), "Accept": "application/json"}
        url = self._safe_url(f"https://api.abuseipdb.com/api/v2/check?ipAddress={quote(identifier)}&maxAgeInDays=90")
        return ProviderHttpRequest("GET", url, headers=headers)

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        d = (parsed_payload or {}).get("data", {}) if isinstance(parsed_payload, dict) else {}
        if not isinstance(d, dict) or not d:
            return []
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(d.get("ipAddress") or query_identifier),
                attributes={"abuseConfidenceScore": d.get("abuseConfidenceScore"), "isp": d.get("isp"), "usageType": d.get("usageType"), "totalReports": d.get("totalReports"), "countryCode": d.get("countryCode")},
                conf_raw=str(d.get("abuseConfidenceScore")),
                conf_sem="AbuseIPDB percentage [0-100] of reporter abuse confidence over maxAgeInDays.",
            )
        ]


class UrlhausAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="urlhaus",
        display_name="URLhaus (abuse.ch)",
        vendor="abuse.ch",
        primary_category=ProviderCategory.REPUTATION_THREAT,
        adapter_id="urlhaus",
        api_version="v1",
        base_url="https://urlhaus-api.abuse.ch/v1",
        allowed_hosts=["urlhaus-api.abuse.ch"],
        documentation_url="https://urlhaus-api.abuse.ch/",
        enabled=True,
        auth_scheme=AuthScheme.HEADER_KEY,
        credential_fields=["api_key"],
        env_var_hints=["RECONX_EXT_URLHAUS_KEY", "ABUSECH_AUTH_KEY"],
        requires_credentials=True,
        suitability=ProviderSuitability.REQUIRES_CREDENTIALS,
        capabilities=[_cap(QueryType.REPUTATION, "/host/", "POST")],
        supported_query_types=[QueryType.REPUTATION],
        default_rpm_limit=60,
        free_tier_notes="Free with mandatory abuse.ch Auth-Key registration (`Auth-Key` header).",
        default_cache_ttl_seconds=14400,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        headers = {"Auth-Key": (secret_fields or {}).get("api_key", "")}
        if "://" in identifier:
            return ProviderHttpRequest("POST", self._safe_url("https://urlhaus-api.abuse.ch/v1/url/"), headers=headers, data_body={"url": identifier})
        return ProviderHttpRequest("POST", self._safe_url("https://urlhaus-api.abuse.ch/v1/host/"), headers=headers, data_body={"host": identifier})

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        d = parsed_payload if isinstance(parsed_payload, dict) else {}
        if not d:
            return []
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(d.get("host") or query_identifier),
                attributes={"query_status": d.get("query_status"), "url_count": d.get("url_count"), "urls_online": len(d.get("urls") or [])},
                conf_raw=str(d.get("query_status")),
                conf_sem="URLhaus public malware URL index status.",
            )
        ]


class ThreatFoxAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="threatfox",
        display_name="ThreatFox (abuse.ch)",
        vendor="abuse.ch",
        primary_category=ProviderCategory.REPUTATION_THREAT,
        adapter_id="threatfox",
        api_version="v1",
        base_url="https://threatfox-api.abuse.ch/api/v1",
        allowed_hosts=["threatfox-api.abuse.ch"],
        documentation_url="https://threatfox.abuse.ch/api/",
        enabled=True,
        auth_scheme=AuthScheme.HEADER_KEY,
        credential_fields=["api_key"],
        env_var_hints=["RECONX_EXT_THREATFOX_KEY", "ABUSECH_AUTH_KEY"],
        requires_credentials=True,
        suitability=ProviderSuitability.REQUIRES_CREDENTIALS,
        capabilities=[_cap(QueryType.REPUTATION, "/", "POST")],
        supported_query_types=[QueryType.REPUTATION],
        default_rpm_limit=60,
        free_tier_notes="Free with mandatory abuse.ch Auth-Key (`Auth-Key` header).",
        default_cache_ttl_seconds=14400,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        headers = {"Auth-Key": (secret_fields or {}).get("api_key", ""), "Accept": "application/json"}
        return ProviderHttpRequest(
            "POST",
            self._safe_url("https://threatfox-api.abuse.ch/api/v1/"),
            headers=headers,
            json_body={"query": "search_ioc", "search_term": identifier},
        )

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        d = parsed_payload if isinstance(parsed_payload, dict) else {}
        data = d.get("data") if isinstance(d.get("data"), list) else []
        if not data:
            return []
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(r.get("ioc") or query_identifier),
                attributes={"threat_type": r.get("threat_type"), "malware": r.get("malware"), "confidence_level": r.get("confidence_level")},
                conf_raw=str(r.get("confidence_level")),
                conf_sem="ThreatFox reporter IOC confidence level [0-100].",
                observed_at=_now_parse(r.get("first_seen")),
            )
            for r in data[:max_results]
            if isinstance(r, dict)
        ]


def build_operational_adapters() -> List[BaseExternalProviderAdapter]:
    return [
        # Reused ReconX integrations (8)
        CrtshAdapter(),
        AlienVaultOtxBridgeAdapter(),
        UrlscanBridgeAdapter(),
        WaybackBridgeAdapter(),
        CommonCrawlBridgeAdapter(),
        HackerTargetBridgeAdapter(),
        ThreatMinerBridgeAdapter(),
        RdapOrgBridgeAdapter(),
        # New Stage 40 documented adapters (15)
        GoogleDnsAdapter(),
        CloudflareDohAdapter(),
        RipestatAdapter(),
        IpinfoAdapter(),
        Ip2LocationAdapter(),
        CertSpotterAdapter(),
        SecurityTrailsAdapter(),
        WhoisXmlAdapter(),
        DnsDumpsterAdapter(),
        ShodanAdapter(),
        CensysAdapter(),
        VirusTotalAdapter(),
        AbuseIpdbAdapter(),
        UrlhausAdapter(),
        ThreatFoxAdapter(),
    ]


def build_reference_only_profiles() -> List[ProviderProfile]:
    """Evaluated optional/subscription/not-suitable candidates kept disabled until explicitly configured."""
    return [
        ProviderProfile(
            provider_id="maxmind",
            display_name="MaxMind GeoIP2 / GeoLite2",
            vendor="MaxMind",
            primary_category=ProviderCategory.IP_ASN,
            adapter_id="reference_only",
            api_version="v2.1",
            base_url="https://geolite.info",
            allowed_hosts=["geoip.maxmind.com", "geolite.info"],
            documentation_url="https://dev.maxmind.com/geoip/docs/web-services",
            enabled=False,
            auth_scheme=AuthScheme.BASIC_AUTH,
            credential_fields=["account_id", "license_key"],
            requires_credentials=True,
            requires_subscription=True,
            suitability=ProviderSuitability.OPTIONAL,
            limitations="Requires Account ID + License Key; prepaid query credits / GeoLite2 EULA attribution.",
        ),
        ProviderProfile(
            provider_id="zoomeye",
            display_name="ZoomEye API",
            vendor="Knownsec",
            primary_category=ProviderCategory.INTERNET_ASSET,
            adapter_id="reference_only",
            api_version="v1",
            base_url="https://api.zoomeye.ai",
            allowed_hosts=["api.zoomeye.ai"],
            documentation_url="https://www.zoomeye.ai/doc",
            enabled=False,
            auth_scheme=AuthScheme.HEADER_KEY,
            credential_fields=["api_key"],
            requires_credentials=True,
            requires_subscription=True,
            suitability=ProviderSuitability.REQUIRES_SUBSCRIPTION,
            limitations="Point-based quota system (`ZoomEye Points`, 1-2 RPS).",
        ),
        ProviderProfile(
            provider_id="fofa",
            display_name="FOFA API v1",
            vendor="BAIMAOHUI / FOFA",
            primary_category=ProviderCategory.INTERNET_ASSET,
            adapter_id="reference_only",
            api_version="v1",
            base_url="https://fofa.info/api/v1",
            allowed_hosts=["fofa.info"],
            documentation_url="https://fofa.info/api",
            enabled=False,
            auth_scheme=AuthScheme.MULTI_FIELD,
            credential_fields=["email", "api_key"],
            requires_credentials=True,
            requires_subscription=True,
            suitability=ProviderSuitability.REQUIRES_SUBSCRIPTION,
            limitations="Programmatic API access requires paid F-coin / Professional membership.",
        ),
        ProviderProfile(
            provider_id="domaintools",
            display_name="DomainTools Enterprise API",
            vendor="DomainTools",
            primary_category=ProviderCategory.DOMAIN_SUBDOMAIN,
            adapter_id="reference_only",
            api_version="enterprise",
            base_url="https://api.domaintools.com",
            allowed_hosts=["api.domaintools.com"],
            documentation_url="https://www.domaintools.com/resources/api-documentation/",
            enabled=False,
            auth_scheme=AuthScheme.HEADER_KEY,
            credential_fields=["api_key"],
            requires_credentials=True,
            requires_subscription=True,
            suitability=ProviderSuitability.NOT_SUITABLE,
            limitations="Enterprise contract pricing only; lower accounts restricted to web UI.",
        ),
        ProviderProfile(
            provider_id="bgpview",
            display_name="BGPView API (Deprecated / Unstable)",
            vendor="BGPView",
            primary_category=ProviderCategory.IP_ASN,
            adapter_id="reference_only",
            api_version="v1-legacy",
            base_url="https://api.bgpview.io",
            allowed_hosts=["api.bgpview.io"],
            documentation_url="https://bgpview.docs.apiary.io/",
            enabled=False,
            auth_scheme=AuthScheme.NONE,
            requires_credentials=False,
            suitability=ProviderSuitability.NOT_SUITABLE,
            limitations="Ecosystem deprecation & uptime instability; use `ripestat` cleanly instead.",
        ),
    ]
