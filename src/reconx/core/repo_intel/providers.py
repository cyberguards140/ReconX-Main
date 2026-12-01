"""
ReconX Stage 47 — Stage 40-Integrated Public Repository & Package Registry Metadata Providers.

Supports ONLY public unauthenticated (or user-scoped public) read-only metadata endpoints:
- github_public (api.github.com/repos/{owner}/{repo})
- gitlab_public (gitlab.com/api/v4/projects/{url_encoded_path})
- bitbucket_public (api.bitbucket.org/2.0/repositories/{workspace}/{repo_slug})
- codeberg_public (codeberg.org/api/v1/repos/{owner}/{repo})
- pypi_json (pypi.org/pypi/{package}/json)
- npm_registry (registry.npmjs.org/{package})

Strictly enforces SSRF validation, Stage 40 rate-limit/cache reuse, private repo isolation
(401/403/404 -> PRIVATE_OR_INACCESSIBLE without auth bypass), and zero secret transmission.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, Optional

from reconx.core.external_intel.cache import ExternalIntelCache
from reconx.core.external_intel.models import (
    AuthScheme,
    ExternalIntelResult,
    ProviderCapabilitySpec,
    ProviderCategory,
    ProviderProfile,
    ProviderSuitability,
    QueryType,
)
from reconx.core.external_intel.providers.adapters import BaseExternalProviderAdapter, ProviderHttpRequest
from reconx.core.external_intel.providers.registry import ExternalProviderRegistry, external_provider_registry
from reconx.core.external_intel.quota import QuotaRateLimitManager
from reconx.core.repo_intel.models import (
    Ecosystem,
    RepoPlatform,
    RepoVisibility,
    RepositoryRecord,
    VerificationState,
    utc_now,
)
from reconx.core.repo_intel.security import SecretSafeRedactor, UrlSsrfGuard


def _repo_cap(qtype: QueryType, ep: str) -> ProviderCapabilitySpec:
    return ProviderCapabilitySpec(
        query_type=qtype,
        endpoint_path=ep,
        http_method="GET",
        supports_pagination=False,
    )


class GitHubPublicRepoAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="github_public",
        display_name="GitHub Public Repository API",
        vendor="GitHub",
        primary_category=ProviderCategory.TECHNOLOGY_INFRA,
        secondary_categories=[ProviderCategory.DOMAIN_SUBDOMAIN],
        adapter_id="github_public",
        api_version="v3",
        base_url="https://api.github.com",
        allowed_hosts=["api.github.com"],
        documentation_url="https://docs.github.com/rest/repos/repos#get-a-repository",
        enabled=True,
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.RECOMMENDED,
        capabilities=[_repo_cap(QueryType.TECH_LOOKUP, "/repos/{owner}/{repo}")],
        supported_query_types=[QueryType.TECH_LOOKUP, QueryType.DOMAIN_INFO],
        default_rpm_limit=30,
        rate_limit_notes="60 req/hr unauthenticated IP quota; read-only public repos only.",
        default_cache_ttl_seconds=3600,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        clean_id = identifier.strip().strip("/")
        url = self._safe_url(f"https://api.github.com/repos/{clean_id}")
        return ProviderHttpRequest("GET", url, headers={"Accept": "application/vnd.github+json", "User-Agent": "ReconX-Stage47/1.0"})

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        if not isinstance(parsed_payload, dict) or not parsed_payload.get("full_name"):
            return []
        lic = (parsed_payload.get("license") or {}).get("spdx_id") if isinstance(parsed_payload.get("license"), dict) else None
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(parsed_payload["full_name"]).lower(),
                attributes={
                    "visibility": "private" if parsed_payload.get("private") else "public",
                    "default_branch": parsed_payload.get("default_branch"),
                    "description": SecretSafeRedactor.redact_text(str(parsed_payload.get("description") or "")),
                    "language": parsed_payload.get("language"),
                    "license_spdx": lic,
                    "is_fork": bool(parsed_payload.get("fork", False)),
                    "stars": parsed_payload.get("stargazers_count"),
                    "forks": parsed_payload.get("forks_count"),
                    "archived": bool(parsed_payload.get("archived", False)),
                    "pushed_at": parsed_payload.get("pushed_at"),
                },
                original_ref=str(parsed_payload.get("html_url") or query_identifier),
            )
        ]


class GitLabPublicRepoAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="gitlab_public",
        display_name="GitLab Public Project API",
        vendor="GitLab",
        primary_category=ProviderCategory.TECHNOLOGY_INFRA,
        adapter_id="gitlab_public",
        api_version="v4",
        base_url="https://gitlab.com/api/v4",
        allowed_hosts=["gitlab.com"],
        documentation_url="https://docs.gitlab.com/ee/api/projects.html",
        enabled=True,
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.RECOMMENDED,
        capabilities=[_repo_cap(QueryType.TECH_LOOKUP, "/projects/{url_encoded_path}")],
        supported_query_types=[QueryType.TECH_LOOKUP],
        default_rpm_limit=30,
        rate_limit_notes="Public project metadata only; private projects return 404/403.",
        default_cache_ttl_seconds=3600,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        encoded = urllib.parse.quote(identifier.strip().strip("/"), safe="")
        url = self._safe_url(f"https://gitlab.com/api/v4/projects/{encoded}")
        return ProviderHttpRequest("GET", url, headers={"Accept": "application/json", "User-Agent": "ReconX-Stage47/1.0"})

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        if not isinstance(parsed_payload, dict) or not parsed_payload.get("path_with_namespace"):
            return []
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(parsed_payload["path_with_namespace"]).lower(),
                attributes={
                    "visibility": parsed_payload.get("visibility", "public"),
                    "default_branch": parsed_payload.get("default_branch"),
                    "description": SecretSafeRedactor.redact_text(str(parsed_payload.get("description") or "")),
                    "is_fork": bool(parsed_payload.get("forked_from_project")),
                    "stars": parsed_payload.get("star_count"),
                    "forks": parsed_payload.get("forks_count"),
                    "archived": bool(parsed_payload.get("archived", False)),
                },
                original_ref=str(parsed_payload.get("web_url") or query_identifier),
            )
        ]


class BitbucketPublicRepoAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="bitbucket_public",
        display_name="Bitbucket Public Repository API 2.0",
        vendor="Atlassian",
        primary_category=ProviderCategory.TECHNOLOGY_INFRA,
        adapter_id="bitbucket_public",
        api_version="2.0",
        base_url="https://api.bitbucket.org/2.0",
        allowed_hosts=["api.bitbucket.org"],
        documentation_url="https://developer.atlassian.com/cloud/bitbucket/rest/api-group-repositories/",
        enabled=True,
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.OPTIONAL,
        capabilities=[_repo_cap(QueryType.TECH_LOOKUP, "/repositories/{workspace}/{repo_slug}")],
        supported_query_types=[QueryType.TECH_LOOKUP],
        default_rpm_limit=30,
        default_cache_ttl_seconds=3600,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        clean_id = identifier.strip().strip("/")
        url = self._safe_url(f"https://api.bitbucket.org/2.0/repositories/{clean_id}")
        return ProviderHttpRequest("GET", url, headers={"Accept": "application/json", "User-Agent": "ReconX-Stage47/1.0"})

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        if not isinstance(parsed_payload, dict) or not parsed_payload.get("full_name"):
            return []
        mb = parsed_payload.get("mainbranch") if isinstance(parsed_payload.get("mainbranch"), dict) else {}
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(parsed_payload["full_name"]).lower(),
                attributes={
                    "visibility": "private" if parsed_payload.get("is_private") else "public",
                    "default_branch": mb.get("name"),
                    "description": SecretSafeRedactor.redact_text(str(parsed_payload.get("description") or "")),
                    "language": parsed_payload.get("language"),
                    "is_fork": bool(parsed_payload.get("parent")),
                },
                original_ref=query_identifier,
            )
        ]


class CodebergPublicRepoAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="codeberg_public",
        display_name="Codeberg / Forgejo Public API",
        vendor="Codeberg e.V.",
        primary_category=ProviderCategory.TECHNOLOGY_INFRA,
        adapter_id="codeberg_public",
        api_version="v1",
        base_url="https://codeberg.org/api/v1",
        allowed_hosts=["codeberg.org"],
        documentation_url="https://codeberg.org/api/swagger",
        enabled=True,
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.OPTIONAL,
        capabilities=[_repo_cap(QueryType.TECH_LOOKUP, "/repos/{owner}/{repo}")],
        supported_query_types=[QueryType.TECH_LOOKUP],
        default_rpm_limit=30,
        default_cache_ttl_seconds=3600,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        clean_id = identifier.strip().strip("/")
        url = self._safe_url(f"https://codeberg.org/api/v1/repos/{clean_id}")
        return ProviderHttpRequest("GET", url, headers={"Accept": "application/json", "User-Agent": "ReconX-Stage47/1.0"})

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        if not isinstance(parsed_payload, dict) or not parsed_payload.get("full_name"):
            return []
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(parsed_payload["full_name"]).lower(),
                attributes={
                    "visibility": "private" if parsed_payload.get("private") else "public",
                    "default_branch": parsed_payload.get("default_branch"),
                    "description": SecretSafeRedactor.redact_text(str(parsed_payload.get("description") or "")),
                    "language": parsed_payload.get("language"),
                    "is_fork": bool(parsed_payload.get("fork", False)),
                    "stars": parsed_payload.get("stars_count"),
                    "forks": parsed_payload.get("forks_count"),
                },
                original_ref=str(parsed_payload.get("html_url") or query_identifier),
            )
        ]


class PyPIJsonPackageAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="pypi_json",
        display_name="PyPI Package JSON Registry",
        vendor="Python Software Foundation",
        primary_category=ProviderCategory.TECHNOLOGY_INFRA,
        adapter_id="pypi_json",
        api_version="json-v1",
        base_url="https://pypi.org/pypi",
        allowed_hosts=["pypi.org"],
        documentation_url="https://warehouse.pypa.io/api-reference/json.html",
        enabled=True,
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.RECOMMENDED,
        capabilities=[_repo_cap(QueryType.TECH_LOOKUP, "/{package}/json")],
        supported_query_types=[QueryType.TECH_LOOKUP],
        default_rpm_limit=45,
        default_cache_ttl_seconds=3600,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        pkg = urllib.parse.quote(identifier.strip(), safe="")
        url = self._safe_url(f"https://pypi.org/pypi/{pkg}/json")
        return ProviderHttpRequest("GET", url, headers={"Accept": "application/json", "User-Agent": "ReconX-Stage47/1.0"})

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        info = parsed_payload.get("info") if isinstance(parsed_payload, dict) else None
        if not isinstance(info, dict) or not info.get("name"):
            return []
        urls = info.get("project_urls") if isinstance(info.get("project_urls"), dict) else {}
        src = urls.get("Source") or urls.get("Repository") or urls.get("Homepage") or info.get("home_page")
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(info["name"]).lower(),
                attributes={
                    "ecosystem": Ecosystem.PYPI.value,
                    "latest_version": info.get("version"),
                    "license": info.get("license"),
                    "source_repo_url": src,
                    "summary": SecretSafeRedactor.redact_text(str(info.get("summary") or "")),
                },
                original_ref=str(info.get("package_url") or query_identifier),
            )
        ]


class NpmRegistryPackageAdapter(BaseExternalProviderAdapter):
    profile = ProviderProfile(
        provider_id="npm_registry",
        display_name="npm Registry Public Metadata API",
        vendor="npm / GitHub",
        primary_category=ProviderCategory.TECHNOLOGY_INFRA,
        adapter_id="npm_registry",
        api_version="v1",
        base_url="https://registry.npmjs.org",
        allowed_hosts=["registry.npmjs.org"],
        documentation_url="https://github.com/npm/registry/blob/master/docs/REGISTRY-API.md",
        enabled=True,
        auth_scheme=AuthScheme.NONE,
        requires_credentials=False,
        suitability=ProviderSuitability.RECOMMENDED,
        capabilities=[_repo_cap(QueryType.TECH_LOOKUP, "/{package}")],
        supported_query_types=[QueryType.TECH_LOOKUP],
        default_rpm_limit=45,
        default_cache_ttl_seconds=3600,
    )

    def build_request(self, query_type, identifier, *, secret_fields=None, page=1, page_size=50, config_overrides=None):
        encoded = urllib.parse.quote(identifier.strip(), safe="")
        url = self._safe_url(f"https://registry.npmjs.org/{encoded}")
        return ProviderHttpRequest("GET", url, headers={"Accept": "application/json", "User-Agent": "ReconX-Stage47/1.0"})

    def normalize_results(self, parsed_payload, *, query_type, query_identifier, session_id, max_results=100):
        if not isinstance(parsed_payload, dict) or not parsed_payload.get("name"):
            return []
        dist = parsed_payload.get("dist-tags") if isinstance(parsed_payload.get("dist-tags"), dict) else {}
        repo = parsed_payload.get("repository")
        repo_u = repo.get("url") if isinstance(repo, dict) else (str(repo) if isinstance(repo, str) else None)
        return [
            self._make_result(
                session_id=session_id,
                query_type=query_type,
                query_identifier=query_identifier,
                normalized_entity=str(parsed_payload["name"]),
                attributes={
                    "ecosystem": Ecosystem.NPM.value,
                    "latest_version": dist.get("latest"),
                    "license": parsed_payload.get("license"),
                    "source_repo_url": repo_u,
                    "description": SecretSafeRedactor.redact_text(str(parsed_payload.get("description") or "")),
                },
                original_ref=query_identifier,
            )
        ]


STAGE47_PROVIDER_ADAPTERS: Dict[str, BaseExternalProviderAdapter] = {
    "github_public": GitHubPublicRepoAdapter(),
    "gitlab_public": GitLabPublicRepoAdapter(),
    "bitbucket_public": BitbucketPublicRepoAdapter(),
    "codeberg_public": CodebergPublicRepoAdapter(),
    "pypi_json": PyPIJsonPackageAdapter(),
    "npm_registry": NpmRegistryPackageAdapter(),
}


def ensure_stage47_providers_registered(register_globally: bool = False) -> Dict[str, ProviderProfile]:
    """Return Stage 47 public provider profiles; optionally register onto global Stage 40 registry."""
    registered: Dict[str, ProviderProfile] = {}
    for pid, adapter in STAGE47_PROVIDER_ADAPTERS.items():
        if register_globally and external_provider_registry.get_profile(pid) is None:
            external_provider_registry.register_adapter(adapter)
        registered[pid] = adapter.profile
    return registered


def _default_http_get(url: str, headers: Dict[str, str], timeout: int) -> tuple[int, str]:
    UrlSsrfGuard.validate_fetch_url(url)
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(2_000_000).decode("utf-8", errors="replace")
            return int(resp.status), raw
    except urllib.error.HTTPError as he:
        return int(he.code), ""


class RepoPublicMetadataEnricher:
    """Enriches public repo & package records via Stage 40 providers with cache, quota, SSRF & private guards."""

    def __init__(
        self,
        *,
        cache: Optional[ExternalIntelCache] = None,
        rate_limiter: Optional[QuotaRateLimitManager] = None,
        http_fetcher: Optional[Callable[[str, Dict[str, str], int], tuple[int, str]]] = None,
    ) -> None:
        self.cache = cache or ExternalIntelCache()
        self.rate_limiter = rate_limiter or QuotaRateLimitManager()
        self.http_fetcher = http_fetcher or _default_http_get

    def _query_adapter(
        self,
        adapter: BaseExternalProviderAdapter,
        identifier: str,
        *,
        timeout: int = 10,
        cache_ttl: int = 3600,
        allow_cache: bool = True,
    ) -> tuple[Optional[ExternalIntelResult], str]:
        pid = adapter.profile.provider_id
        if allow_cache:
            entry, status = self.cache.lookup(pid, QueryType.TECH_LOOKUP, identifier)
            if entry is not None and entry.payload.get("records"):
                return ExternalIntelResult(**entry.payload["records"][0]), f"cached:{status}"

        self.rate_limiter.ensure_provider(pid, rpm_limit=adapter.profile.default_rpm_limit)
        allowed, reason = self.rate_limiter.can_execute(pid)
        if not allowed:
            return None, f"rate_limited:{reason}"

        req = adapter.build_request(QueryType.TECH_LOOKUP, identifier)
        UrlSsrfGuard.validate_fetch_url(req.url, allowed_hosts=set(adapter.profile.allowed_hosts))

        status_code, body = self.http_fetcher(req.url, req.headers, timeout)
        self.rate_limiter.record_request_attempt(pid)
        if status_code in (401, 403, 404):
            # Strict principle: never probe credentials or bypass auth on private/non-existent repos
            return None, f"inaccessible:{status_code}"
        if status_code == 429 or status_code >= 500:
            self.rate_limiter.record_failure(pid, status_code=status_code, cooldown_seconds=30)
            return None, f"provider_error:{status_code}"
        if status_code < 200 or status_code >= 300 or not body:
            return None, f"unexpected_status:{status_code}"

        payload = json.loads(body)
        recs = adapter.normalize_results(
            payload,
            query_type=QueryType.TECH_LOOKUP,
            query_identifier=identifier,
            session_id="stage47_enrich",
        )
        self.rate_limiter.record_success(pid)
        if not recs:
            return None, "empty"
        if allow_cache and cache_ttl > 0:
            self.cache.store(
                pid,
                QueryType.TECH_LOOKUP,
                identifier,
                adapter.profile.primary_category,
                {"records": [recs[0].model_dump(mode="json")]},
                ttl_seconds=cache_ttl,
            )
        return recs[0], "live"

    def enrich_repository(
        self,
        repo: RepositoryRecord,
        *,
        timeout: int = 10,
        cache_ttl: int = 3600,
        allow_cache: bool = True,
    ) -> RepositoryRecord:
        adapter_map = {
            RepoPlatform.GITHUB: "github_public",
            RepoPlatform.GITLAB: "gitlab_public",
            RepoPlatform.BITBUCKET: "bitbucket_public",
            RepoPlatform.CODEBERG: "codeberg_public",
        }
        pid = adapter_map.get(repo.platform)
        if not pid or not repo.namespace or not repo.repo_name:
            return repo
        adapter = STAGE47_PROVIDER_ADAPTERS[pid]
        ident = f"{repo.namespace}/{repo.repo_name}"
        rec, status_note = self._query_adapter(adapter, ident, timeout=timeout, cache_ttl=cache_ttl, allow_cache=allow_cache)
        if status_note.startswith("inaccessible:"):
            repo.visibility = RepoVisibility.PRIVATE_OR_INACCESSIBLE
            repo.verification_state = VerificationState.INACCESSIBLE
            repo.enrichment_provider = pid
            repo.enriched_at = utc_now()
            return repo
        if rec is None:
            return repo

        attrs = rec.attributes or {}
        if attrs.get("visibility") == "private":
            repo.visibility = RepoVisibility.PRIVATE_OR_INACCESSIBLE
            repo.verification_state = VerificationState.INACCESSIBLE
        else:
            repo.visibility = RepoVisibility.PUBLIC_VERIFIED
            repo.verification_state = VerificationState.VERIFIED_PUBLIC
            repo.default_branch = attrs.get("default_branch") or repo.default_branch
            repo.description = attrs.get("description") or repo.description
            repo.language = attrs.get("language") or repo.language
            repo.license_spdx = attrs.get("license_spdx") or repo.license_spdx
            repo.is_fork = bool(attrs.get("is_fork", repo.is_fork))
            repo.public_metadata = SecretSafeRedactor.scrub_dict(attrs)
            repo.confidence_score = max(repo.confidence_score, 0.92)
        repo.enrichment_provider = pid
        repo.enriched_at = utc_now()
        return repo

    def enrich_package_name(
        self,
        ecosystem: Ecosystem,
        package_name: str,
        *,
        timeout: int = 10,
        cache_ttl: int = 3600,
        allow_cache: bool = True,
    ) -> Optional[Dict[str, Any]]:
        if ecosystem == Ecosystem.PYPI:
            rec, _ = self._query_adapter(STAGE47_PROVIDER_ADAPTERS["pypi_json"], package_name, timeout=timeout, cache_ttl=cache_ttl, allow_cache=allow_cache)
            return rec.attributes if rec else None
        if ecosystem == Ecosystem.NPM:
            rec, _ = self._query_adapter(STAGE47_PROVIDER_ADAPTERS["npm_registry"], package_name, timeout=timeout, cache_ttl=cache_ttl, allow_cache=allow_cache)
            return rec.attributes if rec else None
        return None
