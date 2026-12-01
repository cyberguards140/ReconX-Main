"""
ReconX Stage 41 — Vendor & Product Catalogue, Freshness Rules & Universal Parameter Schema (`tech_lifecycle`).
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)
from reconx.core.tech_lifecycle.models import (
    ConfigValueSource,
    DataFreshnessClass,
    DateConfidenceLevel,
    FreshnessRule,
    LifecyclePolicyBranch,
    LifecycleStatus,
    ReleaseChannel,
    ReleaseHistoryRecord,
    ResolvedFlag,
    TechLifecycleCategory,
    TechLifecycleConfig,
    VendorProductRecord,
)


DEFAULT_FRESHNESS_RULES: Dict[DataFreshnessClass, FreshnessRule] = {
    DataFreshnessClass.REALTIME_VOLATILE: FreshnessRule(
        freshness_class=DataFreshnessClass.REALTIME_VOLATILE,
        ttl_seconds=3600,
        stale_grace_seconds=7200,
        description="Volatile status/runtime observations (1h fresh, 2h stale grace).",
    ),
    DataFreshnessClass.RELEASE_FEED: FreshnessRule(
        freshness_class=DataFreshnessClass.RELEASE_FEED,
        ttl_seconds=21600,
        stale_grace_seconds=86400,
        description="Package registry & release feed metadata (6h fresh, 24h stale grace).",
    ),
    DataFreshnessClass.LIFECYCLE_POLICY: FreshnessRule(
        freshness_class=DataFreshnessClass.LIFECYCLE_POLICY,
        ttl_seconds=86400,
        stale_grace_seconds=604800,
        description="Vendor EOL & support schedules (24h fresh, 7d stale grace).",
    ),
    DataFreshnessClass.LOCAL_CURATED_CATALOGUE: FreshnessRule(
        freshness_class=DataFreshnessClass.LOCAL_CURATED_CATALOGUE,
        ttl_seconds=604800,
        stale_grace_seconds=2592000,
        description="Curated offline vendor/product baseline (7d nominal window, retained offline).",
    ),
}


def _vp(
    pid: str,
    canon: str,
    vendor: str,
    cat: TechLifecycleCategory,
    *,
    family: Optional[str] = None,
    aliases: Optional[List[str]] = None,
    website: Optional[str] = None,
    docs: Optional[str] = None,
    rel_notes: Optional[str] = None,
    eol_url: Optional[str] = None,
    adv_url: Optional[str] = None,
    scheme: str = "semver",
    channels: Optional[List[ReleaseChannel]] = None,
    prov_ids: Optional[Dict[str, str]] = None,
) -> VendorProductRecord:
    return VendorProductRecord(
        product_id=pid,
        canonical_name=canon,
        product_name=canon,
        vendor_name=vendor,
        product_family=family or canon,
        category=cat,
        aliases=[a.lower() for a in (aliases or [])],
        official_website=website,
        official_docs_url=docs,
        release_notes_url=rel_notes,
        lifecycle_policy_url=eol_url,
        security_advisory_url=adv_url,
        versioning_scheme=scheme,
        supported_channels=channels or [ReleaseChannel.STABLE],
        provider_identifiers=prov_ids or {},
        catalogue_source="local_curated_baseline",
        last_verified_at=datetime(2026, 11, 28, tzinfo=timezone.utc),
    )


def _pol(
    pid: str,
    branch: str,
    status: LifecycleStatus,
    *,
    rel: Optional[str] = None,
    std_end: Optional[str] = None,
    sec_end: Optional[str] = None,
    eol: Optional[str] = None,
    ext_end: Optional[str] = None,
    eol_ann: Optional[str] = None,
    latest: Optional[str] = None,
    latest_date: Optional[str] = None,
    term: str = "vendor_schedule",
    src: str = "local_curated_baseline",
    conf: DateConfidenceLevel = DateConfidenceLevel.OFFICIALLY_ANNOUNCED,
) -> LifecyclePolicyBranch:
    return LifecyclePolicyBranch(
        policy_id=f"tlp-{pid}-{branch}",
        product_id=pid,
        branch_cycle=branch,
        lifecycle_status=status,
        initial_release_date=rel,
        ga_date=rel,
        standard_support_start=rel,
        standard_support_end=std_end,
        maintenance_support_end=sec_end or std_end,
        security_support_end=sec_end or eol,
        extended_support_end=ext_end,
        eol_announced_date=eol_ann,
        eol_effective_date=eol,
        extended_maintenance_available=bool(ext_end),
        latest_branch_release=latest,
        latest_release_date=latest_date,
        date_confidence=conf,
        date_source=src,
        vendor_terminology=term,
        freshness_class=DataFreshnessClass.LOCAL_CURATED_CATALOGUE,
        collected_at=datetime(2026, 11, 28, tzinfo=timezone.utc),
    )


class VendorProductCatalogue:
    """Maintainable, alias-safe catalog separating distinct products & retaining provenance."""

    def __init__(self) -> None:
        self.products: Dict[str, VendorProductRecord] = {}
        self.policies: Dict[str, List[LifecyclePolicyBranch]] = {}
        self.releases: Dict[str, List[ReleaseHistoryRecord]] = {}
        self._load_curated_baseline()

    def _add_product(self, p: VendorProductRecord) -> None:
        self.products[p.product_id] = p

    def _add_policy(self, pol: LifecyclePolicyBranch) -> None:
        lst = self.policies.setdefault(pol.product_id, [])
        # Replace same (product_id, branch_cycle, date_source) deterministically cleanly
        lst[:] = [x for x in lst if not (x.branch_cycle == pol.branch_cycle and x.date_source == pol.date_source)]
        lst.append(pol)

    def _add_release(self, rel: ReleaseHistoryRecord) -> None:
        lst = self.releases.setdefault(rel.product_id, [])
        if not any(x.version_str == rel.version_str and x.source_name == rel.source_name for x in lst):
            lst.append(rel)

    def _load_curated_baseline(self) -> None:
        C = TechLifecycleCategory
        L = LifecycleStatus
        R = ReleaseChannel

        baseline_products = [
            _vp("nginx", "Nginx", "F5 / Nginx", C.WEB_SERVER, aliases=["nginx-core"], website="https://nginx.org/", eol_url="https://nginx.org/en/download.html", channels=[R.STABLE, R.MAINTENANCE], prov_ids={"endoflife_date": "nginx", "github_releases": "nginx/nginx"}),
            _vp("openresty", "OpenResty", "OpenResty Inc.", C.WEB_SERVER, aliases=["openresty-proxy"], website="https://openresty.org/", prov_ids={"github_releases": "openresty/openresty"}),
            _vp("apache-httpd", "Apache HTTP Server", "Apache Software Foundation", C.WEB_SERVER, aliases=["apache", "httpd"], website="https://httpd.apache.org/", prov_ids={"endoflife_date": "apache-http-server"}),
            _vp("microsoft-iis", "Microsoft IIS", "Microsoft", C.WEB_SERVER, aliases=["iis"], website="https://www.iis.net/"),
            _vp("caddy", "Caddy", "ZeroSSL / Caddy", C.WEB_SERVER, aliases=["caddyserver"], website="https://caddyserver.com/", prov_ids={"github_releases": "caddyserver/caddy"}),
            _vp("envoy", "Envoy Proxy", "CNCF / Envoy", C.REVERSE_PROXY, aliases=["envoyproxy"], website="https://www.envoyproxy.io/", prov_ids={"github_releases": "envoyproxy/envoy"}),
            _vp("traefik", "Traefik", "Traefik Labs", C.REVERSE_PROXY, website="https://traefik.io/", prov_ids={"github_releases": "traefik/traefik"}),
            _vp("haproxy", "HAProxy", "HAProxy Technologies", C.REVERSE_PROXY, website="https://www.haproxy.org/"),
            _vp("nodejs", "Node.js", "OpenJS Foundation", C.PROGRAMMING_LANGUAGE_RUNTIME, aliases=["node", "node.js"], website="https://nodejs.org/", eol_url="https://nodejs.org/en/about/previous-releases", channels=[R.STABLE, R.LTS], prov_ids={"endoflife_date": "nodejs", "nodejs_dist": "nodejs"}),
            _vp("python", "Python", "Python Software Foundation", C.PROGRAMMING_LANGUAGE_RUNTIME, aliases=["cpython", "python3"], website="https://www.python.org/", eol_url="https://devguide.python.org/versions/", prov_ids={"endoflife_date": "python", "python_devguide": "python"}),
            _vp("php", "PHP", "The PHP Group", C.PROGRAMMING_LANGUAGE_RUNTIME, website="https://www.php.net/", eol_url="https://www.php.net/supported-versions.php", prov_ids={"endoflife_date": "php", "php_releases": "php"}),
            _vp("java", "Java (OpenJDK)", "Oracle / OpenJDK Community", C.PROGRAMMING_LANGUAGE_RUNTIME, aliases=["openjdk", "jdk"], website="https://openjdk.org/", prov_ids={"endoflife_date": "openjdk"}),
            _vp("dotnet", ".NET", "Microsoft", C.PROGRAMMING_LANGUAGE_RUNTIME, aliases=["asp.net", "aspnet", ".net"], website="https://dotnet.microsoft.com/", prov_ids={"endoflife_date": "dotnet"}),
            _vp("react", "React", "Meta Open Source", C.FRONTEND_FRAMEWORK, aliases=["reactjs"], website="https://react.dev/", prov_ids={"endoflife_date": "react", "npm_registry": "react"}),
            _vp("react-native", "React Native", "Meta Open Source", C.FRONTEND_FRAMEWORK, aliases=["reactnative"], website="https://reactnative.dev/", prov_ids={"npm_registry": "react-native"}),
            _vp("nextjs", "Next.js", "Vercel", C.FRONTEND_FRAMEWORK, aliases=["next.js", "next"], website="https://nextjs.org/", prov_ids={"endoflife_date": "nextjs", "npm_registry": "next"}),
            _vp("angular", "Angular", "Google", C.FRONTEND_FRAMEWORK, aliases=["@angular/core"], website="https://angular.dev/", prov_ids={"endoflife_date": "angular", "npm_registry": "@angular/core"}),
            _vp("vue", "Vue.js", "Evan You / Vue Team", C.FRONTEND_FRAMEWORK, aliases=["vuejs"], website="https://vuejs.org/", prov_ids={"endoflife_date": "vue", "npm_registry": "vue"}),
            _vp("jquery", "jQuery", "OpenJS Foundation", C.JS_LIBRARY, website="https://jquery.com/", prov_ids={"endoflife_date": "jquery", "npm_registry": "jquery"}),
            _vp("tailwindcss", "Tailwind CSS", "Tailwind Labs", C.CSS_UI_FRAMEWORK, aliases=["tailwind css", "tailwind"], website="https://tailwindcss.com/", prov_ids={"npm_registry": "tailwindcss"}),
            _vp("bootstrap", "Bootstrap", "Bootstrap Team", C.CSS_UI_FRAMEWORK, website="https://getbootstrap.com/", prov_ids={"endoflife_date": "bootstrap", "npm_registry": "bootstrap"}),
            _vp("django", "Django", "Django Software Foundation", C.BACKEND_FRAMEWORK, website="https://www.djangoproject.com/", eol_url="https://www.djangoproject.com/download/#supported-versions", channels=[R.STABLE, R.LTS], prov_ids={"endoflife_date": "django", "pypi_json": "Django"}),
            _vp("laravel", "Laravel", "Taylor Otwell / Laravel", C.BACKEND_FRAMEWORK, website="https://laravel.com/", prov_ids={"endoflife_date": "laravel"}),
            _vp("fastapi", "FastAPI", "Sebastián Ramírez", C.API_FRAMEWORK_GATEWAY, website="https://fastapi.tiangolo.com/", prov_ids={"pypi_json": "fastapi"}),
            _vp("express", "Express.js", "OpenJS Foundation", C.BACKEND_FRAMEWORK, aliases=["expressjs"], website="https://expressjs.com/", prov_ids={"npm_registry": "express"}),
            _vp("wordpress", "WordPress", "WordPress Foundation", C.CMS_PLATFORM, website="https://wordpress.org/", prov_ids={"endoflife_date": "wordpress"}),
            _vp("postgresql", "PostgreSQL", "PostgreSQL Global Development Group", C.DATABASE_STORAGE, aliases=["postgres"], website="https://www.postgresql.org/", eol_url="https://www.postgresql.org/support/versioning/", prov_ids={"endoflife_date": "postgresql"}),
            _vp("mysql", "MySQL", "Oracle Corporation", C.DATABASE_STORAGE, website="https://www.mysql.com/", prov_ids={"endoflife_date": "mysql"}),
            _vp("mariadb", "MariaDB", "MariaDB Foundation", C.DATABASE_STORAGE, website="https://mariadb.org/", prov_ids={"endoflife_date": "mariadb"}),
            _vp("redis", "Redis", "Redis Ltd.", C.DATABASE_STORAGE, website="https://redis.io/", prov_ids={"endoflife_date": "redis"}),
            _vp("openssh", "OpenSSH", "OpenBSD Project", C.SERVER_SIDE_PLATFORM, aliases=["openssh-server"], scheme="openssh_p", website="https://www.openssh.com/"),
            _vp("webpack", "Webpack", "OpenJS Foundation", C.BUILD_SYSTEM_BUNDLER, website="https://webpack.js.org/", prov_ids={"npm_registry": "webpack"}),
            _vp("npm", "npm CLI", "npm / GitHub", C.PACKAGE_MANAGER, website="https://docs.npmjs.com/", prov_ids={"npm_registry": "npm"}),
            _vp("keycloak", "Keycloak", "CNCF / Red Hat", C.AUTH_IDENTITY, website="https://www.keycloak.org/", prov_ids={"endoflife_date": "keycloak"}),
            _vp("cloudflare", "Cloudflare Edge", "Cloudflare, Inc.", C.CDN_EDGE, website="https://www.cloudflare.com/"),
            _vp("aws-cloudfront", "AWS CloudFront", "Amazon Web Services", C.HOSTING_CLOUD, website="https://aws.amazon.com/cloudfront/"),
            _vp("grafana", "Grafana", "Grafana Labs", C.MONITORING_ANALYTICS, website="https://grafana.com/", prov_ids={"endoflife_date": "grafana"}),
        ]
        for prod in baseline_products:
            self._add_product(prod)

        # Authoritative baseline lifecycle cycles (each citing explicit policy source & dates)
        baseline_policies = [
            _pol("python", "3.9", L.END_OF_LIFE, rel="2020-10-05", std_end="2022-05-17", sec_end="2025-10-31", eol="2025-10-31", latest="3.9.25", term="security_fixes_ended"),
            _pol("python", "3.11", L.SECURITY_MAINTENANCE_ONLY, rel="2022-10-24", std_end="2024-04-02", sec_end="2027-10-31", eol="2027-10-31", latest="3.11.14", term="security"),
            _pol("python", "3.12", L.SECURITY_MAINTENANCE_ONLY, rel="2023-10-02", std_end="2025-04-02", sec_end="2028-10-31", eol="2028-10-31", latest="3.12.12", term="security"),
            _pol("python", "3.13", L.SUPPORTED, rel="2024-10-07", std_end="2026-06-30", sec_end="2029-10-31", eol="2029-10-31", latest="3.13.5", term="bugfix"),
            _pol("nodejs", "18", L.END_OF_LIFE, rel="2022-04-19", std_end="2023-10-18", sec_end="2025-04-30", eol="2025-04-30", latest="18.20.8", term="EOL Maintenance LTS"),
            _pol("nodejs", "20", L.MAINTENANCE_ONLY, rel="2023-04-18", std_end="2024-10-22", sec_end="2026-04-30", eol="2026-04-30", latest="20.19.0", term="Maintenance LTS"),
            _pol("nodejs", "22", L.SUPPORTED, rel="2024-04-24", std_end="2025-10-21", sec_end="2027-04-30", eol="2027-04-30", latest="22.14.0", term="Active LTS"),
            _pol("php", "7.4", L.END_OF_LIFE, rel="2019-11-28", std_end="2021-11-28", sec_end="2022-11-28", eol="2022-11-28", latest="7.4.33", term="EOL"),
            _pol("php", "8.2", L.SECURITY_MAINTENANCE_ONLY, rel="2022-12-08", std_end="2024-12-31", sec_end="2026-12-31", eol="2026-12-31", latest="8.2.28", term="Security Support Only"),
            _pol("php", "8.3", L.SUPPORTED, rel="2023-11-23", std_end="2025-12-31", sec_end="2027-12-31", eol="2027-12-31", latest="8.3.17", term="Active Support"),
            _pol("php", "8.4", L.CURRENT, rel="2024-11-21", std_end="2026-12-31", sec_end="2028-12-31", eol="2028-12-31", latest="8.4.5", term="Active Support"),
            _pol("nginx", "1.24", L.END_OF_LIFE, rel="2023-04-11", std_end="2024-05-29", eol="2024-05-29", latest="1.24.0", term="Legacy Stable"),
            _pol("nginx", "1.26", L.SUPPORTED, rel="2024-04-23", std_end="2025-06-30", eol="2026-04-30", latest="1.26.3", term="Stable"),
            _pol("apache-httpd", "2.4", L.SUPPORTED, rel="2012-02-21", latest="2.4.63", term="Maintained Branch"),
            _pol("django", "3.2", L.END_OF_LIFE, rel="2021-04-06", std_end="2021-12-07", sec_end="2024-04-01", eol="2024-04-01", latest="3.2.25", term="LTS Expired"),
            _pol("django", "4.2", L.SECURITY_MAINTENANCE_ONLY, rel="2023-04-03", std_end="2023-12-04", sec_end="2026-04-01", eol="2026-04-01", latest="4.2.20", term="LTS Extended Support"),
            _pol("django", "5.1", L.SUPPORTED, rel="2024-08-07", std_end="2025-04-02", sec_end="2025-12-02", eol="2025-12-02", latest="5.1.7", term="Mainstream Support"),
            _pol("postgresql", "13", L.SECURITY_MAINTENANCE_ONLY, rel="2020-09-24", sec_end="2025-11-13", eol="2025-11-13", latest="13.20", term="Supported Major"),
            _pol("postgresql", "16", L.SUPPORTED, rel="2023-09-14", sec_end="2028-11-09", eol="2028-11-09", latest="16.8", term="Supported Major"),
            _pol("postgresql", "17", L.CURRENT, rel="2024-09-26", sec_end="2029-11-08", eol="2029-11-08", latest="17.4", term="Current Major"),
            _pol("react", "16", L.END_OF_LIFE, rel="2017-09-26", eol="2020-10-20", latest="16.14.0", term="Legacy Major"),
            _pol("react", "18", L.SUPPORTED, rel="2022-03-29", latest="18.3.1", term="Maintained"),
            _pol("react", "19", L.CURRENT, rel="2024-12-05", latest="19.0.0", term="Current"),
            _pol("wordpress", "6.5", L.END_OF_LIFE, rel="2024-04-02", eol="2024-07-16", latest="6.5.5", term="Older Branch"),
            _pol("wordpress", "6.7", L.CURRENT, rel="2024-11-12", latest="6.7.2", term="Current"),
            _pol("redis", "6.2", L.MAINTENANCE_ONLY, rel="2021-02-22", sec_end="2026-07-01", eol="2026-07-01", latest="6.2.17", term="Maintenance"),
            _pol("redis", "7.4", L.CURRENT, rel="2024-07-29", latest="7.4.2", term="Current"),
            _pol("openssh", "8.9", L.LEGACY_BUT_SUPPORTED, rel="2022-02-23", latest="8.9p1", term="Distro Backport Maintained"),
            _pol("openssh", "9.6", L.SUPPORTED, rel="2023-12-18", latest="9.6p1", term="Supported"),
            _pol("dotnet", "6", L.END_OF_LIFE, rel="2021-11-08", eol="2024-11-12", latest="6.0.36", term="LTS Ended"),
            _pol("dotnet", "8", L.SUPPORTED, rel="2023-11-14", eol="2026-11-10", latest="8.0.14", term="LTS Supported"),
        ]
        for pol in baseline_policies:
            self._add_policy(pol)
            if pol.latest_branch_release:
                self._add_release(
                    ReleaseHistoryRecord(
                        product_id=pol.product_id,
                        version_str=pol.latest_branch_release,
                        release_date=pol.latest_release_date or pol.initial_release_date,
                        branch=pol.branch_cycle,
                        is_maintenance=pol.lifecycle_status in (LifecycleStatus.MAINTENANCE_ONLY, LifecycleStatus.SECURITY_MAINTENANCE_ONLY),
                        source_name=pol.date_source,
                        confidence_level=pol.date_confidence,
                    )
                )

    def match_product(self, tech_name: str, category_hint: Optional[str] = None) -> Optional[VendorProductRecord]:
        """Match canonical product cleanly without merging distinct products (e.g. nginx vs openresty)."""
        clean = (tech_name or "").strip().lower()
        if not clean:
            return None
        if clean in self.products:
            return self.products[clean]
        # Exact canonical name match first
        for p in self.products.values():
            if p.canonical_name.lower() == clean or p.product_name.lower() == clean:
                return p
        # Exact alias match second (never fuzzy substring merges between nginx vs openresty!)
        for p in self.products.values():
            if clean in p.aliases:
                return p
        return None

    def get_policies(self, product_id: str) -> List[LifecyclePolicyBranch]:
        return list(self.policies.get(product_id, []))

    def get_releases(self, product_id: str) -> List[ReleaseHistoryRecord]:
        return list(self.releases.get(product_id, []))

    def merge_dataset(self, payload: Dict[str, Any], *, source_label: str = "imported_dataset") -> Tuple[int, int]:
        p_cnt = 0
        pol_cnt = 0
        now = datetime.now(timezone.utc)
        for item in payload.get("products") or []:
            if not isinstance(item, dict) or not item.get("product_id"):
                continue
            item.setdefault("canonical_name", item["product_id"])
            item.setdefault("product_name", item["canonical_name"])
            item.setdefault("vendor_name", "Unknown")
            item["catalogue_source"] = source_label
            item["last_verified_at"] = now
            self._add_product(VendorProductRecord.model_validate(item))
            p_cnt += 1
        for item in payload.get("policies") or []:
            if not isinstance(item, dict) or not item.get("product_id") or not item.get("branch_cycle"):
                continue
            item["date_source"] = item.get("date_source") or source_label
            item["collected_at"] = now
            self._add_policy(LifecyclePolicyBranch.model_validate(item))
            pol_cnt += 1
        for item in payload.get("releases") or []:
            if not isinstance(item, dict) or not item.get("product_id") or not item.get("version_str"):
                continue
            item["source_name"] = item.get("source_name") or source_label
            item["collected_at"] = now
            self._add_release(ReleaseHistoryRecord.model_validate(item))
        return p_cnt, pol_cnt


# =============================================================================
# Stage 41 Universal Parameter Schema & Profiles
# =============================================================================

MANDATORY_LIFECYCLE_GUARDS = {
    "never_infer_vulnerability_from_lifecycle",
    "never_fabricate_version_parts",
    "never_infer_eol_from_missing_releases",
    "redact_credentials_and_secrets",
    "validate_source_urls_ssrf",
}

STAGE41_PROFILES: Dict[str, Dict[str, Any]] = {
    "passive_local_only": {
        "description": "Strict offline/local lifecycle evaluation over Stages 20/37/38/39 detections with zero external disclosures.",
        "enable_tech_lifecycle": True,
        "enable_external_lifecycle_lookup": False,
        "confirm_external_tech_disclosure": False,
        "refresh_mode": "local_only",
        "allow_stale_lifecycle_data": True,
    },
    "local_plus_endoflife_optin": {
        "description": "Evaluates local detections and enriches missing/stale policies via endoflife.date + official release feeds (explicitly consented).",
        "enable_tech_lifecycle": True,
        "enable_external_lifecycle_lookup": True,
        "confirm_external_tech_disclosure": True,
        "refresh_mode": "cache_first",
        "selected_external_sources": "endoflife_date,nodejs_dist,python_devguide,php_releases",
    },
    "strict_confirmed_versions_only": {
        "description": "Evaluates only technologies with confirmed or strong versions without inferring ambiguous branches.",
        "enable_tech_lifecycle": True,
        "enable_external_lifecycle_lookup": False,
        "min_confidence_threshold": 0.75,
        "eol_uncertainty_policy": "conservative_unknown",
    },
    "full_ecosystem_refresh_optin": {
        "description": "Force-refreshes all configured Stage 40 lifecycle feeds (endoflife.date, GitHub, PyPI, npm, Node/Python/PHP) cleanly.",
        "enable_tech_lifecycle": True,
        "enable_external_lifecycle_lookup": True,
        "confirm_external_tech_disclosure": True,
        "force_refresh": True,
        "refresh_mode": "force_refresh",
    },
    "dry_run_plan_only": {
        "description": "Plans ingestion, version parsing scope, freshness checks & source lookups without external requests.",
        "enable_tech_lifecycle": True,
        "enable_external_lifecycle_lookup": False,
        "refresh_mode": "local_only",
    },
}


def _b(pid: str, name: str, grp: ParameterGroup, desc: str, default: bool, flag: str, *, guard: bool = False) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"tech_lifecycle.{pid}",
        tool_id="tech_lifecycle",
        name=name,
        long_flag=flag,
        param_type=ParameterType.BOOLEAN,
        control=ParameterControl.TOGGLE,
        serialization=ParameterSerialization.BOOLEAN_EXPLICIT_VALUE,
        group=grp,
        description=desc + (" [Mandatory Stage 41 safeguard; cannot be disabled]" if guard else ""),
        default=default,
        is_supported=True,
    )


def _i(pid: str, name: str, grp: ParameterGroup, desc: str, default: int, lo: float, hi: float, flag: str) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"tech_lifecycle.{pid}",
        tool_id="tech_lifecycle",
        name=name,
        long_flag=flag,
        param_type=ParameterType.INTEGER,
        control=ParameterControl.NUMBER,
        serialization=ParameterSerialization.FLAG_VALUE_SPACE,
        group=grp,
        description=desc,
        default=default,
        min_value=lo,
        max_value=hi,
        is_supported=True,
    )


def _f(pid: str, name: str, grp: ParameterGroup, desc: str, default: float, lo: float, hi: float, flag: str) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"tech_lifecycle.{pid}",
        tool_id="tech_lifecycle",
        name=name,
        long_flag=flag,
        param_type=ParameterType.DECIMAL,
        control=ParameterControl.NUMBER,
        serialization=ParameterSerialization.FLAG_VALUE_SPACE,
        group=grp,
        description=desc,
        default=default,
        min_value=lo,
        max_value=hi,
        is_supported=True,
    )


def _s(pid: str, name: str, grp: ParameterGroup, desc: str, default: Optional[str], flag: str, *, allowed: Optional[List[str]] = None) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"tech_lifecycle.{pid}",
        tool_id="tech_lifecycle",
        name=name,
        long_flag=flag,
        param_type=ParameterType.ENUM if allowed else ParameterType.STRING,
        control=ParameterControl.DROPDOWN if allowed else ParameterControl.TEXT,
        serialization=ParameterSerialization.FLAG_VALUE_SPACE,
        group=grp,
        description=desc,
        default=default,
        allowed_values=allowed,
        is_supported=True,
    )


def get_stage41_parameter_schema() -> ToolParameterSchema:
    G = ParameterGroup
    params: List[ParameterDefinition] = [
        # General & Discovery Ingestion
        _s("profile", "Execution Profile", G.GENERAL, "Stage 41 lifecycle profile.", "passive_local_only", "--profile", allowed=list(STAGE41_PROFILES.keys())),
        _s("as_of_date", "Evaluation Date Override (YYYY-MM-DD)", G.GENERAL, "Optional reference date for reproducible lifecycle evaluations.", None, "--as-of-date"),
        _s("selected_categories", "Categories Filter", G.FILTER, "Comma-separated subset of 18 lifecycle categories.", None, "--categories"),
        _s("selected_external_sources", "External Lifecycle Sources", G.DISCOVERY, "Comma-separated Stage 40 lifecycle sources when opt-in lookup is enabled.", None, "--sources"),
        _s("refresh_mode", "Refresh Policy", G.GENERAL, "Source refresh mode.", "cache_first", "--refresh-mode", allowed=["cache_first", "force_refresh", "local_only"]),
        _s("eol_uncertainty_policy", "EOL Uncertainty Policy", G.FILTER, "Behavior when lifecycle dates are missing or incomplete.", "conservative_unknown", "--uncertainty-policy", allowed=["conservative_unknown", "provider_hint_flagged"]),
        # Ingestion & Master booleans
        _b("enable_tech_lifecycle", "Enable Stage 41 Lifecycle Intelligence", G.GENERAL, "Master switch for Stage 41 evaluation.", True, "--tech-lifecycle"),
        _b("ingest_stage38_detections", "Ingest Stage 38 Detections", G.DISCOVERY, "Collect detected technologies & versions from Stage 38 sessions.", True, "--ingest-s38"),
        _b("ingest_stage39_infrastructure", "Ingest Stage 39 Infrastructure Context", G.DISCOVERY, "Associate hosting/CDN/WAF metadata from Stage 39.", True, "--ingest-s39"),
        _b("ingest_stage37_app_comm", "Ingest Stage 37 Frontend/Backend Map", G.DISCOVERY, "Connect frontend asset & backend app nodes from Stage 37.", True, "--ingest-s37"),
        _b("ingest_stage20_versions", "Ingest Stage 20 Service Versions", G.DISCOVERY, "Include service banner version observations from Stage 20.", True, "--ingest-s20"),
        # Category toggles
        _b("include_web_servers", "Include Web Servers & Proxies", G.FILTER, "Evaluate web server and reverse proxy technologies.", True, "--inc-web-servers"),
        _b("include_frameworks_runtimes", "Include Frameworks & Runtimes", G.FILTER, "Evaluate frontend/backend/API frameworks & language runtimes.", True, "--inc-frameworks"),
        _b("include_cms_databases", "Include CMS & Databases", G.FILTER, "Evaluate CMS platforms and database/storage technologies.", True, "--inc-cms-db"),
        _b("include_edge_cloud", "Include CDN & Cloud Infrastructure", G.FILTER, "Evaluate CDN, edge and hosting/cloud services.", True, "--inc-edge-cloud"),
        _b("include_other_technologies", "Include Build/Auth/Other Tools", G.FILTER, "Evaluate bundlers, package managers, auth, monitoring & other tools.", True, "--inc-other"),
        # Engine toggles
        _b("enable_version_normalization", "Normalize Versions", G.PROBE, "Run strict SemVer/CalVer/partial/range normalization engine.", True, "--normalize-versions"),
        _b("strict_non_fabrication", "Strict Non-Fabrication Mode", G.PROBE, "Prevent upgrading partial X.Y versions to fabricated X.Y.0.", True, "--strict-non-fab"),
        _b("enable_release_history_matching", "Match Release History", G.PROBE, "Correlate observed versions against vendor release history.", True, "--match-releases"),
        _b("enable_eol_evaluation", "Evaluate Lifecycle & EOL Status", G.PROBE, "Compute lifecycle support state via transparent policy rules.", True, "--evaluate-eol"),
        _b("enable_version_comparison", "Compare Against Newer Releases", G.PROBE, "Compute scheme-aware comparison vs latest/supported releases.", True, "--compare-versions"),
        _b("preserve_unknowns", "Preserve Unknowns Explicitly", G.PROBE, "Retain technologies missing version or policy metadata cleanly.", True, "--preserve-unknowns"),
        _b("preserve_conflicts", "Preserve Conflicting Observations", G.PROBE, "Retain disagreements across Stage 38/40/vendor policies.", True, "--preserve-conflicts"),
        _b("enable_historical_comparison", "Enable Historical Comparison", G.PROBE, "Create SHA-256 lifecycle snapshots & detect historical drift.", True, "--history"),
        _b("enable_graph_integration", "Project Stage 22 Graph Nodes", G.PROBE, "Project product/vendor/version/lifecycle nodes onto Stage 22 topology.", True, "--graph"),
        # External lookup & Freshness
        _b("enable_external_lifecycle_lookup", "Enable External Lifecycle Lookup (Opt-In)", G.ADVANCED, "Query configured Stage 40 external lifecycle providers.", False, "--ext-lookup"),
        _b("confirm_external_tech_disclosure", "Confirm External Technology Query", G.ADVANCED, "Explicit operator confirmation before contacting external lifecycle endpoints.", False, "--confirm-ext"),
        _b("reuse_stage40_provider_vault", "Reuse Stage 40 Vault & Quotas", G.ADVANCED, "Use Stage 40 AES-256-GCM credentials & rate limits for GitHub/external feeds.", True, "--reuse-s40"),
        _b("allow_stale_lifecycle_data", "Allow Stale Cached Data", G.ADVANCED, "Permit flagged evaluation on stale offline/cached policies when feeds unavailable.", True, "--allow-stale"),
        _b("force_refresh", "Force Refresh Feeds", G.ADVANCED, "Bypass cached freshness TTL during explicit external refresh.", False, "--force-refresh"),
        _b("respect_source_freshness_ttl", "Enforce Freshness TTL Checks", G.ADVANCED, "Track policy (24h), release (6h), and baseline (7d) TTL expiry states.", True, "--respect-ttl"),
        _b("enable_cancellation", "Allow Graceful Cancellation", G.TIMING, "Respect mid-run cancellation checkpoints cleanly.", True, "--allow-cancel"),
        # Mandatory Guards
        _b("never_infer_vulnerability_from_lifecycle", "Never Infer CVEs/Vulnerabilities from EOL", G.ADVANCED, "Keep lifecycle status strictly separate from vulnerability findings.", True, "--guard-no-vuln", guard=True),
        _b("never_fabricate_version_parts", "Never Fabricate Missing Version Parts", G.ADVANCED, "Forbid fabricating patch numbers for partial detections.", True, "--guard-no-fab", guard=True),
        _b("never_infer_eol_from_missing_releases", "Never Infer EOL Without Evidence", G.ADVANCED, "Forbid guessing EOL when recent releases are merely absent.", True, "--guard-no-guess-eol", guard=True),
        _b("redact_credentials_and_secrets", "Redact Credentials & Secrets", G.ADVANCED, "Scrub API tokens across logs, evidence, API responses & exports.", True, "--guard-redact", guard=True),
        _b("validate_source_urls_ssrf", "Enforce SSRF URL Allowlist", G.ADVANCED, "Validate HTTPS & allowlisted vendor hosts on any external refresh.", True, "--guard-ssrf", guard=True),
        # Outputs
        _b("output_json", "Include JSON Output Support", G.OUTPUT, "Enable JSON export generation.", True, "--out-json"),
        _b("output_markdown", "Include Markdown Output Support", G.OUTPUT, "Enable Markdown lifecycle reporting.", True, "--out-md"),
        _b("output_html", "Include HTML Output Support", G.OUTPUT, "Enable escaped HTML lifecycle reporting.", True, "--out-html"),
        _b("include_provenance", "Include Source Provenance", G.OUTPUT, "Embed source names, URLs and date confidence in outputs.", True, "--include-provenance"),
        _b("include_conflicts", "Include Conflicts", G.OUTPUT, "Surface version/date/status conflicts in outputs.", True, "--include-conflicts"),
        _b("include_unknowns", "Include Unknowns & Uncertainty Notes", G.OUTPUT, "Report missing versions and unavailable policies explicitly.", True, "--include-unknowns"),
        _b("include_timeline", "Include Lifecycle Timeline Dates", G.OUTPUT, "Include support start/end/EOL milestones in outputs.", True, "--include-timeline"),
        # Numeric tuning
        _f("min_confidence_threshold", "Minimum Detection Confidence", G.FILTER, "Skip detections below this confidence floor (0.0-1.0).", 0.0, 0.0, 1.0, "--min-conf"),
        _i("upcoming_eol_window_days", "Upcoming EOL Window (days)", G.TIMING, "Horizon in days to highlight upcoming support deadlines.", 180, 7, 1825, "--eol-window-days"),
        _i("freshness_policy_ttl_seconds", "Policy Freshness TTL (sec)", G.TIMING, "Freshness TTL for EOL policy feeds (default 24h).", 86400, 60, 2592000, "--policy-ttl"),
        _i("freshness_release_ttl_seconds", "Release Feed Freshness TTL (sec)", G.TIMING, "Freshness TTL for release history feeds (default 6h).", 21600, 60, 2592000, "--release-ttl"),
        _i("freshness_local_ttl_seconds", "Local Catalogue TTL (sec)", G.TIMING, "Nominal freshness horizon for curated local baseline (default 7d).", 604800, 3600, 31536000, "--local-ttl"),
        _i("max_technologies", "Max Technologies Evaluated", G.TIMING, "Bounded ceiling of observations evaluated per session.", 500, 1, 10000, "--max-tech"),
        _f("request_timeout_seconds", "External Request Timeout (sec)", G.TIMING, "Bounded HTTPS timeout for Stage 40 lifecycle feeds.", 10.0, 1.0, 60.0, "--timeout"),
        _i("max_concurrency", "Max Concurrent Source Requests", G.TIMING, "Bounded concurrency when refreshing lifecycle sources.", 4, 1, 16, "--concurrency"),
    ]

    pmap = {p.parameter_id.split(".", 1)[1]: p for p in params}
    bcnt = sum(1 for p in pmap.values() if p.param_type == ParameterType.BOOLEAN)
    scnt = sum(1 for p in pmap.values() if p.is_supported)
    return ToolParameterSchema(
        tool_id="tech_lifecycle",
        tool_name="Technology Lifecycle & Version Intelligence (Stage 41)",
        version="4.1.0",
        is_retired=False,
        parameters=pmap,
        groups=sorted({p.group.value for p in pmap.values()}),
        total_parameters=len(pmap),
        boolean_count=bcnt,
        non_boolean_count=len(pmap) - bcnt,
        supported_count=scnt,
        unsupported_count=len(pmap) - scnt,
    )


def resolve_stage41_config(
    raw_config: Optional[TechLifecycleConfig] = None,
    *,
    profile: Optional[str] = None,
    explicit_overrides: Optional[Dict[str, Any]] = None,
) -> Tuple[TechLifecycleConfig, Dict[str, ResolvedFlag], List[str]]:
    cfg = raw_config.model_copy(deep=True) if raw_config else TechLifecycleConfig()
    prof_name = profile or cfg.profile or "passive_local_only"
    if prof_name not in STAGE41_PROFILES:
        raise ValueError(f"Unknown Stage 41 profile '{prof_name}'. Available: {', '.join(STAGE41_PROFILES)}")

    prof_defaults = STAGE41_PROFILES[prof_name]
    std_defaults = STAGE41_PROFILES["passive_local_only"]
    overrides = dict(explicit_overrides or {})
    warnings: List[str] = []
    resolved_flags: Dict[str, ResolvedFlag] = {}

    schema = get_stage41_parameter_schema()
    bool_fields = [k for k, p in schema.parameters.items() if p.param_type == ParameterType.BOOLEAN]

    for field in bool_fields:
        if field in overrides and overrides[field] is not None:
            requested = bool(overrides[field])
            if field in MANDATORY_LIFECYCLE_GUARDS and requested is False:
                val = True
                src = ConfigValueSource.EXPLICITLY_ON
                warnings.append(f"Mandatory Stage 41 safeguard '{field}' cannot be disabled; enforced ON.")
            else:
                val = requested
                src = ConfigValueSource.EXPLICITLY_ON if val else ConfigValueSource.EXPLICITLY_OFF
        elif getattr(cfg, field, None) is not None:
            requested = bool(getattr(cfg, field))
            if field in MANDATORY_LIFECYCLE_GUARDS and requested is False:
                val = True
                src = ConfigValueSource.EXPLICITLY_ON
                warnings.append(f"Mandatory Stage 41 safeguard '{field}' cannot be disabled; enforced ON.")
            else:
                val = requested
                src = ConfigValueSource.EXPLICITLY_ON if val else ConfigValueSource.EXPLICITLY_OFF
        else:
            default_bool = bool(prof_defaults.get(field, std_defaults.get(field, schema.parameters[field].default or False)))
            val = True if field in MANDATORY_LIFECYCLE_GUARDS else default_bool
            src = ConfigValueSource.INHERITED_DEFAULT

        setattr(cfg, field, val)
        resolved_flags[field] = ResolvedFlag(param_id=f"tech_lifecycle.{field}", value=val, source=src)

    cfg.profile = prof_name
    for key in ("refresh_mode", "eol_uncertainty_policy", "selected_external_sources"):
        if key not in overrides and key in prof_defaults:
            setattr(cfg, key, prof_defaults[key])
    if "min_confidence_threshold" not in overrides and "min_confidence_threshold" in prof_defaults:
        cfg.min_confidence_threshold = float(prof_defaults["min_confidence_threshold"])

    for k, v in overrides.items():
        if k not in bool_fields and v is not None and hasattr(cfg, k):
            setattr(cfg, k, v)

    # Privacy & Consent Gate for External Lifecycle Enrichment
    if cfg.enable_external_lifecycle_lookup and not cfg.confirm_external_tech_disclosure:
        cfg.enable_external_lifecycle_lookup = False
        warnings.append(
            "External lifecycle lookup disabled because explicit disclosure confirmation (`confirm_external_tech_disclosure=True`) was not provided."
        )

    cfg.resolved_flags = resolved_flags
    return cfg, resolved_flags, warnings
