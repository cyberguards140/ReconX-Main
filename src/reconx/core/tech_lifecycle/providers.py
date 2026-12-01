"""
ReconX Stage 41 — External Lifecycle Intelligence Adapters (Built Directly on Stage 40 Architecture).

Reuses Stage 40's `BaseExternalProviderAdapter`, `external_provider_registry`, `LocalSecretVault`,
`QuotaRateLimitManager`, `ExternalIntelCache`, and SSRF URL allowlists rather than building a second
parallel external provider framework.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote

from reconx.core.external_intel.executor import _default_httpx_fetch, HttpFetcherCallable
from reconx.core.external_intel.models import (
    AuthScheme,
    CacheRetentionPolicy,
    ExternalIntelResult,
    ProviderCapabilitySpec,
    ProviderCategory,
    ProviderHealthState,
    ProviderProfile,
    ProviderSuitability,
    QueryType,
)
from reconx.core.external_intel.providers.base import BaseExternalProviderAdapter, ProviderHttpRequest
from reconx.core.external_intel.providers.registry import ExternalProviderRegistry, external_provider_registry
from reconx.core.external_intel.quota import QuotaRateLimitManager
from reconx.core.external_intel.secrets_vault import LocalSecretVault
from reconx.core.external_intel.security import redact_secrets_from_text
from reconx.core.tech_lifecycle.models import (
    DataFreshnessClass,
    DateConfidenceLevel,
    LifecyclePolicyBranch,
    LifecycleStatus,
    ReleaseChannel,
    ReleaseHistoryRecord,
)


def _tl_cap(ep: str, desc: str) -> ProviderCapabilitySpec:
    return ProviderCapabilitySpec(
        query_type=QueryType.TECH_LOOKUP,
        endpoint_path=ep,
        http_method="GET",
        supports_pagination=False,
        estimated_credit_cost=1,
        description=desc,
    )


class EndoflifeDateAdapter(BaseExternalProviderAdapter):
    """endoflife.date v1 public API adapter (MIT licensed open EOL dataset, no key required)."""

    profile = ProviderProfile(
        provider_id="endoflife_date",
        display_name="endoflife.date API v1",
        vendor="endoflife.date Community",
        primary_category=ProviderCategory.TECHNOLOGY_INFRA,
        adapter_id="endoflife_date",
        api_version="v1",
        base_url="https://endoflife.date/api/v1",
        allowed_hosts=["endoflife.date"],
        documentation_url="https://endoflife.date/docs/api/v1/",
        enabled=True,
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.RECOMMENDED,
        capabilities=[_tl_cap("/products/{product}", "Retrieve normalized product lifecycle cycles & support dates.")],
        supported_query_types=[QueryType.TECH_LOOKUP],
        default_rpm_limit=30,
        rate_limit_notes="Public anonymous API without published quota keys; apply polite client pacing.",
        free_tier_notes="Open MIT dataset; Wikipedia-derived descriptions CC BY-SA 3.0.",
        default_cache_ttl_seconds=86400,
        limitations="Community-curated schedule; always verify critical enterprise decisions against primary vendor notices.",
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        slug = quote(identifier.strip().lower(), safe="-_")
        url = self._safe_url(f"https://endoflife.date/api/v1/products/{slug}")
        return ProviderHttpRequest("GET", url, headers={"Accept": "application/json", "User-Agent": "ReconX-Stage41/1.0"})

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        res_obj = (parsed_payload or {}).get("result") if isinstance(parsed_payload, dict) else None
        if not isinstance(res_obj, dict):
            return []
        releases = res_obj.get("releases") or []
        out: List[ExternalIntelResult] = []
        for rel in releases[:max_results]:
            if not isinstance(rel, dict) or not rel.get("name"):
                continue
            lat = rel.get("latest") or {}
            out.append(
                self._make_result(
                    session_id=session_id,
                    query_type=query_type,
                    query_identifier=query_identifier,
                    normalized_entity=f"{query_identifier}:{rel['name']}",
                    attributes={
                        "cycle": str(rel["name"]),
                        "releaseDate": rel.get("releaseDate"),
                        "isEol": rel.get("isEol"),
                        "eolFrom": rel.get("eolFrom"),
                        "isMaintained": rel.get("isMaintained"),
                        "isEoas": rel.get("isEoas"),
                        "eoasFrom": rel.get("eoasFrom"),
                        "isLts": rel.get("isLts"),
                        "latest_name": lat.get("name") if isinstance(lat, dict) else None,
                        "latest_date": lat.get("releaseDate") if isinstance(lat, dict) else None,
                    },
                    conf_raw="v1_cycle",
                    conf_sem="endoflife.date API v1 release cycle status (community-curated MIT dataset).",
                    source_url=f"https://endoflife.date/{query_identifier}",
                )
            )
        return out


class GitHubReleasesAdapter(BaseExternalProviderAdapter):
    """GitHub REST API `/repos/{owner}/{repo}/releases` (60/hr unauth, 5,000/hr PAT via Stage 40 vault)."""

    profile = ProviderProfile(
        provider_id="github_releases",
        display_name="GitHub Releases API",
        vendor="GitHub",
        primary_category=ProviderCategory.TECHNOLOGY_INFRA,
        adapter_id="github_releases",
        api_version="2022-11-28",
        base_url="https://api.github.com",
        allowed_hosts=["api.github.com"],
        documentation_url="https://docs.github.com/en/rest/releases/releases",
        enabled=True,
        auth_scheme=AuthScheme.BEARER_TOKEN,
        credential_fields=["api_key"],
        env_var_hints=["RECONX_EXT_GITHUB_TOKEN", "GITHUB_TOKEN"],
        requires_credentials=False,
        suitability=ProviderSuitability.RECOMMENDED,
        capabilities=[_tl_cap("/repos/{owner}/{repo}/releases", "List upstream open-source project releases & tags.")],
        supported_query_types=[QueryType.TECH_LOOKUP],
        default_rpm_limit=30,
        rate_limit_notes="60 requests/hr unauthenticated per IP; 5,000 requests/hr authenticated via Bearer token.",
        default_cache_ttl_seconds=21600,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "ReconX-Stage41/1.0"}
        tok = (secret_fields or {}).get("api_key", "")
        if tok:
            headers["Authorization"] = f"Bearer {tok}"
        clean_repo = identifier.strip().strip("/")
        url = self._safe_url(f"https://api.github.com/repos/{clean_repo}/releases?per_page=20&page={page}")
        return ProviderHttpRequest("GET", url, headers=headers)

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        rows = parsed_payload if isinstance(parsed_payload, list) else []
        out: List[ExternalIntelResult] = []
        for item in rows[:max_results]:
            if not isinstance(item, dict) or item.get("draft"):
                continue
            tag = str(item.get("tag_name") or "").strip()
            if not tag:
                continue
            out.append(
                self._make_result(
                    session_id=session_id,
                    query_type=query_type,
                    query_identifier=query_identifier,
                    normalized_entity=tag.lstrip("v"),
                    attributes={
                        "tag_name": tag,
                        "prerelease": bool(item.get("prerelease", False)),
                        "published_at": str(item.get("published_at") or "")[:10],
                        "html_url": item.get("html_url"),
                    },
                    conf_raw="official_repo_release",
                    conf_sem="Official source repository release tag; does not directly establish branch EOL dates.",
                    source_url=item.get("html_url"),
                )
            )
        return out


class NodejsDistAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="nodejs_dist",
        display_name="Node.js Official Distribution Index",
        vendor="OpenJS Foundation",
        primary_category=ProviderCategory.TECHNOLOGY_INFRA,
        adapter_id="nodejs_dist",
        api_version="json",
        base_url="https://nodejs.org",
        allowed_hosts=["nodejs.org"],
        documentation_url="https://nodejs.org/dist/index.json",
        enabled=True,
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.RECOMMENDED,
        capabilities=[_tl_cap("/dist/index.json", "Official Node.js release & LTS metadata feed.")],
        supported_query_types=[QueryType.TECH_LOOKUP],
        default_rpm_limit=20,
        default_cache_ttl_seconds=21600,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        return ProviderHttpRequest("GET", self._safe_url("https://nodejs.org/dist/index.json"), headers={"Accept": "application/json"})

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        rows = parsed_payload if isinstance(parsed_payload, list) else []
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(r.get("version", "")).lstrip("v"),
                attributes={"date": r.get("date"), "lts": r.get("lts"), "security": bool(r.get("security", False))},
                conf_raw="official_vendor_index",
                conf_sem="Official Node.js distribution release metadata.",
                source_url="https://nodejs.org/dist/index.json",
            )
            for r in rows[:max_results]
            if isinstance(r, dict) and r.get("version")
        ]


class PyPiJsonAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="pypi_json",
        display_name="PyPI Package JSON API",
        vendor="Python Packaging Authority",
        primary_category=ProviderCategory.TECHNOLOGY_INFRA,
        adapter_id="pypi_json",
        api_version="json-v1",
        base_url="https://pypi.org",
        allowed_hosts=["pypi.org"],
        documentation_url="https://docs.pypi.org/api/json/",
        enabled=True,
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.RECOMMENDED,
        capabilities=[_tl_cap("/pypi/{pkg}/json", "Official Python package release versions & yanked status.")],
        supported_query_types=[QueryType.TECH_LOOKUP],
        default_rpm_limit=30,
        rate_limit_notes="Descriptive User-Agent required cleanly per PyPI API docs.",
        default_cache_ttl_seconds=21600,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        pkg = quote(identifier.strip(), safe="-_.")
        return ProviderHttpRequest(
            "GET",
            self._safe_url(f"https://pypi.org/pypi/{pkg}/json"),
            headers={"Accept": "application/json", "User-Agent": "ReconX-Stage41/1.0 (local-research)"},
        )

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        info = (parsed_payload or {}).get("info") if isinstance(parsed_payload, dict) else None
        if not isinstance(info, dict) or not info.get("version"):
            return []
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(info["version"]),
                attributes={"package": info.get("name"), "latest_version": info.get("version"), "yanked": bool(info.get("yanked", False))},
                conf_raw="package_registry_latest",
                conf_sem="PyPI registry latest uploaded package version; verify production LTS branch policies separately.",
                source_url=info.get("package_url"),
            )
        ]


class NpmRegistryAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="npm_registry",
        display_name="npm Public Registry API",
        vendor="npm / GitHub",
        primary_category=ProviderCategory.TECHNOLOGY_INFRA,
        adapter_id="npm_registry",
        api_version="v1",
        base_url="https://registry.npmjs.org",
        allowed_hosts=["registry.npmjs.org"],
        documentation_url="https://github.com/npm/registry/blob/main/docs/REGISTRY-API.md",
        enabled=True,
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.OPTIONAL,
        capabilities=[_tl_cap("/{pkg}", "Read package dist-tags (`latest`, `lts`) & version release times.")],
        supported_query_types=[QueryType.TECH_LOOKUP],
        default_rpm_limit=15,
        rate_limit_notes="Public registry enforces HTTP 429 burst throttling.",
        default_cache_ttl_seconds=21600,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        pkg = quote(identifier.strip(), safe="@/-_.")
        return ProviderHttpRequest("GET", self._safe_url(f"https://registry.npmjs.org/{pkg}"), headers={"Accept": "application/json"})

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        d = parsed_payload if isinstance(parsed_payload, dict) else {}
        tags = d.get("dist-tags") or {}
        if not isinstance(tags, dict) or not tags.get("latest"):
            return []
        times = d.get("time") or {}
        lat = str(tags["latest"])
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=lat,
                attributes={"dist_tags": tags, "release_date": str(times.get(lat) or "")[:10]},
                conf_raw="npm_dist_tag",
                conf_sem="npm registry dist-tag latest; package-registry releases may include breaking major lines.",
                source_url=f"https://www.npmjs.com/package/{query_identifier}",
            )
        ]


class PythonDevguideAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="python_devguide",
        display_name="Python Devguide / PEP Release Cycle",
        vendor="Python Software Foundation",
        primary_category=ProviderCategory.TECHNOLOGY_INFRA,
        adapter_id="python_devguide",
        api_version="json",
        base_url="https://peps.python.org",
        allowed_hosts=["peps.python.org"],
        documentation_url="https://devguide.python.org/versions/",
        enabled=True,
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.RECOMMENDED,
        capabilities=[_tl_cap("/api/release-cycle.json", "Official CPython branch lifecycle schedule.")],
        supported_query_types=[QueryType.TECH_LOOKUP],
        default_rpm_limit=15,
        default_cache_ttl_seconds=86400,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        return ProviderHttpRequest("GET", self._safe_url("https://peps.python.org/api/release-cycle.json"), headers={"Accept": "application/json"})

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        d = parsed_payload if isinstance(parsed_payload, dict) else {}
        out: List[ExternalIntelResult] = []
        for branch, info in list(d.items())[:max_results]:
            if not isinstance(info, dict):
                continue
            out.append(
                self._make_result(
                    session_id=session_id,
                    query_type=query_type,
                    query_identifier=query_identifier,
                    normalized_entity=f"python:{branch}",
                    attributes={
                        "cycle": str(branch),
                        "status": info.get("status"),
                        "first_release": info.get("first_release"),
                        "end_of_life": info.get("end_of_life"),
                    },
                    conf_raw="official_psf_schedule",
                    conf_sem="Official CPython PEP/devguide lifecycle branch table.",
                    source_url="https://devguide.python.org/versions/",
                )
            )
        return out


class PhpReleasesAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="php_releases",
        display_name="PHP Official Releases JSON",
        vendor="The PHP Group",
        primary_category=ProviderCategory.TECHNOLOGY_INFRA,
        adapter_id="php_releases",
        api_version="json",
        base_url="https://www.php.net",
        allowed_hosts=["www.php.net"],
        documentation_url="https://www.php.net/supported-versions.php",
        enabled=True,
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.RECOMMENDED,
        capabilities=[_tl_cap("/releases/?json&max=100", "Official PHP active/latest release metadata.")],
        supported_query_types=[QueryType.TECH_LOOKUP],
        default_rpm_limit=15,
        default_cache_ttl_seconds=21600,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        return ProviderHttpRequest("GET", self._safe_url("https://www.php.net/releases/?json&max=100"), headers={"Accept": "application/json"})

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        d = parsed_payload if isinstance(parsed_payload, dict) else {}
        out: List[ExternalIntelResult] = []
        for maj_key, info in list(d.items())[:max_results]:
            if not isinstance(info, dict) or not info.get("version"):
                continue
            out.append(
                self._make_result(
                    session_id=session_id,
                    query_type=query_type,
                    query_identifier=query_identifier,
                    normalized_entity=str(info["version"]),
                    attributes={"major_branch": maj_key, "version": info["version"], "date": info.get("date")},
                    conf_raw="official_php_feed",
                    conf_sem="Official PHP.net latest branch release feed.",
                    source_url="https://www.php.net/supported-versions.php",
                )
            )
        return out


STAGE41_LIFECYCLE_ADAPTERS = (
    EndoflifeDateAdapter,
    GitHubReleasesAdapter,
    NodejsDistAdapter,
    PyPiJsonAdapter,
    NpmRegistryAdapter,
    PythonDevguideAdapter,
    PhpReleasesAdapter,
)


def register_stage41_lifecycle_providers(registry: Optional[ExternalProviderRegistry] = None) -> List[str]:
    """Register all Stage 41 lifecycle adapters directly onto Stage 40's provider registry."""
    target_reg = registry or external_provider_registry
    ids: List[str] = []
    for cls in STAGE41_LIFECYCLE_ADAPTERS:
        inst = cls()
        target_reg.register_adapter(inst)
        ids.append(inst.profile.provider_id)
    return ids


