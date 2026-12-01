"""
ReconX Stage 38 — Security Hardening, ReDoS Defense, Identity/Alias Normalization & Redaction.

Reuses Stages 36/37 privacy primitives (`redact_excerpt`, `sanitize_csv_cell`,
`sanitize_source_location`, `validate_safe_export_path`, `normalize_host_idn`,
`parse_origin_parts`) while enforcing ReDoS-safe regex compilation, rule import
validation, canonical technology identity/vendor normalization, and version cleanup.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Pattern, Tuple

from reconx.core.app_communication.security import (
    hosts_match_boundary,
    normalize_host_idn,
    parse_origin_parts,
    redact_excerpt,
    redact_header_names_only,
    redact_url_query_values,
    sanitize_csv_cell,
    sanitize_source_location,
    validate_safe_export_path,
)
from reconx.core.tech_intel.models import TechCategory, TechIdentity


__all__ = [
    "CANONICAL_TECH_ALIASES",
    "MAX_REGEX_PATTERN_LEN",
    "hosts_match_boundary",
    "normalize_host_idn",
    "normalize_tech_identity",
    "normalize_version_string",
    "parse_origin_parts",
    "redact_excerpt",
    "redact_header_names_only",
    "redact_url_query_values",
    "sanitize_csv_cell",
    "sanitize_header_pair",
    "sanitize_source_location",
    "validate_safe_export_path",
    "validate_safe_regex",
]

MAX_REGEX_PATTERN_LEN = 400

# Detect catastrophic backtracking constructs (nested quantifiers, extreme quantifiers, backreferences)
_NESTED_QUANTIFIER_RE = re.compile(
    r"(\([^)]*[+*][^)]*\)\s*[+*{])|([+*]\s*[+*])|\{\d{3,}|\(\?[P=<]|\(\?\s*!"
)
_UNSAFE_CODE_MARKERS = ("__import__", "eval(", "exec(", "os.system", "subprocess", "<script")

_SENSITIVE_HEADER_VALUE_KEYS = {
    "authorization",
    "proxy-authorization",
    "cookie",
    "set-cookie",
    "x-api-key",
    "x-auth-token",
    "x-csrf-token",
    "x-xsrf-token",
}

# Authoritative canonical technology registry: alias_lowercase -> (canonical_name, vendor, TechCategory, is_3p)
CANONICAL_TECH_ALIASES: Dict[str, Tuple[str, str, TechCategory, bool]] = {
    "nginx": ("Nginx", "F5 / Nginx", TechCategory.WEB_SERVER, False),
    "nginx web server": ("Nginx", "F5 / Nginx", TechCategory.WEB_SERVER, False),
    "openresty": ("OpenResty", "OpenResty", TechCategory.WEB_SERVER, False),
    "apache": ("Apache HTTP Server", "Apache Software Foundation", TechCategory.WEB_SERVER, False),
    "apache http server": ("Apache HTTP Server", "Apache Software Foundation", TechCategory.WEB_SERVER, False),
    "apache httpd": ("Apache HTTP Server", "Apache Software Foundation", TechCategory.WEB_SERVER, False),
    "microsoft-iis": ("Microsoft IIS", "Microsoft", TechCategory.WEB_SERVER, False),
    "microsoft iis": ("Microsoft IIS", "Microsoft", TechCategory.WEB_SERVER, False),
    "iis": ("Microsoft IIS", "Microsoft", TechCategory.WEB_SERVER, False),
    "caddy": ("Caddy", "ZeroSSL / Caddy", TechCategory.WEB_SERVER, False),
    "litespeed": ("LiteSpeed", "LiteSpeed Technologies", TechCategory.WEB_SERVER, False),
    "envoy": ("Envoy", "CNCF / Envoy", TechCategory.REVERSE_PROXY, False),
    "haproxy": ("HAProxy", "HAProxy Technologies", TechCategory.REVERSE_PROXY, False),
    "traefik": ("Traefik", "Traefik Labs", TechCategory.REVERSE_PROXY, False),
    "varnish": ("Varnish Cache", "Varnish Software", TechCategory.REVERSE_PROXY, False),
    "varnish cache": ("Varnish Cache", "Varnish Software", TechCategory.REVERSE_PROXY, False),
    "uvicorn": ("Uvicorn", "Encode", TechCategory.BACKEND_FRAMEWORK, False),
    "gunicorn": ("Gunicorn", "Gunicorn", TechCategory.BACKEND_FRAMEWORK, False),
    "werkzeug": ("Werkzeug", "Pallets", TechCategory.BACKEND_FRAMEWORK, False),
    # Frontend Frameworks
    "react": ("React", "Meta", TechCategory.FRONTEND_FRAMEWORK, False),
    "reactjs": ("React", "Meta", TechCategory.FRONTEND_FRAMEWORK, False),
    "react.js": ("React", "Meta", TechCategory.FRONTEND_FRAMEWORK, False),
    "next.js": ("Next.js", "Vercel", TechCategory.FRONTEND_FRAMEWORK, False),
    "nextjs": ("Next.js", "Vercel", TechCategory.FRONTEND_FRAMEWORK, False),
    "vue": ("Vue.js", "Vue.js Core", TechCategory.FRONTEND_FRAMEWORK, False),
    "vue.js": ("Vue.js", "Vue.js Core", TechCategory.FRONTEND_FRAMEWORK, False),
    "vuejs": ("Vue.js", "Vue.js Core", TechCategory.FRONTEND_FRAMEWORK, False),
    "nuxt": ("Nuxt", "NuxtLabs", TechCategory.FRONTEND_FRAMEWORK, False),
    "nuxt.js": ("Nuxt", "NuxtLabs", TechCategory.FRONTEND_FRAMEWORK, False),
    "angular": ("Angular", "Google", TechCategory.FRONTEND_FRAMEWORK, False),
    "angularjs": ("AngularJS", "Google", TechCategory.FRONTEND_FRAMEWORK, False),
    "svelte": ("Svelte", "Svelte", TechCategory.FRONTEND_FRAMEWORK, False),
    "sveltekit": ("SvelteKit", "Svelte", TechCategory.FRONTEND_FRAMEWORK, False),
    "svelte_kit": ("SvelteKit", "Svelte", TechCategory.FRONTEND_FRAMEWORK, False),
    "astro": ("Astro", "The Astro Technology Company", TechCategory.FRONTEND_FRAMEWORK, False),
    "gatsby": ("Gatsby", "Netlify", TechCategory.FRONTEND_FRAMEWORK, False),
    "remix": ("Remix", "Shopify", TechCategory.FRONTEND_FRAMEWORK, False),
    "alpine.js": ("Alpine.js", "Alpine.js", TechCategory.FRONTEND_FRAMEWORK, False),
    # JS Libraries
    "jquery": ("jQuery", "OpenJS Foundation", TechCategory.JS_LIBRARY, False),
    "axios": ("Axios", "Axios", TechCategory.JS_LIBRARY, False),
    "lodash": ("Lodash", "OpenJS Foundation", TechCategory.JS_LIBRARY, False),
    "moment.js": ("Moment.js", "OpenJS Foundation", TechCategory.JS_LIBRARY, False),
    "momentjs": ("Moment.js", "OpenJS Foundation", TechCategory.JS_LIBRARY, False),
    "day.js": ("Day.js", "iamkun", TechCategory.JS_LIBRARY, False),
    "dayjs": ("Day.js", "iamkun", TechCategory.JS_LIBRARY, False),
    "redux": ("Redux", "Redux", TechCategory.JS_LIBRARY, False),
    "zustand": ("Zustand", "Poimandres", TechCategory.JS_LIBRARY, False),
    "rxjs": ("RxJS", "ReactiveX", TechCategory.JS_LIBRARY, False),
    "bootstrap js": ("Bootstrap JavaScript", "Bootstrap", TechCategory.JS_LIBRARY, False),
    "chart.js": ("Chart.js", "Chart.js", TechCategory.JS_LIBRARY, False),
    # CSS & UI Frameworks
    "bootstrap": ("Bootstrap", "Bootstrap", TechCategory.CSS_UI_FRAMEWORK, False),
    "tailwind css": ("Tailwind CSS", "Tailwind Labs", TechCategory.CSS_UI_FRAMEWORK, False),
    "tailwindcss": ("Tailwind CSS", "Tailwind Labs", TechCategory.CSS_UI_FRAMEWORK, False),
    "bulma": ("Bulma", "Bulma", TechCategory.CSS_UI_FRAMEWORK, False),
    "foundation": ("Foundation", "ZURB", TechCategory.CSS_UI_FRAMEWORK, False),
    "material ui": ("Material UI", "MUI", TechCategory.CSS_UI_FRAMEWORK, False),
    "mui": ("Material UI", "MUI", TechCategory.CSS_UI_FRAMEWORK, False),
    "chakra ui": ("Chakra UI", "Chakra UI", TechCategory.CSS_UI_FRAMEWORK, False),
    "ant design": ("Ant Design", "Ant Group", TechCategory.CSS_UI_FRAMEWORK, False),
    "fontawesome": ("FontAwesome", "Fonticons", TechCategory.CSS_UI_FRAMEWORK, False),
    # Backend Frameworks
    "express": ("Express", "OpenJS Foundation", TechCategory.BACKEND_FRAMEWORK, False),
    "expressjs": ("Express", "OpenJS Foundation", TechCategory.BACKEND_FRAMEWORK, False),
    "nestjs": ("NestJS", "NestJS", TechCategory.BACKEND_FRAMEWORK, False),
    "fastify": ("Fastify", "OpenJS Foundation", TechCategory.BACKEND_FRAMEWORK, False),
    "django": ("Django", "Django Software Foundation", TechCategory.BACKEND_FRAMEWORK, False),
    "flask": ("Flask", "Pallets", TechCategory.BACKEND_FRAMEWORK, False),
    "fastapi": ("FastAPI", "Tiangolo", TechCategory.BACKEND_FRAMEWORK, False),
    "laravel": ("Laravel", "Laravel", TechCategory.BACKEND_FRAMEWORK, False),
    "symfony": ("Symfony", "SensioLabs", TechCategory.BACKEND_FRAMEWORK, False),
    "ruby on rails": ("Ruby on Rails", "Rails Core", TechCategory.BACKEND_FRAMEWORK, False),
    "rails": ("Ruby on Rails", "Rails Core", TechCategory.BACKEND_FRAMEWORK, False),
    "asp.net core": ("ASP.NET Core", "Microsoft", TechCategory.BACKEND_FRAMEWORK, False),
    "asp.net": ("ASP.NET", "Microsoft", TechCategory.BACKEND_FRAMEWORK, False),
    "spring boot": ("Spring Boot", "VMware / Broadcom", TechCategory.BACKEND_FRAMEWORK, False),
    "phoenix": ("Phoenix", "Phoenix Framework", TechCategory.BACKEND_FRAMEWORK, False),
    # CMS Platforms
    "wordpress": ("WordPress", "WordPress Foundation", TechCategory.CMS_PLATFORM, False),
    "drupal": ("Drupal", "Drupal Association", TechCategory.CMS_PLATFORM, False),
    "joomla": ("Joomla", "Open Source Matters", TechCategory.CMS_PLATFORM, False),
    "magento": ("Magento / Adobe Commerce", "Adobe", TechCategory.CMS_PLATFORM, False),
    "shopify": ("Shopify", "Shopify", TechCategory.CMS_PLATFORM, True),
    "ghost": ("Ghost", "Ghost Foundation", TechCategory.CMS_PLATFORM, False),
    "strapi": ("Strapi", "Strapi", TechCategory.CMS_PLATFORM, False),
    "contentful": ("Contentful", "Contentful", TechCategory.CMS_PLATFORM, True),
    # Build Systems & Bundlers
    "webpack": ("Webpack", "OpenJS Foundation", TechCategory.BUILD_TOOL_BUNDLER, False),
    "vite": ("Vite", "VoidZero", TechCategory.BUILD_TOOL_BUNDLER, False),
    "rollup": ("Rollup", "Rollup", TechCategory.BUILD_TOOL_BUNDLER, False),
    "esbuild": ("esbuild", "esbuild", TechCategory.BUILD_TOOL_BUNDLER, False),
    "parcel": ("Parcel", "Parcel", TechCategory.BUILD_TOOL_BUNDLER, False),
    "turbopack": ("Turbopack", "Vercel", TechCategory.BUILD_TOOL_BUNDLER, False),
    "gulp": ("Gulp", "Gulp", TechCategory.BUILD_TOOL_BUNDLER, False),
    "grunt": ("Grunt", "Grunt", TechCategory.BUILD_TOOL_BUNDLER, False),
    # API Tech
    "graphql": ("GraphQL", "GraphQL Foundation", TechCategory.API_TECHNOLOGY, False),
    "grpc": ("gRPC", "CNCF", TechCategory.API_TECHNOLOGY, False),
    "websocket": ("WebSocket", "IETF", TechCategory.API_TECHNOLOGY, False),
    "server-sent events": ("Server-Sent Events", "WHATWG", TechCategory.API_TECHNOLOGY, False),
    "openapi": ("OpenAPI / Swagger UI", "OpenAPI Initiative", TechCategory.API_TECHNOLOGY, False),
    "swagger ui": ("OpenAPI / Swagger UI", "SmartBear", TechCategory.API_TECHNOLOGY, False),
    # Auth & Identity
    "oauth 2.0": ("OAuth 2.0", "IETF", TechCategory.AUTH_IDENTITY, False),
    "openid connect": ("OpenID Connect", "OpenID Foundation", TechCategory.AUTH_IDENTITY, False),
    "saml": ("SAML", "OASIS", TechCategory.AUTH_IDENTITY, False),
    "keycloak": ("Keycloak", "CNCF / Red Hat", TechCategory.AUTH_IDENTITY, False),
    "auth0": ("Auth0", "Okta", TechCategory.AUTH_IDENTITY, True),
    "okta": ("Okta", "Okta", TechCategory.AUTH_IDENTITY, True),
    "microsoft entra id": ("Microsoft Entra ID", "Microsoft", TechCategory.AUTH_IDENTITY, True),
    "firebase authentication": ("Firebase Authentication", "Google", TechCategory.AUTH_IDENTITY, True),
    # Databases & Storage
    "postgresql": ("PostgreSQL", "PostgreSQL Global Development Group", TechCategory.DATABASE_STORAGE, False),
    "mysql": ("MySQL", "Oracle", TechCategory.DATABASE_STORAGE, False),
    "mariadb": ("MariaDB", "MariaDB Foundation", TechCategory.DATABASE_STORAGE, False),
    "microsoft sql server": ("Microsoft SQL Server", "Microsoft", TechCategory.DATABASE_STORAGE, False),
    "mongodb": ("MongoDB", "MongoDB Inc.", TechCategory.DATABASE_STORAGE, False),
    "redis": ("Redis", "Redis Ltd.", TechCategory.DATABASE_STORAGE, False),
    "elasticsearch": ("Elasticsearch", "Elastic", TechCategory.DATABASE_STORAGE, False),
    "sqlite": ("SQLite", "SQLite Consortium", TechCategory.DATABASE_STORAGE, False),
    "amazon s3": ("Amazon S3", "Amazon Web Services", TechCategory.DATABASE_STORAGE, True),
    # CDN & Hosting
    "cloudflare": ("Cloudflare", "Cloudflare", TechCategory.CDN_HOSTING_EDGE, True),
    "akamai": ("Akamai", "Akamai Technologies", TechCategory.CDN_HOSTING_EDGE, True),
    "fastly": ("Fastly", "Fastly", TechCategory.CDN_HOSTING_EDGE, True),
    "aws cloudfront": ("AWS CloudFront", "Amazon Web Services", TechCategory.CDN_HOSTING_EDGE, True),
    "azure front door": ("Azure Front Door", "Microsoft", TechCategory.CDN_HOSTING_EDGE, True),
    "google cloud cdn": ("Google Cloud CDN", "Google", TechCategory.CDN_HOSTING_EDGE, True),
    "vercel": ("Vercel", "Vercel", TechCategory.CDN_HOSTING_EDGE, True),
    "netlify": ("Netlify", "Netlify", TechCategory.CDN_HOSTING_EDGE, True),
    # Analytics & Monitoring
    "google analytics": ("Google Analytics", "Google", TechCategory.ANALYTICS_MONITORING, True),
    "google tag manager": ("Google Tag Manager", "Google", TechCategory.ANALYTICS_MONITORING, True),
    "matomo": ("Matomo", "InnoCraft", TechCategory.ANALYTICS_MONITORING, True),
    "sentry": ("Sentry", "Functional Software", TechCategory.ANALYTICS_MONITORING, True),
    "datadog": ("Datadog", "Datadog", TechCategory.ANALYTICS_MONITORING, True),
    "new relic": ("New Relic", "New Relic", TechCategory.ANALYTICS_MONITORING, True),
    "segment": ("Segment", "Twilio", TechCategory.ANALYTICS_MONITORING, True),
    # Languages & Runtimes
    "javascript": ("JavaScript", "Ecma International", TechCategory.LANGUAGE_RUNTIME, False),
    "typescript": ("TypeScript", "Microsoft", TechCategory.LANGUAGE_RUNTIME, False),
    "python": ("Python", "Python Software Foundation", TechCategory.LANGUAGE_RUNTIME, False),
    "php": ("PHP", "The PHP Group", TechCategory.LANGUAGE_RUNTIME, False),
    "java": ("Java", "Oracle / OpenJDK", TechCategory.LANGUAGE_RUNTIME, False),
    "c#": ("C#", "Microsoft", TechCategory.LANGUAGE_RUNTIME, False),
    "ruby": ("Ruby", "Ruby Core", TechCategory.LANGUAGE_RUNTIME, False),
    "go": ("Go", "Google", TechCategory.LANGUAGE_RUNTIME, False),
    "rust": ("Rust", "Rust Foundation", TechCategory.LANGUAGE_RUNTIME, False),
    "node.js": ("Node.js", "OpenJS Foundation", TechCategory.LANGUAGE_RUNTIME, False),
    "deno": ("Deno", "Deno Land", TechCategory.LANGUAGE_RUNTIME, False),
    "bun": ("Bun", "Oven", TechCategory.LANGUAGE_RUNTIME, False),
}


def validate_safe_regex(pattern: str, *, strict: bool = True) -> Pattern[str]:
    """Validate and compile regex safely guarding against ReDoS or oversized expressions."""
    if not pattern or not isinstance(pattern, str):
        raise ValueError("Fingerprint regex pattern must be a non-empty string.")
    if len(pattern) > MAX_REGEX_PATTERN_LEN:
        raise ValueError(f"Fingerprint pattern exceeds {MAX_REGEX_PATTERN_LEN} characters.")
    low = pattern.lower()
    for bad in _UNSAFE_CODE_MARKERS:
        if bad in low:
            raise ValueError(f"Rejected unsafe rule pattern containing '{bad}'.")
    if strict and _NESTED_QUANTIFIER_RE.search(pattern):
        raise ValueError("Rejected potentially catastrophic ReDoS regex pattern.")
    try:
        return re.compile(pattern, re.IGNORECASE)
    except re.error as exc:
        raise ValueError(f"Invalid regex syntax: {exc}") from exc


def _slugify(val: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", (val or "").strip().lower()).strip("-")
    return clean or "unknown"


def normalize_tech_identity(
    raw_name: str,
    fallback_category: TechCategory = TechCategory.UNKNOWN_UNCLASSIFIED,
    vendor_hint: Optional[str] = None,
    enable_aliases: bool = True,
) -> TechIdentity:
    """Resolve raw technology strings into stable canonical identities preserving vendor/product boundaries."""
    cleaned_raw = "".join(ch for ch in str(raw_name or "").strip() if ord(ch) >= 32 and ch != "\x7f")[:128]
    if not cleaned_raw:
        return TechIdentity(
            tech_id="tech:independent:unknown",
            canonical_name="Unknown Technology",
            vendor="Independent",
            category=TechCategory.UNKNOWN_UNCLASSIFIED,
        )

    low = cleaned_raw.lower()
    if enable_aliases and low in CANONICAL_TECH_ALIASES:
        cname, vendor, cat, is_3p = CANONICAL_TECH_ALIASES[low]
        slug = f"tech:{_slugify(vendor)}:{_slugify(cname)}"
        return TechIdentity(
            tech_id=slug,
            canonical_name=cname,
            vendor=vendor,
            category=cat,
            aliases=[low] if low != cname.lower() else [],
            is_third_party_integration=is_3p,
        )

    vendor_clean = "".join(ch for ch in str(vendor_hint or "Independent").strip() if ord(ch) >= 32)[:128] or "Independent"
    slug = f"tech:{_slugify(vendor_clean)}:{_slugify(cleaned_raw)}"
    return TechIdentity(
        tech_id=slug,
        canonical_name=cleaned_raw,
        vendor=vendor_clean,
        category=fallback_category,
        is_builtin=False,
    )


def normalize_version_string(raw_ver: Optional[str]) -> Optional[str]:
    """Safely extract clean semantic/numeric version string without inventing parts."""
    if not raw_ver:
        return None
    clean = "".join(ch for ch in str(raw_ver).strip() if ord(ch) >= 32 and ch != "\x7f")[:64]
    clean = clean.lstrip("vV=").strip()
    m = re.match(r"^(\d+(?:\.\d+){0,3}(?:-[A-Za-z0-9.\-]+)?)", clean)
    if m:
        return m.group(1)
    return None


def sanitize_header_pair(header_name: str, header_value: Optional[str]) -> Tuple[str, str]:
    """Redact sensitive header values while preserving non-sensitive technology banners."""
    hname = "".join(ch for ch in str(header_name or "").strip() if ord(ch) >= 32 and ch != "\x7f")[:128]
    low = hname.lower()
    if low in _SENSITIVE_HEADER_VALUE_KEYS or any(tok in low for tok in ("secret", "token", "auth", "cookie", "key", "password")):
        return hname, "[REDACTED]"
    return hname, redact_excerpt(header_value or "", max_len=240)
