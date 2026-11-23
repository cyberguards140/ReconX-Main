"""ReconX Stage 32 — Bundle, Chunk & Build Tool Classification.

Classifies JavaScript assets into bundles, runtime loaders, vendors, route chunks,
workers, and entry points, while inferring build tools from technical markers.
"""

from __future__ import annotations

import re
from typing import List, Optional, Tuple
from urllib.parse import urlsplit

from reconx.core.js_discovery.models import (
    BuildToolType,
    ScriptClassification,
)


class BundleChunkClassifier:
    """Classifies JavaScript resources by their bundle role and underlying build tool."""

    # Filename heuristic patterns
    FILENAME_CLASSIFICATIONS = [
        # Manifests
        (re.compile(r'_buildManifest\.js|_ssgManifest\.js|_middlewareManifest\.js'), ScriptClassification.BUILD_MANIFEST),
        # Service workers and workers
        (re.compile(r'service-worker\.js|\bsw\.js|\.worker\.js'), ScriptClassification.SERVICE_WORKER),
        (re.compile(r'\bworker\.js'), ScriptClassification.WORKER_SCRIPT),
        # Runtime bundles
        (re.compile(r'runtime(?:[-.][a-zA-Z0-9_\-]+)?\.js|webpack-runtime(?:[-.][a-zA-Z0-9_\-]+)?\.js'), ScriptClassification.RUNTIME_BUNDLE),
        # Vendor bundles
        (re.compile(r'vendor[s]?(?:[-.][a-zA-Z0-9_\-]+)?\.js|chunk-vendors(?:[-.][a-zA-Z0-9_\-]+)?\.js'), ScriptClassification.VENDOR_BUNDLE),
        # Framework runtime
        (re.compile(r'framework(?:[-.][a-zA-Z0-9_\-]+)?\.js|polyfills(?:[-.][a-zA-Z0-9_\-]+)?\.js'), ScriptClassification.FRAMEWORK_RUNTIME),
        # Main application bundles
        (re.compile(r'main(?:[-.][a-zA-Z0-9_\-]+)?\.js|app(?:[-.][a-zA-Z0-9_\-]+)?\.js|index(?:[-.][a-zA-Z0-9_\-]+)?\.js'), ScriptClassification.MAIN_APPLICATION_BUNDLE),
        # Route chunks
        (re.compile(r'pages/.*?\.[a-f0-9]+\.js|routes/.*?\.[a-f0-9]+\.js'), ScriptClassification.ROUTE_CHUNK),
        # Lazy chunks
        (re.compile(r'\b[0-9]+(?:[-.][a-zA-Z0-9_\-]+)?\.chunk\.js|[a-zA-Z0-9_\-]+\.chunk\.js'), ScriptClassification.LAZY_CHUNK),
    ]

    @classmethod
    def classify_script(
        cls,
        url: str,
        content: Optional[str] = None,
        is_module: bool = False,
    ) -> Tuple[ScriptClassification, BuildToolType, float, List[str]]:
        """Determine script classification and bundler with confidence and evidence."""
        evidence: List[str] = []
        path = urlsplit(url).path.lower()
        classification = ScriptClassification.UNKNOWN
        build_tool = BuildToolType.UNKNOWN
        confidence = 0.70

        # 1. Inspect URL path for build tool indicators
        if "/_next/" in path:
            build_tool = BuildToolType.NEXTJS
            evidence.append("URL path contains Next.js asset directory (/_next/)")
            confidence = 0.95
        elif "/_nuxt/" in path:
            build_tool = BuildToolType.NUXT
            evidence.append("URL path contains Nuxt asset directory (/_nuxt/)")
            confidence = 0.95
        elif "/_app/immutable/" in path:
            build_tool = BuildToolType.SVELTE_KIT
            evidence.append("URL path contains SvelteKit immutable bundle path")
            confidence = 0.95

        # 2. Inspect Filename patterns
        for pattern, cat in cls.FILENAME_CLASSIFICATIONS:
            if pattern.search(path):
                classification = cat
                evidence.append(f"Filename matches '{cat.value}' naming pattern")
                confidence = max(confidence, 0.85)
                break

        # 3. Content markers if source text is available
        if content:
            head_snippet = content[:8192]
            tail_snippet = content[-4096:] if len(content) > 4096 else ""
            combined_sample = head_snippet + "\n" + tail_snippet

            # Webpack signatures
            if "webpackChunk" in combined_sample or "__webpack_require__" in combined_sample:
                if build_tool == BuildToolType.UNKNOWN:
                    build_tool = BuildToolType.WEBPACK
                evidence.append("Source contains Webpack runtime globals (webpackChunk / __webpack_require__)")
                confidence = max(confidence, 0.92)

            # Vite signatures
            if "__vite__" in combined_sample or "import.meta.glob" in combined_sample or "__vite_preload" in combined_sample:
                build_tool = BuildToolType.VITE
                evidence.append("Source contains Vite runtime helper markers")
                confidence = max(confidence, 0.95)

            # Next.js signatures
            if "self.__BUILD_MANIFEST" in combined_sample or "next/dist/client" in combined_sample:
                build_tool = BuildToolType.NEXTJS
                evidence.append("Source contains official Next.js runtime client symbols")
                confidence = max(confidence, 0.98)

            # Angular signatures
            if "ngDevMode" in combined_sample or "ɵɵdefineComponent" in combined_sample:
                build_tool = BuildToolType.ANGULAR
                evidence.append("Source contains Angular Ivy component compiler symbols")
                confidence = max(confidence, 0.95)

            # Service Worker signatures
            if re.search(r'self\.addEventListener\s*\(\s*["\'](?:install|fetch|activate|push|sync)["\']', combined_sample):
                classification = ScriptClassification.SERVICE_WORKER
                evidence.append("Script body registers Service Worker lifecycle events (install/fetch)")
                confidence = 0.98

            # Worker signatures
            if "self.onmessage" in combined_sample or "postMessage(" in combined_sample and classification != ScriptClassification.SERVICE_WORKER:
                if classification == ScriptClassification.UNKNOWN:
                    classification = ScriptClassification.WORKER_SCRIPT
                    evidence.append("Script body registers dedicated Web Worker messaging handlers")
                    confidence = 0.90

        # 4. Fallback defaults
        if classification == ScriptClassification.UNKNOWN:
            if is_module:
                classification = ScriptClassification.MODULE_ENTRY
                evidence.append("Script tag declared as type='module'")
                confidence = 0.80
            else:
                classification = ScriptClassification.MAIN_APPLICATION_BUNDLE
                confidence = 0.60
                evidence.append("Defaulted to main application bundle role")

        return classification, build_tool, confidence, evidence
