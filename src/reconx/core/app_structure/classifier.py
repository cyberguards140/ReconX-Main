"""ReconX Stage 30 — Component and Architecture Classifier.

Classifies web application components into functional categories and infers
application architectures (SPA, SSR, CMS, Static) from frontend framework evidence.
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional
from urllib.parse import urlparse

from reconx.core.app_structure.models import (
    ApplicationArchitectureType,
    ApplicationPage,
    ApplicationRoute,
    ComponentCategory,
)

logger = logging.getLogger("reconx.core.app_structure.classifier")


class ComponentClassifier:
    """Classifies application pages and endpoints into functional component categories."""

    @classmethod
    def classify_page(cls, page: ApplicationPage) -> ComponentCategory:
        """Assign functional category based on path, status code, forms, and page title."""
        # 1. Error page
        if page.status_code in (404, 403, 500, 502, 503) or (
            page.title and any(err in page.title.lower() for err in ("404 not found", "error", "forbidden", "page not found"))
        ):
            return ComponentCategory.ERROR_PAGE

        # 2. Redirect page
        if page.status_code in (301, 302, 307, 308) or page.redirect_chain:
            return ComponentCategory.REDIRECT_PAGE

        path_lower = page.path.lower()

        # 3. Landing page
        if path_lower in ("/", "/index.html", "/index.php", "/home"):
            return ComponentCategory.LANDING_PAGE

        # 4. Authentication / Login
        if any(term in path_lower for term in ("/login", "/signin", "/auth", "/register", "/signup", "/oauth", "/sso", "/forgot-password")):
            return ComponentCategory.AUTH_PAGE

        # 5. Account / User Profile
        if any(term in path_lower for term in ("/account", "/profile", "/settings", "/dashboard", "/preferences", "/user/")):
            return ComponentCategory.ACCOUNT_PAGE

        # 6. Documentation
        if any(term in path_lower for term in ("/docs", "/documentation", "/api-docs", "/guide", "/manual", "/wiki", "/swagger")):
            return ComponentCategory.DOCUMENTATION

        # 7. Products / Store
        if any(term in path_lower for term in ("/product", "/item/", "/store", "/shop", "/cart", "/checkout", "/catalog")):
            return ComponentCategory.PRODUCT_PAGE

        # 8. Search
        if any(term in path_lower for term in ("/search", "/query", "/find")):
            return ComponentCategory.SEARCH_PAGE

        # 9. API Reference
        if any(term in path_lower for term in ("/api/", "/v1/", "/v2/", "/graphql", "/rest/")):
            return ComponentCategory.API_REFERENCE

        return ComponentCategory.CONTENT_PAGE


class ArchitectureClassifier:
    """Infers application architecture and rendering methodology from multi-signal evidence."""

    @classmethod
    def classify_architecture(
        cls,
        pages: List[ApplicationPage],
        routes: List[ApplicationRoute],
        detected_frameworks: Optional[List[str]] = None,
        generator_meta: Optional[str] = None,
    ) -> tuple[ApplicationArchitectureType, Optional[str], float]:
        """Infer application architecture, primary framework, and classification confidence."""
        frameworks_set = {f.lower().strip() for f in (detected_frameworks or []) if f.strip()}

        # Check documentation platforms
        if generator_meta and any(d in generator_meta.lower() for d in ("docusaurus", "mkdocs", "gitbook", "sphinx", "vuepress")):
            return ApplicationArchitectureType.DOCUMENTATION_PLATFORM, generator_meta, 0.95
        if any(d in frameworks_set for d in ("docusaurus", "mkdocs", "gitbook", "sphinx")):
            return ApplicationArchitectureType.DOCUMENTATION_PLATFORM, "documentation_engine", 0.90

        # Check CMS platforms
        if generator_meta and any(c in generator_meta.lower() for c in ("wordpress", "drupal", "joomla", "ghost", "shopify")):
            return ApplicationArchitectureType.CMS_DRIVEN, generator_meta, 0.95
        if any(c in frameworks_set for c in ("wordpress", "drupal", "joomla", "ghost", "shopify")):
            return ApplicationArchitectureType.CMS_DRIVEN, "cms", 0.90

        # Check Hybrid SSR frameworks (Next.js, Nuxt, SvelteKit, Remix, Astro)
        if any(h in frameworks_set for h in ("nextjs", "next.js", "nuxt", "sveltekit", "remix", "astro")):
            primary = next((h for h in ("nextjs", "nuxt", "sveltekit", "remix", "astro") if h in frameworks_set), "hybrid_ssr")
            return ApplicationArchitectureType.HYBRID_SSR, primary, 0.92

        # Check Single Page Applications (React Router, Vue Router, Angular)
        if routes or any(s in frameworks_set for h in ("react", "vue", "angular", "svelte") for s in frameworks_set if h in s):
            primary = "spa_framework"
            if "react" in frameworks_set:
                primary = "react"
            elif "vue" in frameworks_set:
                primary = "vue"
            elif "angular" in frameworks_set:
                primary = "angular"
            return ApplicationArchitectureType.SPA, primary, 0.88

        # Check Static Websites (pages have minimal script tags, traditional HTML)
        if len(pages) > 0 and len(routes) == 0:
            return ApplicationArchitectureType.STATIC_WEBSITE, None, 0.75

        return ApplicationArchitectureType.SERVER_RENDERED, None, 0.70
