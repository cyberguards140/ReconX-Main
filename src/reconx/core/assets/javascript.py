"""ReconX Stage 31 — JavaScript Asset Intelligence & Dependency Analysis.

Analyzes JavaScript bundles, chunks, ES modules, dynamic imports, Web Workers,
and source map relationships without executing untrusted client code.
"""

from __future__ import annotations

import re
import uuid
from typing import List, Tuple

from reconx.core.assets.models import (
    AssetDependency,
    AssetRelationshipType,
    ProvenanceType,
)
from reconx.core.assets.normalizer import AssetIdentityNormalizer


class JavaScriptAssetAnalyzer:
    """Statically inspects JavaScript code to extract dependencies and chunk references."""

    DYNAMIC_IMPORT_REGEX = re.compile(r"import\s*\(\s*['\"]([^'\"]+)['\"]\s*\)")
    WORKER_REGEX = re.compile(r"new\s+Worker\s*\(\s*['\"]([^'\"]+)['\"]\s*\)")
    SERVICE_WORKER_REGEX = re.compile(r"navigator\.serviceWorker\.register\s*\(\s*['\"]([^'\"]+)['\"]\s*\)")
    CHUNK_LITERAL_REGEX = re.compile(r"['\"]([a-zA-Z0-9_\-\./]+\.(?:chunk|bundle|module)\.js)['\"]")

    @classmethod
    def extract_dependencies(cls, js_content: str, script_url: str) -> List[AssetDependency]:
        """Extract referenced scripts, dynamic chunks, and workers from JS code."""
        dependencies: List[AssetDependency] = []
        seen_targets = set()

        def add_dep(target_raw: str, rel_type: AssetRelationshipType, is_dyn: bool = False, ctx: str = ""):
            norm_target = AssetIdentityNormalizer.normalize_url(target_raw, script_url)
            if norm_target and norm_target not in seen_targets and norm_target != script_url:
                seen_targets.add(norm_target)
                dependencies.append(
                    AssetDependency(
                        dependency_id=f"dep_js_{uuid.uuid4().hex[:12]}",
                        source_url=script_url,
                        target_url=norm_target,
                        relationship_type=rel_type,
                        context=ctx,
                        is_dynamic=is_dyn,
                        confidence=0.95 if not is_dyn else 0.88,
                        provenance=ProvenanceType.JS_STATIC_ANALYSIS,
                    )
                )

        # 1. Dynamic imports: import("...")
        for match in cls.DYNAMIC_IMPORT_REGEX.finditer(js_content):
            target = match.group(1).strip()
            add_dep(target, AssetRelationshipType.REFERENCES_CHUNK, is_dyn=True, ctx="dynamic_import")

        # 2. Web Workers
        for match in cls.WORKER_REGEX.finditer(js_content):
            target = match.group(1).strip()
            add_dep(target, AssetRelationshipType.USES_ASSET, is_dyn=False, ctx="web_worker")

        # 3. Service Workers
        for match in cls.SERVICE_WORKER_REGEX.finditer(js_content):
            target = match.group(1).strip()
            add_dep(target, AssetRelationshipType.USES_ASSET, is_dyn=False, ctx="service_worker")

        # 4. Chunk literals mentioned in Webpack/Vite runtime maps
        for match in cls.CHUNK_LITERAL_REGEX.finditer(js_content):
            target = match.group(1).strip()
            add_dep(target, AssetRelationshipType.REFERENCES_CHUNK, is_dyn=True, ctx="bundle_chunk_literal")

        return dependencies