async def fetch_external_lifecycle_data(
    *,
    provider_id: str,
    product_id: str,
    identifier: str,
    registry: ExternalProviderRegistry,
    vault: LocalSecretVault,
    quota_mgr: QuotaRateLimitManager,
    http_fetcher: Optional[HttpFetcherCallable] = None,
    timeout_sec: float = 10.0,
    max_bytes: int = 2_097_152,
) -> Tuple[List[LifecyclePolicyBranch], List[ReleaseHistoryRecord], Optional[str]]:
    """
    Execute single external lifecycle provider lookup safely through Stage 40 security & quota checks.
    Returns (policies, releases, error_or_none).
    """
    adapter = registry.get_adapter(provider_id)
    prof = registry.get_profile(provider_id)
    if not adapter or not prof:
        return [], [], f"Provider '{provider_id}' not registered."
    if not prof.enabled:
        return [], [], f"Provider '{provider_id}' is disabled."

    quota_mgr.ensure_provider(provider_id, rpm_limit=prof.default_rpm_limit, daily_limit=prof.default_daily_limit)
    ok_q, q_err = quota_mgr.can_execute(provider_id, cost=1, respect_limits=True)
    if not ok_q:
        return [], [], q_err

    secret_fields, _ = vault.resolve_secret_fields(provider_id)
    secrets_list = list(secret_fields.values()) if secret_fields else []
    req = adapter.build_request(QueryType.TECH_LOOKUP, identifier, secret_fields=secret_fields)
    quota_mgr.record_request_attempt(provider_id, cost=1)

    try:
        if http_fetcher is not None:
            res = http_fetcher(provider_id, req, timeout_sec, max_bytes)
            if asyncio.iscoroutine(res):
                st, hdrs, body = await res
            else:
                st, hdrs, body = res
        else:
            st, hdrs, body = await _default_httpx_fetch(provider_id, req, timeout_sec, max_bytes)

        if st in (401, 403):
            registry.mark_health(provider_id, ProviderHealthState.AUTHENTICATION_FAILED, error=f"HTTP {st}")
            quota_mgr.record_failure(provider_id, status_code=st, headers=hdrs or {}, enable_circuit_breaker=False)
            return [], [], f"Authentication failed for {provider_id} (HTTP {st})"
        if st == 429:
            registry.mark_health(provider_id, ProviderHealthState.RATE_LIMITED, error="HTTP 429")
            quota_mgr.record_failure(provider_id, status_code=429, headers=hdrs or {})
            return [], [], f"Rate limited by {provider_id} (HTTP 429)"
        if st >= 400:
            registry.mark_health(provider_id, ProviderHealthState.UNAVAILABLE, error=f"HTTP {st}")
            quota_mgr.record_failure(provider_id, status_code=st, headers=hdrs or {})
            return [], [], f"HTTP {st} from {provider_id}"

        parsed = adapter.parse_response(body, st)
        registry.mark_health(provider_id, ProviderHealthState.HEALTHY)
        quota_mgr.record_success(provider_id, hdrs or {})
    except Exception as exc:
        msg = redact_secrets_from_text(str(exc), secrets_list)
        registry.mark_health(provider_id, ProviderHealthState.UNAVAILABLE, error=msg)
        quota_mgr.record_failure(provider_id)
        return [], [], msg

    norm = adapter.normalize_results(parsed, query_type=QueryType.TECH_LOOKUP, query_identifier=identifier, session_id="tl-ext")
    policies: List[LifecyclePolicyBranch] = []
    releases: List[ReleaseHistoryRecord] = []
    now = datetime.now(timezone.utc)

    for r in norm:
        a = r.attributes or {}
        if provider_id == "endoflife_date" and a.get("cycle"):
            st_l = (
                LifecycleStatus.END_OF_LIFE
                if a.get("isEol") is True
                else (LifecycleStatus.MAINTENANCE_ONLY if a.get("isEoas") is True else LifecycleStatus.SUPPORTED)
            )
            policies.append(
                LifecyclePolicyBranch(
                    policy_id=f"tlp-eol-{product_id}-{a['cycle']}",
                    product_id=product_id,
                    branch_cycle=str(a["cycle"]),
                    lifecycle_status=st_l,
                    initial_release_date=a.get("releaseDate"),
                    standard_support_end=a.get("eoasFrom"),
                    security_support_end=a.get("eolFrom"),
                    eol_effective_date=a.get("eolFrom"),
                    latest_branch_release=a.get("latest_name"),
                    latest_release_date=a.get("latest_date"),
                    date_confidence=DateConfidenceLevel.PROVIDER_REPORTED,
                    date_source="endoflife_date",
                    vendor_terminology="LTS" if a.get("isLts") else "endoflife_date_v1",
                    freshness_class=DataFreshnessClass.LIFECYCLE_POLICY,
                    collected_at=now,
                )
            )
            if a.get("latest_name"):
                releases.append(
                    ReleaseHistoryRecord(
                        product_id=product_id,
                        version_str=str(a["latest_name"]),
                        release_date=a.get("latest_date"),
                        branch=str(a["cycle"]),
                        source_name="endoflife_date",
                        source_url=r.source_url,
                        confidence_level=DateConfidenceLevel.PROVIDER_REPORTED,
                        collected_at=now,
                    )
                )
        elif provider_id == "python_devguide" and a.get("cycle"):
            st_map = {
                "end-of-life": LifecycleStatus.END_OF_LIFE,
                "security": LifecycleStatus.SECURITY_MAINTENANCE_ONLY,
                "bugfix": LifecycleStatus.SUPPORTED,
                "prerelease": LifecycleStatus.CURRENT,
                "feature": LifecycleStatus.CURRENT,
            }
            policies.append(
                LifecyclePolicyBranch(
                    policy_id=f"tlp-pydev-{product_id}-{a['cycle']}",
                    product_id=product_id,
                    branch_cycle=str(a["cycle"]),
                    lifecycle_status=st_map.get(str(a.get("status") or "").lower(), LifecycleStatus.UNKNOWN),
                    initial_release_date=a.get("first_release"),
                    security_support_end=a.get("end_of_life"),
                    eol_effective_date=a.get("end_of_life"),
                    date_confidence=DateConfidenceLevel.OFFICIALLY_ANNOUNCED,
                    date_source="python_devguide",
                    vendor_terminology=str(a.get("status") or "devguide"),
                    freshness_class=DataFreshnessClass.LIFECYCLE_POLICY,
                    collected_at=now,
                )
            )
        else:
            ver = r.normalized_entity
            ch = ReleaseChannel.PREVIEW if a.get("prerelease") else (ReleaseChannel.LTS if a.get("lts") else ReleaseChannel.STABLE)
            releases.append(
                ReleaseHistoryRecord(
                    product_id=product_id,
                    version_str=ver,
                    channel=ch,
                    release_date=a.get("published_at") or a.get("release_date") or a.get("date"),
                    source_name=provider_id,
                    source_url=r.source_url,
                    confidence_level=DateConfidenceLevel.OFFICIALLY_ANNOUNCED,
                    collected_at=now,
                )
            )

    return policies, releases, None
