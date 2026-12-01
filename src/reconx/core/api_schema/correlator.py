"""
ReconX Stage 35 — Cross-Stage Operation-to-Endpoint Correlation Engine.

Correlates documented OpenAPI/Swagger operations against observed Stage 34 endpoints,
Stage 33 JS assets, and Stage 30 web application pages with strict conservative
matching (never silently merging ambiguous matches) and transparent coverage accounting.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import urlsplit

from reconx.core.api_intelligence.models import ApiEndpoint, ApiEndpointCategory
from reconx.core.api_schema.models import (
    CorrelationClassification,
    CorrelationCoverageSummary,
    CorrelationRecord,
    NormalizedOperation,
    NormalizedSpecDocument,
    SpecValidationStatus,
)
from reconx.core.api_schema.parsers import normalize_api_path


_PARAM_SEG_RE = re.compile(r"^\{[^{}]+\}$")
_VERSION_SEG_RE = re.compile(r"^/(v\d+(?:\.\d+)?|api/v\d+)(/.*)?$", re.IGNORECASE)


def _split_segments(path: str) -> List[str]:
    clean = normalize_api_path(path).strip("/")
    return [s for s in clean.split("/") if s]


def _host_of(url_or_host: Optional[str]) -> str:
    if not url_or_host:
        return ""
    s = str(url_or_host).strip().lower()
    if "://" in s:
        return (urlsplit(s).hostname or "").lower()
    return s.split(":")[0].split("/")[0].lower()


def _base_path_of(base_url: Optional[str]) -> str:
    if not base_url:
        return ""
    if "://" in base_url:
        p = urlsplit(base_url).path.rstrip("/")
        return "" if p in ("", "/") else p
    if base_url.startswith("/"):
        p = base_url.rstrip("/")
        return "" if p == "/" else p
    return ""


def _segments_template_match(spec_segs: List[str], obs_segs: List[str]) -> Tuple[bool, bool]:
    """
    Compare normalized segments allowing template placeholder `{id}` on either side.
    Returns: (matches, used_template_wildcard)
    """
    if len(spec_segs) != len(obs_segs):
        return False, False
    used_tpl = False
    for ss, os in zip(spec_segs, obs_segs):
        if ss.lower() == os.lower():
            continue
        if _PARAM_SEG_RE.match(ss) or _PARAM_SEG_RE.match(os):
            used_tpl = True
            continue
        return False, False
    return True, used_tpl


def _strip_version_prefix(path: str) -> str:
    m = _VERSION_SEG_RE.match(normalize_api_path(path))
    if m and m.group(2):
        return normalize_api_path(m.group(2))
    return normalize_api_path(path)


def _all_observed_methods(ep: ApiEndpoint) -> Set[str]:
    methods: Set[str] = set()
    if ep.http_method:
        methods.add(ep.http_method.upper())
    for m in ep.methods_declared or []:
        methods.add(str(m).upper())
    for m in ep.methods_observed or []:
        methods.add(str(m).upper())
    for m in ep.methods_inferred or []:
        methods.add(str(m).upper())
    return {m for m in methods if m}


def _hosts_compatible(op_host: str, ep_host: str) -> bool:
    if not op_host or not ep_host:
        return True
    return op_host == ep_host or op_host.endswith(f".{ep_host}") or ep_host.endswith(f".{op_host}")


class SchemaEndpointCorrelator:
    """Correlates Stage 35 schema operations with Stage 34 endpoints and frontend sources."""

    def correlate(
        self,
        specs: List[NormalizedSpecDocument],
        endpoints: List[ApiEndpoint],
        *,
        frontend_links_by_path: Optional[Dict[str, List[str]]] = None,
        session_id: str = "",
    ) -> Tuple[List[CorrelationRecord], CorrelationCoverageSummary]:
        records: List[CorrelationRecord] = []
        matched_endpoint_ids: Set[str] = set()
        asset_links = frontend_links_by_path or {}

        # Filter out DOCS_SPEC endpoints when counting API endpoints needing documentation coverage
        api_endpoints = [
            ep for ep in endpoints
            if ep.category != ApiEndpointCategory.DOCS_SPEC and not getattr(ep, "is_external", False)
        ]
        all_target_endpoints = endpoints

        doc_only = 0
        doc_and_obs = 0
        ambiguous_cnt = 0
        method_mismatch_cnt = 0
        auth_discrepancy_cnt = 0
        stale_candidates: List[str] = []

        # Duplicate SHA-256 detection across specs
        sha_to_specs: Dict[str, List[str]] = {}
        for s in specs:
            if s.content_sha256:
                sha_to_specs.setdefault(s.content_sha256, []).append(s.canonical_url or s.source_location)
        dup_hashes = [sha for sha, locs in sha_to_specs.items() if len(set(locs)) > 1]

        for spec in specs:
            spec_matched_ops = 0
            spec_host = _host_of(spec.servers[0].resolved_base_url if spec.servers else spec.target)
            spec_base = _base_path_of(spec.servers[0].resolved_base_url if spec.servers else None)

            for op in spec.operations:
                op_path = normalize_api_path(op.normalized_path)
                op_base = _base_path_of(op.base_url) or spec_base
                op_full_path = normalize_api_path(f"{op_base}{op_path}") if (op_base and not op_path.startswith(op_base)) else op_path
                op_host = _host_of(op.base_url) or spec_host
                op_method = op.http_method.upper()

                op_segs = _split_segments(op_path)
                op_full_segs = _split_segments(op_full_path)
                op_nover_segs = _split_segments(_strip_version_prefix(op_path))

                candidates: List[Tuple[ApiEndpoint, CorrelationClassification, float, List[str]]] = []

                for ep in all_target_endpoints:
                    ep_path = normalize_api_path(ep.canonical_path)
                    ep_full = normalize_api_path(urlsplit(ep.canonical_url).path if "://" in ep.canonical_url else ep.canonical_path)
                    ep_host = _host_of(ep.host or ep.base_url or ep.canonical_url)
                    if not _hosts_compatible(op_host, ep_host):
                        continue

                    ep_segs = _split_segments(ep_path)
                    ep_full_segs = _split_segments(ep_full)
                    ep_nover_segs = _split_segments(_strip_version_prefix(ep_path))
                    ep_methods = _all_observed_methods(ep)
                    method_ok = op_method in ep_methods

                    reasons: List[str] = []
                    cls: Optional[CorrelationClassification] = None
                    score = 0.0

                    if op_path == ep_path or op_full_path == ep_full:
                        reasons.append("canonical path match")
                        if op_base and ep_full.startswith(op_base):
                            reasons.append(f"base path '{op_base}' aligned")
                        if method_ok:
                            cls = CorrelationClassification.EXACT_MATCH if op_path == ep_path else CorrelationClassification.STRONG_NORMALIZED_MATCH
                            score = 0.98 if op_path == ep_path else 0.94
                        else:
                            cls = CorrelationClassification.METHOD_MISMATCH
                            score = 0.72
                            reasons.append(f"method conflict: spec={op_method}, observed={sorted(ep_methods)}")
                    else:
                        # Check base-prefix / template placeholder match
                        matched_tpl, used_tpl = _segments_template_match(op_full_segs, ep_full_segs)
                        if not matched_tpl:
                            matched_tpl, used_tpl = _segments_template_match(op_segs, ep_segs)
                        if matched_tpl:
                            reasons.append("path template segment alignment" if used_tpl else "normalized segment match")
                            if op_base:
                                reasons.append("server base-path combined")
                            if method_ok:
                                cls = CorrelationClassification.PATH_TEMPLATE_MATCH if used_tpl else CorrelationClassification.HOST_BASE_PATH_MATCH
                                score = 0.86 if used_tpl else 0.82
                            else:
                                cls = CorrelationClassification.METHOD_MISMATCH
                                score = 0.68
                                reasons.append(f"method conflict: spec={op_method}, observed={sorted(ep_methods)}")
                        else:
                            matched_nv, _ = _segments_template_match(op_nover_segs, ep_nover_segs)
                            if matched_nv and len(op_nover_segs) >= 1:
                                cls = CorrelationClassification.PARTIAL_MATCH
                                score = 0.60 if method_ok else 0.48
                                reasons.append("versionless path similarity")
                                if not method_ok:
                                    reasons.append("method differs")

                    if cls is not None:
                        candidates.append((ep, cls, score, reasons))

                linked_assets = sorted(set(asset_links.get(op_path, []) + asset_links.get(op_full_path, [])))

                if not candidates:
                    doc_only += 1
                    op.correlation_status = CorrelationClassification.DOCUMENTED_ONLY.value
                    records.append(
                        CorrelationRecord(
                            session_id=session_id,
                            spec_id=spec.spec_id,
                            op_id=op.op_id,
                            classification=CorrelationClassification.DOCUMENTED_ONLY,
                            confidence=1.0,
                            match_reasons=["Operation documented in specification; no Stage 34 endpoint observed"],
                            spec_path=op_path,
                            spec_method=op_method,
                            frontend_assets=linked_assets,
                        )
                    )
                    continue

                candidates.sort(key=lambda item: item[2], reverse=True)
                top_score = candidates[0][2]
                tied_top = [c for c in candidates if abs(c[2] - top_score) < 0.03]

                # Never auto-merge ambiguous multi-endpoint collisions at tied confidence
                if len(tied_top) > 1:
                    ambiguous_cnt += 1
                    op.correlation_status = CorrelationClassification.AMBIGUOUS_MATCH.value
                    for ep_cand, _, _, _ in tied_top:
                        matched_endpoint_ids.add(ep_cand.endpoint_id)
                    records.append(
                        CorrelationRecord(
                            session_id=session_id,
                            spec_id=spec.spec_id,
                            op_id=op.op_id,
                            classification=CorrelationClassification.AMBIGUOUS_MATCH,
                            confidence=round(top_score * 0.6, 2),
                            match_reasons=[f"Ambiguous collision across {len(tied_top)} Stage 34 endpoints; not auto-merged"],
                            spec_path=op_path,
                            spec_method=op_method,
                            frontend_assets=linked_assets,
                            candidate_matches=[
                                {
                                    "endpoint_id": c[0].endpoint_id,
                                    "canonical_path": c[0].canonical_path,
                                    "method": c[0].http_method,
                                    "score": c[2],
                                }
                                for c in tied_top[:5]
                            ],
                        )
                    )
                    continue

                best_ep, best_cls, best_score, best_reasons = candidates[0]
                matched_endpoint_ids.add(best_ep.endpoint_id)

                # Parameter and auth discrepancy checks
                doc_requires_auth = len(op.security_requirements) > 0
                obs_requires_auth = bool(best_ep.auth_required)
                auth_diff = doc_requires_auth != obs_requires_auth

                doc_pnames = {p.name.lower() for p in op.parameters}
                obs_pnames = {p.name.lower() for p in (best_ep.parameters or [])}
                param_diffs: List[str] = []
                for missing_in_doc in sorted(obs_pnames - doc_pnames):
                    param_diffs.append(f"observed_undocumented_param:{missing_in_doc}")
                for missing_in_obs in sorted(p.name for p in op.parameters if p.required and p.name.lower() not in obs_pnames):
                    param_diffs.append(f"doc_required_param_unobserved:{missing_in_obs}")

                if best_cls == CorrelationClassification.METHOD_MISMATCH:
                    method_mismatch_cnt += 1
                else:
                    spec_matched_ops += 1
                    doc_and_obs += 1
                if auth_diff:
                    auth_discrepancy_cnt += 1
                    best_reasons.append(f"auth discrepancy: doc_auth={doc_requires_auth}, obs_auth={obs_requires_auth}")

                op.correlation_status = best_cls.value
                records.append(
                    CorrelationRecord(
                        session_id=session_id,
                        spec_id=spec.spec_id,
                        op_id=op.op_id,
                        endpoint_id=best_ep.endpoint_id,
                        classification=best_cls,
                        confidence=round(best_score, 3),
                        match_reasons=best_reasons,
                        spec_path=op_path,
                        spec_method=op_method,
                        endpoint_path=best_ep.canonical_path,
                        endpoint_method=best_ep.http_method,
                        auth_discrepancy=auth_diff,
                        parameter_discrepancies=param_diffs,
                        frontend_assets=linked_assets,
                    )
                )

            if api_endpoints and spec.operations and spec_matched_ops == 0:
                stale_candidates.append(spec.spec_id)

        # Undocumented observed Stage 34 endpoints
        undoc_cnt = 0
        for ep in api_endpoints:
            if ep.endpoint_id not in matched_endpoint_ids:
                undoc_cnt += 1
                ep_norm = normalize_api_path(ep.canonical_path)
                records.append(
                    CorrelationRecord(
                        session_id=session_id,
                        endpoint_id=ep.endpoint_id,
                        classification=CorrelationClassification.UNDOCUMENTED_ENDPOINT,
                        confidence=0.95,
                        match_reasons=["Observed Stage 34 API endpoint absent from discovered OpenAPI/Swagger specifications"],
                        endpoint_path=ep.canonical_path,
                        endpoint_method=ep.http_method,
                        frontend_assets=asset_links.get(ep_norm, []),
                    )
                )

        total_doc_ops = sum(len(s.operations) for s in specs)
        unparsed_cnt = sum(
            1 for s in specs
            if s.validation_status in (
                SpecValidationStatus.INVALID,
                SpecValidationStatus.IMPORT_FAILED,
                SpecValidationStatus.RETRIEVAL_FAILED,
                SpecValidationStatus.UNSUPPORTED_FORMAT,
                SpecValidationStatus.UNSUPPORTED_VERSION,
            )
        )
        total_obs = len(api_endpoints)
        cov_ratio = (doc_and_obs / total_obs) if total_obs > 0 else (1.0 if total_doc_ops > 0 else 0.0)
        cov_ratio = min(1.0, round(cov_ratio, 4))

        summary = CorrelationCoverageSummary(
            total_documented_operations=total_doc_ops,
            total_observed_endpoints=total_obs,
            documented_and_observed_count=doc_and_obs,
            documented_only_count=doc_only,
            undocumented_observed_count=undoc_cnt,
            ambiguous_match_count=ambiguous_cnt,
            method_mismatch_count=method_mismatch_cnt,
            auth_discrepancy_count=auth_discrepancy_cnt,
            unparsed_spec_count=unparsed_cnt,
            coverage_ratio=cov_ratio,
            documentation_absent=(len(specs) == 0 or (total_doc_ops == 0 and unparsed_cnt == len(specs))),
            stale_spec_candidates=stale_candidates,
            duplicate_spec_hashes=dup_hashes,
        )
        return records, summary
