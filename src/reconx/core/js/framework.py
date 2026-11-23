"""ReconX Stage 26 — JavaScript Framework Fingerprinting & SPA Architecture Engine.

Detects frontend libraries, frameworks, bundlers, and architecture footprints
(React, Next.js, Vue, Nuxt, Angular, Svelte, Vite, Webpack) with evidence tracking.
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional, Set, Tuple

from reconx.core.js.models import (
    ApplicationArchitecture,
    FrameworkObservation,
    FrontendFramework,
    ReferenceConfidence,
    SpaArchitectureObservation,
)

logger = logging.getLogger("reconx.core.js.framework")

FRAMEWORK_SIGNATURES = {
    FrontendFramework.NEXTJS: [
        ("__NEXT_DATA__", ReferenceConfidence.CONFIRMED),
        ("/_next/static/", ReferenceConfidence.CONFIRMED),
        ("next/router", ReferenceConfidence.HIGH),
        ("next/link", ReferenceConfidence.HIGH),
    ],
    FrontendFramework.NUXT: [
        ("__NUXT__", ReferenceConfidence.CONFIRMED),
        ("/_nuxt/", ReferenceConfidence.CONFIRMED),
        ("nuxt-link", ReferenceConfidence.HIGH),
    ],
    FrontendFramework.REACT: [
        ("React.createElement", ReferenceConfidence.HIGH),
        ("__REACT_DEVTOOLS_GLOBAL_HOOK__", ReferenceConfidence.CONFIRMED),
        ("react-dom", ReferenceConfidence.HIGH),
        ("_reactRootContainer", ReferenceConfidence.CONFIRMED),
    ],
    FrontendFramework.VUE: [
        ("Vue.createApp", ReferenceConfidence.HIGH),
        ("__VUE__", ReferenceConfidence.CONFIRMED),
        ("__VUE_DEVTOOLS_GLOBAL_HOOK__", ReferenceConfidence.CONFIRMED),
        ("v-model", ReferenceConfidence.MEDIUM),
    ],
    FrontendFramework.ANGULAR: [
        ("ng-version", ReferenceConfidence.CONFIRMED),
        ("platformBrowserDynamic", ReferenceConfidence.HIGH),
        ("@angular/core", ReferenceConfidence.HIGH),
    ],
    FrontendFramework.SVELTEKIT: [
        ("_app/immutable", ReferenceConfidence.CONFIRMED),
        ("__svelte__", ReferenceConfidence.HIGH),
    ],
    FrontendFramework.SVELTE: [
        ("svelte-", ReferenceConfidence.MEDIUM),
        ("__svelte__", ReferenceConfidence.HIGH),
    ],
    FrontendFramework.ASTRO: [
        ("astro-island", ReferenceConfidence.CONFIRMED),
        ("data-astro-", ReferenceConfidence.HIGH),
    ],
    FrontendFramework.WEBPACK: [
        ("webpackChunk", ReferenceConfidence.CONFIRMED),
        ("__webpack_require__", ReferenceConfidence.CONFIRMED),
    ],
    FrontendFramework.VITE: [
        ("@vite/client", ReferenceConfidence.CONFIRMED),
        ("vite/preload", ReferenceConfidence.CONFIRMED),
    ],
}


class FrameworkFingerprintEngine:
    """Discovers client-side application technologies and classifies SPA architecture."""

    @classmethod
    def fingerprint(
        cls,
        code_or_html: str,
        asset_url: str,
    ) -> List[FrameworkObservation]:
        """Detect frontend frameworks and bundlers in a script or HTML document.
        
        Args:
            code_or_html: Raw JavaScript source code or page HTML string.
            asset_url: URL of the asset being analyzed.
            
        Returns:
            List of FrameworkObservation records.
        """
        if not code_or_html:
            return []

        observations: List[FrameworkObservation] = []

        for fw, sigs in FRAMEWORK_SIGNATURES.items():
            matched_evidence: List[str] = []
            highest_conf = ReferenceConfidence.LOW

            for sig, conf in sigs:
                if sig in code_or_html:
                    matched_evidence.append(f"Matched keyword: '{sig}'")
                    if conf == ReferenceConfidence.CONFIRMED:
                        highest_conf = ReferenceConfidence.CONFIRMED
                    elif conf == ReferenceConfidence.HIGH and highest_conf != ReferenceConfidence.CONFIRMED:
                        highest_conf = ReferenceConfidence.HIGH
                    elif conf == ReferenceConfidence.MEDIUM and highest_conf in (ReferenceConfidence.LOW, ReferenceConfidence.SPECULATIVE):
                        highest_conf = ReferenceConfidence.MEDIUM

            if matched_evidence:
                observations.append(FrameworkObservation(
                    framework=fw,
                    confidence=highest_conf,
                    evidence=matched_evidence,
                    detected_from_asset=asset_url,
                ))

        return observations

    @classmethod
    def classify_architecture(
        cls,
        target: str,
        frameworks: List[FrameworkObservation],
        routes_count: int,
        endpoints_count: int,
        raw_html: Optional[str] = None,
    ) -> SpaArchitectureObservation:
        """Classify client-side application architecture based on aggregated evidence."""
        fw_set = {f.framework for f in frameworks}
        evidence: List[str] = []

        arch_type = ApplicationArchitecture.UNKNOWN
        routing_type = "none"

        if FrontendFramework.NEXTJS in fw_set or FrontendFramework.NUXT in fw_set or FrontendFramework.SVELTEKIT in fw_set:
            arch_type = ApplicationArchitecture.HYBRID_SSR
            routing_type = "history_api"
            evidence.append("Modern Hybrid SSR framework detected (Next.js/Nuxt/SvelteKit)")

        elif FrontendFramework.REACT in fw_set or FrontendFramework.VUE in fw_set or FrontendFramework.ANGULAR in fw_set:
            if routes_count > 0:
                arch_type = ApplicationArchitecture.CLIENT_RENDERED_SPA
                routing_type = "history_api"
                evidence.append(f"Client-rendered SPA framework with {routes_count} client-side routes")
            else:
                arch_type = ApplicationArchitecture.STATIC_FRONTEND
                routing_type = "none"
                evidence.append("Frontend framework embedded without dedicated routing library")

        elif FrontendFramework.ASTRO in fw_set:
            arch_type = ApplicationArchitecture.STATIC_FRONTEND
            routing_type = "none"
            evidence.append("Static island-based framework detected (Astro)")

        else:
            if routes_count > 0:
                arch_type = ApplicationArchitecture.CLIENT_RENDERED_SPA
                routing_type = "history_api"
                evidence.append("SPA client-side routes identified without specific framework match")
            else:
                arch_type = ApplicationArchitecture.TRADITIONAL_SERVER_RENDERED
                routing_type = "server"
                evidence.append("Standard server-rendered application structure")

        return SpaArchitectureObservation(
            target=target,
            architecture_type=arch_type,
            routing_type=routing_type,
            frameworks_detected=list(fw_set),
            dynamic_routes_count=routes_count,
            endpoints_count=endpoints_count,
            evidence=evidence,
        )
