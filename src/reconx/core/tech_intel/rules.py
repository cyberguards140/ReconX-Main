"""
ReconX Stage 38 — Structured Technology Fingerprint Rule Catalogue & Safe Manager.

Maintains indexed, versioned, ReDoS-safe detection rules across all 14+ Stage 38
technology categories while supporting enable/disable toggles, validated user-local
rule additions, JSON import/export, and standalone fixture rule testing.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Pattern, Tuple

from reconx.core.tech_intel.models import (
    RuleMatchingMethod,
    RuleValidationMode,
    TechCategory,
    TechEvidenceSource,
    TechIdentity,
    TechRule,
)
from reconx.core.tech_intel.security import (
    CANONICAL_TECH_ALIASES,
    normalize_tech_identity,
    normalize_version_string,
    validate_safe_regex,
)


def _r(
    rule_id: str,
    tech: str,
    cat: TechCategory,
    vendor: str,
    source: TechEvidenceSource,
    method: RuleMatchingMethod,
    pattern: str,
    *,
    header: Optional[str] = None,
    version_pat: Optional[str] = None,
    weight: float = 0.80,
    priority: int = 50,
    spoofable: bool = False,
    fp_note: str = "",
    doc: str = "",
) -> TechRule:
    ident = normalize_tech_identity(tech, cat, vendor)
    return TechRule(
        rule_id=rule_id,
        rule_name=f"{ident.canonical_name} ({source.value})",
        tech_id=ident.tech_id,
        technology_name=ident.canonical_name,
        category=cat,
        vendor=vendor,
        evidence_source=source,
        matching_method=method,
        header_name=header,
        pattern=pattern,
        version_pattern=version_pat,
        confidence_weight=weight,
        priority=priority,
        rule_version="1.0.0",
        enabled=True,
        is_builtin=True,
        spoofable=spoofable,
        false_positive_notes=fp_note,
        documentation=doc or f"Detects {ident.canonical_name} via {source.value} ({method.value}).",
    )


def build_builtin_rules() -> List[TechRule]:
    """Authoritative built-in Stage 38 technology signature rules across all categories."""
    S = TechEvidenceSource
    M = RuleMatchingMethod
    C = TechCategory
    return [
        # --- 4.1 Web Servers & Reverse Proxies ---
        _r("ws.nginx.header", "Nginx", C.WEB_SERVER, "F5 / Nginx", S.HTTP_HEADER, M.HEADER_REGEX, r"\bnginx(?:/([\d.]+))?", header="server", version_pat=r"nginx/([\d.]+)", weight=0.72, spoofable=True, fp_note="Server headers can be altered or spoofed by upstream proxies."),
        _r("ws.nginx.body", "Nginx", C.WEB_SERVER, "F5 / Nginx", S.HTTP_BODY_HTML, M.HTML_STRUCTURAL_REGEX, r"<center>nginx(?:/([\d.]+))?</center>|Welcome to nginx!", version_pat=r"nginx/([\d.]+)", weight=0.88),
        _r("ws.openresty.header", "OpenResty", C.WEB_SERVER, "OpenResty", S.HTTP_HEADER, M.HEADER_REGEX, r"\bopenresty(?:/([\d.]+))?", header="server", version_pat=r"openresty/([\d.]+)", weight=0.76, spoofable=True),
        _r("ws.apache.header", "Apache HTTP Server", C.WEB_SERVER, "Apache Software Foundation", S.HTTP_HEADER, M.HEADER_REGEX, r"\bApache(?:/([\d.]+))?", header="server", version_pat=r"Apache/([\d.]+)", weight=0.72, spoofable=True, fp_note="Verify against server signatures; header alone is not definitive."),
        _r("ws.apache.body", "Apache HTTP Server", C.WEB_SERVER, "Apache Software Foundation", S.HTTP_BODY_HTML, M.HTML_STRUCTURAL_REGEX, r"Apache(?:/([\d.]+))? Server at|It works! Apache", version_pat=r"Apache/([\d.]+)", weight=0.88),
        _r("ws.iis.header", "Microsoft IIS", C.WEB_SERVER, "Microsoft", S.HTTP_HEADER, M.HEADER_REGEX, r"Microsoft-IIS(?:/([\d.]+))?", header="server", version_pat=r"Microsoft-IIS/([\d.]+)", weight=0.76, spoofable=True),
        _r("ws.caddy.header", "Caddy", C.WEB_SERVER, "ZeroSSL / Caddy", S.HTTP_HEADER, M.HEADER_REGEX, r"^Caddy\b", header="server", weight=0.74, spoofable=True),
        _r("ws.litespeed.header", "LiteSpeed", C.WEB_SERVER, "LiteSpeed Technologies", S.HTTP_HEADER, M.HEADER_REGEX, r"\bLiteSpeed\b", header="server", weight=0.75, spoofable=True),
        _r("rp.envoy.header", "Envoy", C.REVERSE_PROXY, "CNCF / Envoy", S.HTTP_HEADER, M.HEADER_REGEX, r"^envoy\b|x-envoy-upstream-service-time", header="server", weight=0.80, spoofable=True),
        _r("rp.envoy.xheader", "Envoy", C.REVERSE_PROXY, "CNCF / Envoy", S.HTTP_HEADER, M.HEADER_REGEX, r".+", header="x-envoy-upstream-service-time", weight=0.86),
        _r("rp.traefik.header", "Traefik", C.REVERSE_PROXY, "Traefik Labs", S.HTTP_HEADER, M.HEADER_REGEX, r"\btraefik\b", header="server", weight=0.78, spoofable=True),
        _r("rp.haproxy.cookie", "HAProxy", C.REVERSE_PROXY, "HAProxy Technologies", S.HTTP_COOKIE_NAME, M.COOKIE_NAME, r"^(?:SERVERID|HAPROXY_.*)$", weight=0.82),
        _r("rp.varnish.header", "Varnish Cache", C.REVERSE_PROXY, "Varnish Software", S.HTTP_HEADER, M.HEADER_REGEX, r"\bvarnish\b", header="via", weight=0.84),
        # --- 4.2 Frontend Frameworks ---
        _r("fe.nextjs.header", "Next.js", C.FRONTEND_FRAMEWORK, "Vercel", S.HTTP_HEADER, M.HEADER_REGEX, r"Next\.js(?:\s*([\d.]+))?", header="x-powered-by", version_pat=r"Next\.js\s*([\d.]+)", weight=0.82, spoofable=True),
        _r("fe.nextjs.html", "Next.js", C.FRONTEND_FRAMEWORK, "Vercel", S.HTTP_BODY_HTML, M.HTML_STRUCTURAL_REGEX, r"__NEXT_DATA__|/_next/static/|/_next/data/", weight=0.92),
        _r("fe.nextjs.js", "Next.js", C.FRONTEND_FRAMEWORK, "Vercel", S.JS_ASSET, M.ASSET_PATH_REGEX, r"/_next/static/|_buildManifest\.js", weight=0.90),
        _r("fe.react.html", "React", C.FRONTEND_FRAMEWORK, "Meta", S.HTTP_BODY_HTML, M.HTML_STRUCTURAL_REGEX, r"data-reactroot|data-reactid", weight=0.88),
        _r("fe.react.js", "React", C.FRONTEND_FRAMEWORK, "Meta", S.JS_GLOBAL_IDENTIFIER, M.JS_GLOBAL_REGEX, r"__REACT_DEVTOOLS_GLOBAL_HOOK__|react\.production\.min\.js|react-dom(?:\.production\.min)?\.js|React\.createElement", weight=0.88),
        _r("fe.react.banner", "React", C.FRONTEND_FRAMEWORK, "Meta", S.JS_BANNER, M.JS_BANNER_REGEX, r"/\*!?\s*React\s+v?([\d.]+)", version_pat=r"React\s+v?([\d.]+)", weight=0.95),
        _r("fe.vue.html", "Vue.js", C.FRONTEND_FRAMEWORK, "Vue.js Core", S.HTTP_BODY_HTML, M.HTML_STRUCTURAL_REGEX, r"data-v-[a-f0-9]{6,8}|id=\"__nuxt\"", weight=0.86),
        _r("fe.vue.js", "Vue.js", C.FRONTEND_FRAMEWORK, "Vue.js Core", S.JS_GLOBAL_IDENTIFIER, M.JS_GLOBAL_REGEX, r"__VUE__|vue\.runtime(?:\.min)?\.js|vue\.global(?:\.prod)?\.js", weight=0.88),
        _r("fe.vue.banner", "Vue.js", C.FRONTEND_FRAMEWORK, "Vue.js Core", S.JS_BANNER, M.JS_BANNER_REGEX, r"Vue\.js\s+v?([\d.]+)", version_pat=r"Vue\.js\s+v?([\d.]+)", weight=0.95),
        _r("fe.nuxt.html", "Nuxt", C.FRONTEND_FRAMEWORK, "NuxtLabs", S.HTTP_BODY_HTML, M.HTML_STRUCTURAL_REGEX, r"window\.__NUXT__|/_nuxt/", weight=0.92),
        _r("fe.angular.html", "Angular", C.FRONTEND_FRAMEWORK, "Google", S.HTTP_BODY_HTML, M.HTML_STRUCTURAL_REGEX, r"\bng-version=[\"']([\d.]+)[\"']|ng-app\b", version_pat=r"ng-version=[\"']([\d.]+)[\"']", weight=0.94),
        _r("fe.angular.js", "Angular", C.FRONTEND_FRAMEWORK, "Google", S.JS_GLOBAL_IDENTIFIER, M.JS_MODULE_REGEX, r"@angular/core(?:/|\s+v?([\d.]+))?", version_pat=r"@angular/core.*?v?([\d.]+)", weight=0.88),
        _r("fe.svelte.html", "Svelte", C.FRONTEND_FRAMEWORK, "Svelte", S.HTTP_BODY_HTML, M.HTML_STRUCTURAL_REGEX, r"class=[\"'][^\"']*\bsvelte-[a-z0-9]{4,}\b", weight=0.84),
        _r("fe.sveltekit.js", "SvelteKit", C.FRONTEND_FRAMEWORK, "Svelte", S.ASSET_URL_PATH, M.ASSET_PATH_REGEX, r"/_app/immutable/|__sveltekit_", weight=0.92),
        _r("fe.astro.meta", "Astro", C.FRONTEND_FRAMEWORK, "The Astro Technology Company", S.HTTP_META_TAG, M.HTML_META_REGEX, r"Astro\s*v?([\d.]+)?", version_pat=r"Astro\s*v?([\d.]+)", weight=0.95),
        _r("fe.gatsby.html", "Gatsby", C.FRONTEND_FRAMEWORK, "Netlify", S.HTTP_BODY_HTML, M.HTML_STRUCTURAL_REGEX, r"id=\"___gatsby\"|/gatsby-chunk-mapping\.json", weight=0.92),
        _r("fe.remix.html", "Remix", C.FRONTEND_FRAMEWORK, "Shopify", S.HTTP_BODY_HTML, M.HTML_STRUCTURAL_REGEX, r"window\.__remixContext|window\.__remixManifest", weight=0.92),
        # --- 4.3 JavaScript Libraries ---
        _r("js.jquery.banner", "jQuery", C.JS_LIBRARY, "OpenJS Foundation", S.JS_BANNER, M.JS_BANNER_REGEX, r"jQuery\s+v?([\d.]+)", version_pat=r"jQuery\s+v?([\d.]+)", weight=0.95),
        _r("js.jquery.asset", "jQuery", C.JS_LIBRARY, "OpenJS Foundation", S.ASSET_URL_PATH, M.ASSET_PATH_REGEX, r"jquery[-.]([\d.]+)?(?:\.min)?\.js", version_pat=r"jquery[-.]([\d.]+)", weight=0.84),
        _r("js.axios.js", "Axios", C.JS_LIBRARY, "Axios", S.JS_GLOBAL_IDENTIFIER, M.JS_MODULE_REGEX, r"\baxios\.create\s*\(|axios(?:@|[-.])([\d.]+)?", version_pat=r"axios(?:@|[-.])([\d.]+)", weight=0.88),
        _r("js.lodash.banner", "Lodash", C.JS_LIBRARY, "OpenJS Foundation", S.JS_BANNER, M.JS_BANNER_REGEX, r"Lodash\s+v?([\d.]+)|_\.VERSION\s*=\s*['\"]([\d.]+)['\"]", version_pat=r"([\d.]+)", weight=0.92),
        _r("js.moment.banner", "Moment.js", C.JS_LIBRARY, "OpenJS Foundation", S.JS_BANNER, M.JS_BANNER_REGEX, r"version\s*:\s*([\d.]+)\s*-\s*momentjs|moment[-.]([\d.]+)(?:\.min)?\.js", version_pat=r"([\d.]+)", weight=0.90),
        _r("js.dayjs.js", "Day.js", C.JS_LIBRARY, "iamkun", S.ASSET_URL_PATH, M.ASSET_PATH_REGEX, r"dayjs[@\-/]([\d.]+)?", version_pat=r"dayjs[@\-/]([\d.]+)", weight=0.84),
        _r("js.redux.js", "Redux", C.JS_LIBRARY, "Redux", S.JS_GLOBAL_IDENTIFIER, M.JS_GLOBAL_REGEX, r"__REDUX_DEVTOOLS_EXTENSION__|createStore\s*\(|configureStore\s*\(", weight=0.82),
        _r("js.zustand.js", "Zustand", C.JS_LIBRARY, "Poimandres", S.JS_GLOBAL_IDENTIFIER, M.JS_MODULE_REGEX, r"\bfrom\s+['\"]zustand['\"]|zustand/middleware", weight=0.84),
        _r("js.rxjs.js", "RxJS", C.JS_LIBRARY, "ReactiveX", S.JS_GLOBAL_IDENTIFIER, M.JS_MODULE_REGEX, r"BehaviorSubject|ReplaySubject|from\s+['\"]rxjs", weight=0.80),
        # --- 4.4 CSS & UI Frameworks ---
        _r("css.tailwind.asset", "Tailwind CSS", C.CSS_UI_FRAMEWORK, "Tailwind Labs", S.CSS_ASSET, M.CSS_PATTERN_REGEX, r"tailwindcss(?:\s+v?([\d.]+))?|--tw-ring-offset|--tw-bg-opacity", version_pat=r"tailwindcss\s+v?([\d.]+)", weight=0.90),
        _r("css.bootstrap.asset", "Bootstrap", C.CSS_UI_FRAMEWORK, "Bootstrap", S.CSS_ASSET, M.CSS_PATTERN_REGEX, r"Bootstrap\s+v?([\d.]+)|bootstrap(?:[-.]([\d.]+))?(?:\.min)?\.css", version_pat=r"Bootstrap\s+v?([\d.]+)|bootstrap[-.]([\d.]+)", weight=0.92),
        _r("css.bulma.asset", "Bulma", C.CSS_UI_FRAMEWORK, "Bulma", S.CSS_ASSET, M.CSS_PATTERN_REGEX, r"bulma(?:\.io|\s+v?([\d.]+))", version_pat=r"bulma\s+v?([\d.]+)", weight=0.88),
        _r("css.foundation.asset", "Foundation", C.CSS_UI_FRAMEWORK, "ZURB", S.CSS_ASSET, M.CSS_PATTERN_REGEX, r"foundation(?:\.min)?\.css|Foundation for Sites\s+([\d.]+)", version_pat=r"Foundation for Sites\s+([\d.]+)", weight=0.86),
        _r("css.mui.js", "Material UI", C.CSS_UI_FRAMEWORK, "MUI", S.JS_GLOBAL_IDENTIFIER, M.CSS_PATTERN_REGEX, r"\bMuiButton-root\b|@mui/material", weight=0.88),
        _r("css.chakra.js", "Chakra UI", C.CSS_UI_FRAMEWORK, "Chakra UI", S.HTTP_BODY_HTML, M.CSS_PATTERN_REGEX, r"\bchakra-ui\b|--chakra-colors-", weight=0.88),
        _r("css.antd.js", "Ant Design", C.CSS_UI_FRAMEWORK, "Ant Group", S.CSS_ASSET, M.CSS_PATTERN_REGEX, r"\bant-btn\b|\bant-layout\b", weight=0.84),
        # --- 4.5 Backend Frameworks & Runtimes ---
        _r("be.express.header", "Express", C.BACKEND_FRAMEWORK, "OpenJS Foundation", S.HTTP_HEADER, M.HEADER_REGEX, r"^Express$", header="x-powered-by", weight=0.78, spoofable=True),
        _r("be.nestjs.header", "NestJS", C.BACKEND_FRAMEWORK, "NestJS", S.HTTP_HEADER, M.HEADER_REGEX, r"\bNestJS\b", header="x-powered-by", weight=0.82, spoofable=True),
        _r("be.fastify.header", "Fastify", C.BACKEND_FRAMEWORK, "OpenJS Foundation", S.HTTP_HEADER, M.HEADER_REGEX, r"\bfastify\b", header="x-powered-by", weight=0.80, spoofable=True),
        _r("be.django.cookie", "Django", C.BACKEND_FRAMEWORK, "Django Software Foundation", S.HTTP_COOKIE_NAME, M.COOKIE_NAME, r"^csrftoken$", weight=0.72, fp_note="csrftoken cookie name alone can overlap; corroborate with HTML csrfmiddlewaretoken."),
        _r("be.django.html", "Django", C.BACKEND_FRAMEWORK, "Django Software Foundation", S.HTTP_BODY_HTML, M.HTML_STRUCTURAL_REGEX, r"csrfmiddlewaretoken|__admin_media_prefix__", weight=0.90),
        _r("be.flask.header", "Flask", C.BACKEND_FRAMEWORK, "Pallets", S.HTTP_HEADER, M.HEADER_REGEX, r"^Werkzeug(?:/([\d.]+))?", header="server", version_pat=r"Werkzeug/([\d.]+)", weight=0.75, fp_note="Werkzeug indicates Python WSGI debug/server commonly powering Flask."),
        _r("be.fastapi.spec", "FastAPI", C.BACKEND_FRAMEWORK, "Tiangolo", S.OPENAPI_SPECIFICATION, M.SPEC_METADATA_MATCH, r"\"x-fastapi\"|SwaggerUI.*FastAPI|FastAPI", weight=0.86),
        _r("be.uvicorn.header", "Uvicorn", C.BACKEND_FRAMEWORK, "Encode", S.HTTP_HEADER, M.HEADER_REGEX, r"^uvicorn\b", header="server", weight=0.82, spoofable=True),
        _r("be.laravel.cookie", "Laravel", C.BACKEND_FRAMEWORK, "Laravel", S.HTTP_COOKIE_NAME, M.COOKIE_NAME, r"^laravel_session$", weight=0.92),
        _r("be.symfony.cookie", "Symfony", C.BACKEND_FRAMEWORK, "SensioLabs", S.HTTP_HEADER, M.HEADER_REGEX, r".+", header="x-debug-token", weight=0.84),
        _r("be.rails.cookie", "Ruby on Rails", C.BACKEND_FRAMEWORK, "Rails Core", S.HTTP_HEADER, M.HEADER_REGEX, r".+", header="x-runtime", weight=0.55, fp_note="X-Runtime is weak unless paired with Rails CSRF meta or cookie signals."),
        _r("be.rails.html", "Ruby on Rails", C.BACKEND_FRAMEWORK, "Rails Core", S.HTTP_META_TAG, M.HTML_META_REGEX, r"csrf-param.*authenticity_token|rails-ujs", weight=0.90),
        _r("be.aspnet.header", "ASP.NET Core", C.BACKEND_FRAMEWORK, "Microsoft", S.HTTP_HEADER, M.HEADER_REGEX, r"ASP\.NET(?:\s*([\d.]+))?", header="x-powered-by", version_pat=r"ASP\.NET\s*([\d.]+)", weight=0.84, spoofable=True),
        _r("be.spring.header", "Spring Boot", C.BACKEND_FRAMEWORK, "VMware / Broadcom", S.HTTP_HEADER, M.HEADER_REGEX, r".+", header="x-application-context", weight=0.88),
        _r("be.spring.body", "Spring Boot", C.BACKEND_FRAMEWORK, "VMware / Broadcom", S.HTTP_BODY_HTML, M.HTML_STRUCTURAL_REGEX, r"Whitelabel Error Page", weight=0.88),
        _r("be.phoenix.cookie", "Phoenix", C.BACKEND_FRAMEWORK, "Phoenix Framework", S.HTTP_COOKIE_NAME, M.COOKIE_NAME, r"^_phoenix_key$", weight=0.88),
        # --- 4.6 CMS Platforms ---
        _r("cms.wp.meta", "WordPress", C.CMS_PLATFORM, "WordPress Foundation", S.HTTP_META_TAG, M.HTML_META_REGEX, r"WordPress\s*([\d.]+)?", version_pat=r"WordPress\s*([\d.]+)", weight=0.96),
        _r("cms.wp.html", "WordPress", C.CMS_PLATFORM, "WordPress Foundation", S.HTTP_BODY_HTML, M.HTML_STRUCTURAL_REGEX, r"/wp-content/(?:themes|plugins)/|/wp-includes/js/|/wp-json/", weight=0.92),
        _r("cms.drupal.header", "Drupal", C.CMS_PLATFORM, "Drupal Association", S.HTTP_HEADER, M.HEADER_REGEX, r"Drupal\s*([\d.]+)?", header="x-generator", version_pat=r"Drupal\s*([\d.]+)", weight=0.92),
        _r("cms.drupal.html", "Drupal", C.CMS_PLATFORM, "Drupal Association", S.HTTP_BODY_HTML, M.HTML_STRUCTURAL_REGEX, r"Drupal\.settings|/sites/default/files/", weight=0.90),
        _r("cms.joomla.meta", "Joomla", C.CMS_PLATFORM, "Open Source Matters", S.HTTP_META_TAG, M.HTML_META_REGEX, r"Joomla!\s*([\d.]+)?", version_pat=r"Joomla!\s*([\d.]+)", weight=0.94),
        _r("cms.shopify.header", "Shopify", C.CMS_PLATFORM, "Shopify", S.HTTP_HEADER, M.HEADER_REGEX, r".+", header="x-shopid", weight=0.95),
        _r("cms.ghost.meta", "Ghost", C.CMS_PLATFORM, "Ghost Foundation", S.HTTP_META_TAG, M.HTML_META_REGEX, r"Ghost\s*([\d.]+)?", version_pat=r"Ghost\s*([\d.]+)", weight=0.94),
        _r("cms.strapi.spec", "Strapi", C.CMS_PLATFORM, "Strapi", S.HTTP_HEADER, M.HEADER_REGEX, r"Strapi", header="x-powered-by", weight=0.90, spoofable=True),
        # --- 4.7 Build Systems & Bundlers ---
        _r("bld.webpack.js", "Webpack", C.BUILD_TOOL_BUNDLER, "OpenJS Foundation", S.BUILD_MANIFEST, M.BUNDLE_CHUNK_REGEX, r"webpackChunk|__webpack_require__|webpackJsonp", weight=0.92),
        _r("bld.vite.js", "Vite", C.BUILD_TOOL_BUNDLER, "VoidZero", S.BUILD_MANIFEST, M.BUNDLE_CHUNK_REGEX, r"/@vite/client|__vite_is_modern_browser|import\.meta\.env", weight=0.92),
        _r("bld.rollup.js", "Rollup", C.BUILD_TOOL_BUNDLER, "Rollup", S.BUILD_MANIFEST, M.BUNDLE_CHUNK_REGEX, r"__rollup__|rollup-plugin", weight=0.84),
        _r("bld.esbuild.js", "esbuild", C.BUILD_TOOL_BUNDLER, "esbuild", S.JS_ASSET, M.BUNDLE_CHUNK_REGEX, r"__toESM\s*\(|__commonJS\s*\(", weight=0.80),
        _r("bld.parcel.js", "Parcel", C.BUILD_TOOL_BUNDLER, "Parcel", S.JS_GLOBAL_IDENTIFIER, M.BUNDLE_CHUNK_REGEX, r"parcelRequire[0-9a-zA-Z]*", weight=0.90),
        _r("bld.turbopack.js", "Turbopack", C.BUILD_TOOL_BUNDLER, "Vercel", S.JS_GLOBAL_IDENTIFIER, M.BUNDLE_CHUNK_REGEX, r"__TURBOPACK__|turbopack", weight=0.90),
        # --- 4.8 API & Application Technologies ---
        _r("api.graphql.sig", "GraphQL", C.API_TECHNOLOGY, "GraphQL Foundation", S.API_ENDPOINT_PATTERN, M.STAGE_SIGNAL_MAP, r"/graphql|graphql_query|application/graphql", weight=0.92),
        _r("api.graphql.body", "GraphQL", C.API_TECHNOLOGY, "GraphQL Foundation", S.HTTP_RESPONSE_METADATA, M.RESPONSE_METADATA_MATCH, r'"__schema"|graphql_query|application/graphql|/graphql\b', weight=0.88),
        _r("api.grpc.sig", "gRPC", C.API_TECHNOLOGY, "CNCF", S.HTTP_HEADER, M.HEADER_REGEX, r"application/grpc", header="content-type", weight=0.94),
        _r("api.websocket.sig", "WebSocket", C.API_TECHNOLOGY, "IETF", S.APP_COMMUNICATION_RELATION, M.STAGE_SIGNAL_MAP, r"wss?://|new\s+WebSocket\s*\(", weight=0.90),
        _r("api.sse.sig", "Server-Sent Events", C.API_TECHNOLOGY, "WHATWG", S.HTTP_HEADER, M.HEADER_REGEX, r"text/event-stream", header="content-type", weight=0.94),
        _r("api.openapi.spec", "OpenAPI / Swagger UI", C.API_TECHNOLOGY, "OpenAPI Initiative", S.OPENAPI_SPECIFICATION, M.SPEC_METADATA_MATCH, r"openapi|swagger", weight=0.94),
        # --- 4.9 Auth & Identity Technologies ---
        _r("auth.oauth2.ref", "OAuth 2.0", C.AUTH_IDENTITY, "IETF", S.OPENAPI_SPECIFICATION, M.SPEC_METADATA_MATCH, r"\boauth2\b|authorizationCode|clientCredentials", weight=0.90),
        _r("auth.oidc.ref", "OpenID Connect", C.AUTH_IDENTITY, "OpenID Foundation", S.API_ENDPOINT_PATTERN, M.STAGE_SIGNAL_MAP, r"\.well-known/openid-configuration|openIdConnect", weight=0.94),
        _r("auth.keycloak.ref", "Keycloak", C.AUTH_IDENTITY, "CNCF / Red Hat", S.API_ENDPOINT_PATTERN, M.ASSET_PATH_REGEX, r"/realms/[^/]+/protocol/openid-connect|keycloak\.js", weight=0.92),
        _r("auth.keycloak.html", "Keycloak", C.AUTH_IDENTITY, "CNCF / Red Hat", S.HTTP_BODY_HTML, M.HTML_STRUCTURAL_REGEX, r"/realms/[^/\"']+/protocol/openid-connect|\bKeycloak\b", weight=0.84),
        _r("auth.auth0.ref", "Auth0", C.AUTH_IDENTITY, "Okta", S.APP_COMMUNICATION_RELATION, M.ASSET_PATH_REGEX, r"\.auth0\.com|@auth0/auth0-spa-js|Auth0Lock", weight=0.94),
        _r("auth.auth0.html", "Auth0", C.AUTH_IDENTITY, "Okta", S.HTTP_BODY_HTML, M.HTML_STRUCTURAL_REGEX, r"\.auth0\.com|\bAuth0Lock\b|@auth0/|\bAuth0\b", weight=0.88),
        _r("auth.okta.ref", "Okta", C.AUTH_IDENTITY, "Okta", S.APP_COMMUNICATION_RELATION, M.ASSET_PATH_REGEX, r"\.okta\.com/oauth2|@okta/okta-auth-js", weight=0.94),
        _r("auth.firebase.ref", "Firebase Authentication", C.AUTH_IDENTITY, "Google", S.JS_GLOBAL_IDENTIFIER, M.JS_MODULE_REGEX, r"identitytoolkit\.googleapis\.com|firebase/auth", weight=0.92),
        # --- 4.10 Database & Storage (Explicit Evidence Only) ---
        _r("db.postgres.err", "PostgreSQL", C.DATABASE_STORAGE, "PostgreSQL Global Development Group", S.HTTP_RESPONSE_METADATA, M.RESPONSE_METADATA_MATCH, r"\bPostgreSQL(?:\s+([\d.]+))?|PG::[A-Za-z]+Error|psycopg2\.", version_pat=r"PostgreSQL\s+([\d.]+)", weight=0.88),
        _r("db.mysql.err", "MySQL", C.DATABASE_STORAGE, "Oracle", S.HTTP_RESPONSE_METADATA, M.RESPONSE_METADATA_MATCH, r"\bMySQL(?:\s+Server\s+([\d.]+))?|mysqli_|SQL syntax.*MariaDB|You have an error in your SQL syntax", version_pat=r"MySQL\s+Server\s+([\d.]+)", weight=0.86),
        _r("db.redis.err", "Redis", C.DATABASE_STORAGE, "Redis Ltd.", S.NETWORK_SERVICE_BANNER, M.RESPONSE_METADATA_MATCH, r"redis_version:([\d.]+)|ERR wrong number of arguments|NOSCRIPT", version_pat=r"redis_version:([\d.]+)", weight=0.90),
        _r("db.mongo.err", "MongoDB", C.DATABASE_STORAGE, "MongoDB Inc.", S.NETWORK_SERVICE_BANNER, M.RESPONSE_METADATA_MATCH, r"MongoServerError|It looks like you are trying to access MongoDB", weight=0.88),
        _r("db.elastic.banner", "Elasticsearch", C.DATABASE_STORAGE, "Elastic", S.HTTP_HEADER, M.HEADER_REGEX, r".+", header="x-elastic-product", weight=0.94),
        _r("db.s3.header", "Amazon S3", C.DATABASE_STORAGE, "Amazon Web Services", S.HTTP_HEADER, M.HEADER_REGEX, r"^AmazonS3$", header="server", weight=0.92),
        # --- 4.11 CDN, Hosting & Edge (Conservative Correlation Only) ---
        _r("cdn.cloudflare.header", "Cloudflare", C.CDN_HOSTING_EDGE, "Cloudflare", S.HTTP_HEADER, M.HEADER_REGEX, r".+", header="cf-ray", weight=0.94),
        _r("cdn.cloudflare.server", "Cloudflare", C.CDN_HOSTING_EDGE, "Cloudflare", S.HTTP_HEADER, M.HEADER_REGEX, r"^cloudflare$", header="server", weight=0.86, spoofable=True),
        _r("cdn.cloudfront.header", "AWS CloudFront", C.CDN_HOSTING_EDGE, "Amazon Web Services", S.HTTP_HEADER, M.HEADER_REGEX, r".+", header="x-amz-cf-id", weight=0.94),
        _r("cdn.fastly.header", "Fastly", C.CDN_HOSTING_EDGE, "Fastly", S.HTTP_HEADER, M.HEADER_REGEX, r".+", header="x-fastly-request-id", weight=0.94),
        _r("cdn.akamai.header", "Akamai", C.CDN_HOSTING_EDGE, "Akamai Technologies", S.HTTP_HEADER, M.HEADER_REGEX, r".+", header="x-akamai-transformed", weight=0.92),
        _r("cdn.vercel.header", "Vercel", C.CDN_HOSTING_EDGE, "Vercel", S.HTTP_HEADER, M.HEADER_REGEX, r".+", header="x-vercel-id", weight=0.95),
        _r("cdn.netlify.header", "Netlify", C.CDN_HOSTING_EDGE, "Netlify", S.HTTP_HEADER, M.HEADER_REGEX, r"^Netlify$", header="server", weight=0.92),
        # --- 4.12 Analytics, Monitoring & Third-Party Integrations ---
        _r("an.ga.asset", "Google Analytics", C.ANALYTICS_MONITORING, "Google", S.ASSET_URL_PATH, M.ASSET_PATH_REGEX, r"google-analytics\.com/(?:analytics|ga)\.js|gtag/js", weight=0.92),
        _r("an.gtm.asset", "Google Tag Manager", C.ANALYTICS_MONITORING, "Google", S.ASSET_URL_PATH, M.ASSET_PATH_REGEX, r"googletagmanager\.com/gtm\.js", weight=0.94),
        _r("an.sentry.js", "Sentry", C.ANALYTICS_MONITORING, "Functional Software", S.JS_GLOBAL_IDENTIFIER, M.JS_GLOBAL_REGEX, r"__SENTRY__|Sentry\.init\s*\(|@sentry/browser\s+([\d.]+)", version_pat=r"@sentry/browser\s+([\d.]+)", weight=0.92),
        _r("an.sentry.cdn", "Sentry", C.ANALYTICS_MONITORING, "Functional Software", S.ASSET_URL_PATH, M.ASSET_PATH_REGEX, r"sentry-cdn\.com/([\d.]+)?|browser\.sentry", version_pat=r"sentry-cdn\.com/([\d.]+)", weight=0.92),
        _r("an.datadog.js", "Datadog", C.ANALYTICS_MONITORING, "Datadog", S.JS_GLOBAL_IDENTIFIER, M.ASSET_PATH_REGEX, r"datadoghq\.com|DD_RUM\.init", weight=0.92),
        _r("an.newrelic.js", "New Relic", C.ANALYTICS_MONITORING, "New Relic", S.JS_GLOBAL_IDENTIFIER, M.JS_GLOBAL_REGEX, r"NREUM\.info|newrelic\.com/nr-", weight=0.92),
        _r("an.segment.js", "Segment", C.ANALYTICS_MONITORING, "Twilio", S.JS_GLOBAL_IDENTIFIER, M.ASSET_PATH_REGEX, r"cdn\.segment\.com|analytics\.identify\(", weight=0.90),
        # --- 4.13 Language & Runtime Indicators ---
        _r("lang.php.header", "PHP", C.LANGUAGE_RUNTIME, "The PHP Group", S.HTTP_HEADER, M.HEADER_REGEX, r"PHP(?:/([\d.]+))?", header="x-powered-by", version_pat=r"PHP/([\d.]+)", weight=0.84, spoofable=True),
        _r("lang.php.cookie", "PHP", C.LANGUAGE_RUNTIME, "The PHP Group", S.HTTP_COOKIE_NAME, M.COOKIE_NAME, r"^PHPSESSID$", weight=0.86),
        _r("lang.python.header", "Python", C.LANGUAGE_RUNTIME, "Python Software Foundation", S.HTTP_HEADER, M.HEADER_REGEX, r"Python(?:/([\d.]+))?", header="server", version_pat=r"Python/([\d.]+)", weight=0.82),
        _r("lang.java.cookie", "Java", C.LANGUAGE_RUNTIME, "Oracle / OpenJDK", S.HTTP_COOKIE_NAME, M.COOKIE_NAME, r"^JSESSIONID$", weight=0.80, fp_note="JSESSIONID indicates Java Servlet / JVM runtime, not a specific framework."),
        _r("lang.typescript.map", "TypeScript", C.LANGUAGE_RUNTIME, "Microsoft", S.SOURCE_MAP_REFERENCE, M.ASSET_PATH_REGEX, r"\.tsx?(?:\?|$)|tsconfig", weight=0.86),
        _r("lang.go.header", "Go", C.LANGUAGE_RUNTIME, "Google", S.HTTP_HEADER, M.HEADER_REGEX, r"Go-http-client/([\d.]+)", header="server", version_pat=r"Go-http-client/([\d.]+)", weight=0.80),
        _r("lang.nodejs.header", "Node.js", C.LANGUAGE_RUNTIME, "OpenJS Foundation", S.HTTP_HEADER, M.HEADER_REGEX, r"^Express$", header="x-powered-by", weight=0.72),
    ]


class TechRuleCatalogue:
    """Indexed, hot-reloadable repository of built-in and local technology rules."""

    def __init__(self) -> None:
        self.version: str = "3.8.0"
        self._rules: Dict[str, TechRule] = {}
        self._compiled: Dict[str, Pattern[str]] = {}
        self._compiled_version: Dict[str, Pattern[str]] = {}
        self._by_header: Dict[str, List[TechRule]] = {}
        self._by_method: Dict[RuleMatchingMethod, List[TechRule]] = {}
        self._catalogue_cache: Dict[str, TechIdentity] = {}
        self._init_builtin()

    def _init_builtin(self) -> None:
        for _alias, (cname, vendor, cat, is_3p) in CANONICAL_TECH_ALIASES.items():
            ident = normalize_tech_identity(cname, cat, vendor)
            ident.is_third_party_integration = is_3p
            self._catalogue_cache[ident.tech_id] = ident

        for rule in build_builtin_rules():
            self.add_rule(rule, strict=True)

    def _rebuild_indexes(self) -> None:
        self._by_header.clear()
        self._by_method.clear()
        for r in self._rules.values():
            if not r.enabled:
                continue
            if r.matching_method == RuleMatchingMethod.HEADER_REGEX and r.header_name:
                self._by_header.setdefault(r.header_name.lower(), []).append(r)
            else:
                self._by_method.setdefault(r.matching_method, []).append(r)

    def add_rule(self, rule: TechRule, *, strict: bool = True) -> TechRule:
        comp = validate_safe_regex(rule.pattern, strict=strict)
        comp_v: Optional[Pattern[str]] = None
        if rule.version_pattern:
            comp_v = validate_safe_regex(rule.version_pattern, strict=strict)
        self._rules[rule.rule_id] = rule
        self._compiled[rule.rule_id] = comp
        if comp_v:
            self._compiled_version[rule.rule_id] = comp_v
        if rule.tech_id not in self._catalogue_cache:
            self._catalogue_cache[rule.tech_id] = normalize_tech_identity(rule.technology_name, rule.category, rule.vendor)
        self._rebuild_indexes()
        return rule

    def set_rule_enabled(self, rule_id: str, enabled: bool) -> bool:
        rule = self._rules.get(rule_id)
        if not rule:
            return False
        rule.enabled = enabled
        self._rebuild_indexes()
        return True

    def list_rules(
        self,
        *,
        category: Optional[str] = None,
        enabled_only: bool = False,
        limit: int = 500,
        offset: int = 0,
    ) -> List[TechRule]:
        rows = []
        for r in sorted(self._rules.values(), key=lambda x: (-x.priority, x.rule_id)):
            if enabled_only and not r.enabled:
                continue
            if category and r.category.value != category.lower():
                continue
            rows.append(r)
        return rows[offset : offset + limit]

    def list_catalogue(self, *, category: Optional[str] = None, limit: int = 500, offset: int = 0) -> List[TechIdentity]:
        rows = [
            c
            for c in sorted(self._catalogue_cache.values(), key=lambda x: (x.category.value, x.canonical_name))
            if not category or c.category.value == category.lower()
        ]
        return rows[offset : offset + limit]

    def get_compiled(self, rule_id: str) -> Optional[Pattern[str]]:
        return self._compiled.get(rule_id)

    def get_compiled_version(self, rule_id: str) -> Optional[Pattern[str]]:
        return self._compiled_version.get(rule_id)

    def header_rules_for(self, header_name: str) -> List[TechRule]:
        return self._by_header.get(header_name.lower(), [])

    def method_rules(self, method: RuleMatchingMethod) -> List[TechRule]:
        return self._by_method.get(method, [])

    def extract_version(self, rule: TechRule, text: str, regex_match: Optional[re.Match]) -> Optional[str]:
        if rule.rule_id in self._compiled_version:
            vm = self._compiled_version[rule.rule_id].search(text[:8192])
            if vm and vm.groups():
                for g in vm.groups():
                    nv = normalize_version_string(g)
                    if nv:
                        return nv
        if regex_match and regex_match.groups():
            for g in regex_match.groups():
                nv = normalize_version_string(g)
                if nv:
                    return nv
        return None

    def import_rules_json(
        self,
        raw_json: str,
        *,
        validation_mode: RuleValidationMode = RuleValidationMode.STRICT_SAFE_REGEX,
    ) -> Tuple[List[TechRule], List[str]]:
        data = json.loads(raw_json)
        items = data if isinstance(data, list) else data.get("rules", [])
        if not isinstance(items, list):
            raise ValueError("Imported rule payload must be a JSON array or {'rules': [...]}.")
        strict = validation_mode == RuleValidationMode.STRICT_SAFE_REGEX
        imported: List[TechRule] = []
        errors: List[str] = []
        for idx, entry in enumerate(items[:200]):
            try:
                if not isinstance(entry, dict):
                    raise ValueError("Rule item must be a JSON object.")
                tname = str(entry.get("technology_name") or "").strip()
                cat = TechCategory(str(entry.get("category") or "unknown_unclassified"))
                vendor = str(entry.get("vendor") or "Custom")
                ident = normalize_tech_identity(tname, cat, vendor)
                rid = str(entry.get("rule_id") or f"user.{ident.tech_id.split(':')[-1]}.{idx}")
                rule = TechRule(
                    rule_id=rid,
                    rule_name=str(entry.get("rule_name") or f"{ident.canonical_name} (custom)"),
                    tech_id=ident.tech_id,
                    technology_name=ident.canonical_name,
                    category=cat,
                    vendor=vendor,
                    evidence_source=TechEvidenceSource(str(entry.get("evidence_source") or "http_header")),
                    matching_method=RuleMatchingMethod(str(entry.get("matching_method") or "header_regex")),
                    header_name=entry.get("header_name"),
                    pattern=str(entry.get("pattern") or ""),
                    version_pattern=entry.get("version_pattern"),
                    confidence_weight=float(entry.get("confidence_weight", 0.80)),
                    priority=int(entry.get("priority", 50)),
                    rule_version=str(entry.get("rule_version") or "1.0.0"),
                    enabled=bool(entry.get("enabled", True)),
                    is_builtin=False,
                    false_positive_notes=str(entry.get("false_positive_notes") or ""),
                    documentation=str(entry.get("documentation") or "User-supplied local rule"),
                )
                self.add_rule(rule, strict=strict)
                imported.append(rule)
            except Exception as exc:
                errors.append(f"Rule index {idx}: {exc}")
        if imported:
            parts = self.version.split(".")
            self.version = f"{parts[0]}.{parts[1]}.{int(parts[2]) + 1}"
        return imported, errors

    def export_rules_json(self, *, builtin_included: bool = True) -> str:
        rows = [
            r.model_dump(mode="json")
            for r in sorted(self._rules.values(), key=lambda x: x.rule_id)
            if builtin_included or not r.is_builtin
        ]
        return json.dumps({"rule_catalogue_version": self.version, "total_rules": len(rows), "rules": rows}, indent=2)

    def test_rule_against_sample(self, rule_id: str, sample_text: str) -> Dict[str, Any]:
        rule = self._rules.get(rule_id)
        if not rule:
            raise ValueError(f"Rule '{rule_id}' not found.")
        pat = self._compiled.get(rule_id)
        if not pat:
            raise ValueError(f"Compiled regex for '{rule_id}' unavailable.")
        m = pat.search(sample_text[:32768])
        ver = self.extract_version(rule, sample_text, m) if m else None
        return {
            "rule_id": rule_id,
            "technology_name": rule.technology_name,
            "matched": bool(m),
            "matched_text": m.group(0)[:200] if m else None,
            "extracted_version": ver,
        }


tech_rule_catalogue = TechRuleCatalogue()
