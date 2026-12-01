"""
ReconX Stage 47 — Exposure & Sensitivity Classification Engine (Zero-Inflation, Secret-Safe).

Strictly separates:
1. intentional_public_info (public repo links, security.txt, robots.txt, OSS license/metadata)
2. operational_build_metadata (source maps without secrets, build manifests, CI hints, commit SHAs)
3. sensitive_exposed_metadata (exposed .git/HEAD, debug configs, internal registry/path leakage, sourcesContent)
4. critical_secret_exposure (ONLY when redacted credential/private-key material is detected; plaintext NEVER kept)
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.repo_intel.models import (
    DataClassification,
    ExposureAssessmentRecord,
    ExposureClassification,
    RepoIntelConfig,
)
from reconx.core.repo_intel.security import SecretSafeRedactor, sanitize_workspace_id

_GIT_META_RE = re.compile(r"(?im)(?:ref:\s*refs/heads/|\[core\]\s*\n\s*repositoryformatversion|/.git/HEAD|/.git/config)")
_SOURCEMAP_INLINE_RE = re.compile(r'"sourcesContent"\s*:')
_DEBUG_CFG_RE = re.compile(r"(?im)(?:DEBUG\s*=\s*True|sourceMappingURL=.*data:application/json|\.env(?:\.prod|\.staging)?\b)")


class ExposureSensitivityClassifier:
    """Classifies passively discovered repo & metadata artifacts safely with strict false-positive controls."""

    @staticmethod
    def classify_artifacts(
        *,
        config: RepoIntelConfig,
        artifacts: List[Tuple[str, str, Dict[str, Any]]],
        workspace_id: str = "default",
        target_scope: str = "default",
        repo_id: Optional[str] = None,
    ) -> List[ExposureAssessmentRecord]:
        ws = sanitize_workspace_id(workspace_id)
        results: List[ExposureAssessmentRecord] = []
        seen_keys: set[Tuple[str, str, Optional[str]]] = set()

        internal_prefixes = [p.strip().lower() for p in config.internal_pkg_prefixes.split(",") if p.strip()]

        for art_type, source_loc, payload in artifacts:
            raw_text = str(payload.get("text") or "")[:250000]
            if not raw_text.strip():
                continue

            # 1. Secret scan & immediate in-memory redaction (MANDATORY GUARD enforced cleanly)
            redacted_text, secret_matches = SecretSafeRedactor.scan_and_redact(
                raw_text,
                filter_false_positives=config.enable_false_positive_filter,
                check_entropy=config.enable_entropy_secret_check,
            )

            for sm in secret_matches:
                key = (source_loc, sm.rule_id, sm.secret_fingerprint)
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                results.append(ExposureAssessmentRecord(
                    workspace_id=ws,
                    target_scope=target_scope,
                    repo_id=repo_id,
                    artifact_type=f"{art_type}:{sm.rule_id}",
                    source_location=SecretSafeRedactor.redact_text(source_loc),
                    exposure_classification=ExposureClassification.CRITICAL_SECRET_EXPOSURE,
                    data_classification=DataClassification.CREDENTIAL_LIKE_ARTIFACT,
                    confidence_score=sm.confidence_score,
                    verification_status="unverified",
                    secret_fingerprint=sm.secret_fingerprint,
                    redacted_snippet=sm.redacted_snippet,
                    recommended_action="Rotate credential out-of-band, purge from build/source history, and strip from public artifacts.",
                ))

            # 2. Structural metadata classification (never conflate intentional OSS refs with critical exposure)
            low_loc = source_loc.lower()
            if _GIT_META_RE.search(redacted_text) or "/.git/" in low_loc:
                exp_cls = ExposureClassification.SENSITIVE_EXPOSED_METADATA
                data_cls = DataClassification.SENSITIVE_DISCLOSURE
                action = "Block public access to VCS metadata (.git/) at reverse proxy / web server."
                conf = 0.90
            elif art_type == "source_map_json" and _SOURCEMAP_INLINE_RE.search(redacted_text):
                exp_cls = ExposureClassification.SENSITIVE_EXPOSED_METADATA
                data_cls = DataClassification.SENSITIVE_DISCLOSURE
                action = "Restrict public exposure of JavaScript source maps containing inline original source code."
                conf = 0.88
            elif any(pref in redacted_text.lower() for pref in internal_prefixes) and art_type in ("package_manifest", "js_bundle"):
                exp_cls = ExposureClassification.SENSITIVE_EXPOSED_METADATA
                data_cls = DataClassification.INTERNAL_OPERATIONAL_METADATA
                action = "Review internal package scope disclosure against private registry ownership (dependency confusion check)."
                conf = 0.78
            elif art_type in ("source_map_ref", "webpack_manifest", "vite_manifest", "nextjs_manifest") or _DEBUG_CFG_RE.search(redacted_text):
                exp_cls = ExposureClassification.OPERATIONAL_BUILD_METADATA
                data_cls = DataClassification.INTERNAL_OPERATIONAL_METADATA
                action = "Evaluate whether build/source-map references intentionally aid debugging or unnecessarily disclose bundle layout."
                conf = 0.75
            elif art_type == "package_manifest":
                exp_cls = ExposureClassification.OPERATIONAL_BUILD_METADATA
                data_cls = DataClassification.PUBLIC_METADATA
                action = "Verify whether public exposure of dependency manifest is intentional."
                conf = 0.74
            else:
                exp_cls = ExposureClassification.INTENTIONAL_PUBLIC_INFO
                data_cls = DataClassification.PUBLIC_METADATA
                action = "Informational public reference; no remediation required unless proprietary source intended private."
                conf = 0.70

            k_meta = (source_loc, art_type, None)
            if k_meta not in seen_keys:
                seen_keys.add(k_meta)
                snippet = redacted_text.strip().splitlines()[0][:180] if redacted_text.strip() else ""
                results.append(ExposureAssessmentRecord(
                    workspace_id=ws,
                    target_scope=target_scope,
                    repo_id=repo_id,
                    artifact_type=art_type,
                    source_location=SecretSafeRedactor.redact_text(source_loc),
                    exposure_classification=exp_cls,
                    data_classification=data_cls,
                    confidence_score=conf,
                    verification_status="observed_passive",
                    secret_fingerprint=None,
                    redacted_snippet=snippet,
                    recommended_action=action,
                ))

        return results
