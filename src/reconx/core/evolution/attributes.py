"""
ReconX Stage 45 — Semantic Attribute, Content Hash & Fingerprint Comparison Engine.

Defines documented attribute rules across Domain/DNS, Network, Web, JS/API/Schema,
Technology/Lifecycle and Infrastructure/TLS without treating structured intelligence
as flat opaque strings or asserting vulnerabilities.
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.evolution.models import (
    AttributeDeltaRecord,
    ChangeFamily,
    ChangeType,
    EVOLUTION_ENGINE_VERSION,
)

# Normalized attribute specification catalogue (seeded into hist_comparison_rules)
DEFAULT_COMPARISON_RULES: List[Dict[str, Any]] = [
    {"rule_id": "attr:dns.record_value", "rule_name": "DNS Record Value Semantic Compare", "entity_category": "dns_record", "attribute_name": "record_value", "comparison_type": "semantic_set", "normalizer": "dns_rdata_norm", "meaningful_rule": "Sorted set comparison for A/AAAA/NS/MX/TXT/CNAME rdata ignoring order permutations.", "min_confidence": 0.70, "precedence_policy": "live_dns_over_passive"},
    {"rule_id": "attr:dns.ttl", "rule_name": "DNS TTL Meaningful Shift", "entity_category": "dns_record", "attribute_name": "ttl", "comparison_type": "numeric_threshold", "normalizer": "int_seconds", "meaningful_rule": "Ignores jitter <= 60s unless TTL falls below 300s (cutover indicator).", "min_confidence": 0.65, "precedence_policy": "latest_direct"},
    {"rule_id": "attr:net.ip_port_proto", "rule_name": "Network IP/Port/Protocol Compare", "entity_category": "network_service", "attribute_name": "service_tuple", "comparison_type": "semantic_tuple", "normalizer": "rfc5952_port_proto", "meaningful_rule": "Compares RFC-normalized IP, port, protocol, product & version cleanly.", "min_confidence": 0.75, "precedence_policy": "active_probe_over_banner"},
    {"rule_id": "attr:web.http_metadata", "rule_name": "HTTP Status, Redirect & Headers Compare", "entity_category": "web_page", "attribute_name": "http_status", "comparison_type": "semantic_http", "normalizer": "http_meta_norm", "meaningful_rule": "Compares HTTP status class/code, redirect target & header keys excluding volatile Date/ETag noise.", "min_confidence": 0.70, "precedence_policy": "live_http_probe"},
    {"rule_id": "attr:content.sha256_hash", "rule_name": "Cryptographic Content Hash Compare", "entity_category": "js_asset", "attribute_name": "content_hash", "comparison_type": "content_hash", "normalizer": "sha256_hex", "meaningful_rule": "Separates content digest modifications from URL changes and server headers.", "min_confidence": 0.90, "precedence_policy": "digest_exact"},
    {"rule_id": "attr:api.endpoint_schema", "rule_name": "API Method, Params & OpenAPI Schema Compare", "entity_category": "api_endpoint", "attribute_name": "schema_hash", "comparison_type": "semantic_json", "normalizer": "canonical_param_set", "meaningful_rule": "Compares HTTP methods, sorted parameter names, versions & OpenAPI schema digests.", "min_confidence": 0.80, "precedence_policy": "openapi_over_inferred"},
    {"rule_id": "attr:tech.version_lifecycle", "rule_name": "Technology Version & Stage 41 Support Compare", "entity_category": "technology", "attribute_name": "version", "comparison_type": "version_semantic", "normalizer": "pep440_semver_preserve", "meaningful_rule": "Detects version & Stage 41 support status transitions without inferring upgrade/vulnerability.", "min_confidence": 0.60, "precedence_policy": "preserve_conflicts"},
    {"rule_id": "attr:infra.edge_cert", "rule_name": "CDN, WAF, Hosting, ASN & Cert Compare", "entity_category": "infrastructure", "attribute_name": "cert_fingerprint", "comparison_type": "semantic_infra", "normalizer": "infra_provider_norm", "meaningful_rule": "Tracks edge/hosting/ASN/certificate shifts without implying ownership changes.", "min_confidence": 0.75, "precedence_policy": "preserve_edge_vs_origin"},
]

VOLATILE_HEADER_KEYS = frozenset({"date", "expires", "x-request-id", "x-trace-id", "cf-ray", "age", "etag"})


def _norm_value_by_attr(attr: str, val: Any) -> Tuple[str, Any]:
    """Return (comparison_mode, semantically_normalized_value)."""
    al = attr.strip().lower()
    if val is None:
        return "exact", None
    if al in ("record_value", "a_record", "aaaa_record", "mx_records", "ns_records", "txt_records", "caa_records", "parameter_names", "headers_keys"):
        if isinstance(val, (list, set, tuple)):
            return "semantic_set", sorted({str(x).strip().lower() for x in val if str(x).strip()})
        return "semantic_set", sorted({x.strip().lower() for x in str(val).split(",") if x.strip()})
    if al in ("ip", "ip_address", "ipv4", "ipv6"):
        try:
            return "ip_cidr", str(ipaddress.ip_address(str(val).strip()))
        except ValueError:
            return "exact", str(val).strip().lower()
    if al in ("ttl", "content_length", "script_size", "http_status", "status_code", "port", "mx_priority", "asn"):
        try:
            return "numeric", int(val)
        except Exception:
            return "exact", str(val).strip()
    if al in ("content_hash", "schema_hash", "cert_fingerprint", "sha256"):
        return "content_hash", str(val).strip().lower()
    if al in ("response_headers", "headers") and isinstance(val, dict):
        cleaned = {str(k).lower(): str(v) for k, v in val.items() if str(k).lower() not in VOLATILE_HEADER_KEYS}
        return "semantic_json", dict(sorted(cleaned.items()))
    if al in ("version", "detected_version", "api_version", "lifecycle_status"):
        return "version", str(val).strip().lower()
    if isinstance(val, dict):
        return "semantic_json", json.loads(json.dumps(val, sort_keys=True, default=str))
    if isinstance(val, list):
        return "semantic_set", sorted(str(x) for x in val)
    return "exact", str(val).strip()


def _map_attr_to_change_type(entity_type: str, attr: str, before_v: Any, after_v: Any) -> Tuple[ChangeFamily, ChangeType]:
    et = entity_type.strip().lower()
    al = attr.strip().lower()
    if al in ("content_hash", "asset_hash", "sha256"):
        if et in ("js_asset", "script_bundle"):
            return ChangeFamily.JAVASCRIPT_API, ChangeType.MODIFIED_JS_CONTENT
        return ChangeFamily.WEB, ChangeType.CHANGED_CONTENT_HASH
    if al == "source_map_url":
        if after_v and not before_v:
            return ChangeFamily.JAVASCRIPT_API, ChangeType.NEW_SOURCE_MAP_REF
        if before_v and not after_v:
            return ChangeFamily.JAVASCRIPT_API, ChangeType.REMOVED_SOURCE_MAP_REF
        return ChangeFamily.JAVASCRIPT_API, ChangeType.CHANGED_ASSET_HASH
    if al in ("a_record", "record_value") and et in ("dns_record", "hostname", "root_domain", "subdomain"):
        return ChangeFamily.DOMAIN_DNS, ChangeType.CHANGED_A_RECORD
    if al == "aaaa_record":
        return ChangeFamily.DOMAIN_DNS, ChangeType.CHANGED_AAAA_RECORD
    if al in ("cname", "cname_target"):
        return ChangeFamily.DOMAIN_DNS, ChangeType.CHANGED_CNAME
    if al in ("mx", "mx_record", "mx_priority"):
        return ChangeFamily.DOMAIN_DNS, ChangeType.CHANGED_MX
    if al in ("ns", "nameserver"):
        return ChangeFamily.DOMAIN_DNS, ChangeType.CHANGED_NS
    if al == "txt":
        return ChangeFamily.DOMAIN_DNS, ChangeType.CHANGED_TXT
    if al == "caa":
        return ChangeFamily.DOMAIN_DNS, ChangeType.CHANGED_CAA
    if al == "ttl":
        return ChangeFamily.DOMAIN_DNS, ChangeType.CHANGED_TTL
    if al in ("ip", "ip_address"):
        return ChangeFamily.NETWORK, ChangeType.CHANGED_IP_ASSOCIATION
    if al == "port":
        return ChangeFamily.NETWORK, ChangeType.NEW_PORT_OBSERVATION
    if al in ("banner", "service_banner"):
        return ChangeFamily.NETWORK, ChangeType.CHANGED_SERVICE_BANNER
    if al in ("protocol",):
        return ChangeFamily.NETWORK, ChangeType.CHANGED_PROTOCOL_METADATA
    if al in ("asn",):
        return ChangeFamily.NETWORK, ChangeType.CHANGED_ASN_ASSOCIATION
    if al in ("cidr",):
        return ChangeFamily.NETWORK, ChangeType.CHANGED_CIDR_ASSOCIATION
    if al in ("http_status", "status_code"):
        return ChangeFamily.WEB, ChangeType.CHANGED_HTTP_STATUS
    if al in ("response_headers", "headers"):
        return ChangeFamily.WEB, ChangeType.CHANGED_RESPONSE_HEADERS
    if al in ("redirect_target",):
        return ChangeFamily.WEB, ChangeType.CHANGED_REDIRECT_BEHAVIOR
    if al in ("content_type",):
        return ChangeFamily.WEB, ChangeType.CHANGED_CONTENT_TYPE
    if al in ("page_title", "title"):
        return ChangeFamily.WEB, ChangeType.CHANGED_PAGE_METADATA
    if al in ("http_method", "methods"):
        return ChangeFamily.JAVASCRIPT_API, ChangeType.CHANGED_HTTP_METHOD_EVIDENCE
    if al in ("parameter_names", "params"):
        return ChangeFamily.JAVASCRIPT_API, ChangeType.CHANGED_PARAMETER_NAMES
    if al in ("schema_hash",):
        return ChangeFamily.JAVASCRIPT_API, ChangeType.CHANGED_API_SCHEMA
    if al in ("api_version",):
        return ChangeFamily.JAVASCRIPT_API, ChangeType.CHANGED_API_VERSION
    if al in ("version", "detected_version"):
        if et == "network_service":
            return ChangeFamily.NETWORK, ChangeType.CHANGED_SERVICE_VERSION
        return ChangeFamily.TECHNOLOGY, ChangeType.TECH_VERSION_CHANGED
    if al == "lifecycle_status":
        return ChangeFamily.TECHNOLOGY, ChangeType.LIFECYCLE_STATUS_CHANGED
    if al == "vendor":
        return ChangeFamily.TECHNOLOGY, ChangeType.VENDOR_ATTRIBUTION_CHANGED
    if al == "cdn_provider":
        return ChangeFamily.INFRASTRUCTURE, ChangeType.CDN_PROVIDER_CHANGED
    if al == "waf_product":
        return ChangeFamily.INFRASTRUCTURE, ChangeType.WAF_DETECTION_CHANGED
    if al == "hosting_provider":
        return ChangeFamily.INFRASTRUCTURE, ChangeType.HOSTING_PROVIDER_CHANGED
    if al == "reverse_proxy":
        return ChangeFamily.INFRASTRUCTURE, ChangeType.REVERSE_PROXY_CHANGED
    if al in ("cert_fingerprint", "certificate"):
        return ChangeFamily.INFRASTRUCTURE, ChangeType.CERTIFICATE_CHANGED
    if al == "tls_config":
        return ChangeFamily.INFRASTRUCTURE, ChangeType.TLS_CONFIG_CHANGED
    return ChangeFamily.ASSET_LIFECYCLE, ChangeType.ASSET_ASSOCIATION_CHANGED


class AttributeComparator:
    """Semantically compares attributes & content digests across snapshots."""

    @staticmethod
    def compare_entity_attributes(
        *,
        comparison_id: str,
        canonical_id: str,
        entity_type: str,
        before_attrs: Dict[str, Any],
        after_attrs: Dict[str, Any],
        before_hash: Optional[str] = None,
        after_hash: Optional[str] = None,
        before_confidence: Optional[float] = None,
        after_confidence: Optional[float] = None,
        enable_semantic_dns: bool = True,
        enable_semantic_network: bool = True,
        enable_semantic_web: bool = True,
        enable_content_hash: bool = True,
    ) -> List[Tuple[ChangeFamily, ChangeType, AttributeDeltaRecord, str]]:
        deltas: List[Tuple[ChangeFamily, ChangeType, AttributeDeltaRecord, str]] = []
        all_keys = sorted(set(before_attrs.keys()) | set(after_attrs.keys()))
        if enable_content_hash and (before_hash or after_hash) and before_hash != after_hash:
            fam, ct = _map_attr_to_change_type(entity_type, "content_hash", before_hash, after_hash)
            rec = AttributeDeltaRecord(
                comparison_id=comparison_id,
                canonical_id=canonical_id,
                attribute_name="content_hash",
                comparison_mode="content_hash",
                before_value=before_hash,
                after_value=after_hash,
                meaningful_difference=True,
                source_precedence_note="Cryptographic digest comparison (URL changes tracked independently).",
            )
            deltas.append((fam, ct, rec, f"Content hash changed for {entity_type}: {before_hash} -> {after_hash}."))

        for k in all_keys:
            if k in ("last_seen", "observed_at", "collected_at"):
                continue
            bv = before_attrs.get(k)
            av = after_attrs.get(k)
            if bv is None and av is None:
                continue
            mode, b_norm = _norm_value_by_attr(k, bv)
            _, a_norm = _norm_value_by_attr(k, av)
            if b_norm == a_norm:
                continue
            # Suppress trivial TTL jitter <= 60s when still above 300s
            if k.lower() == "ttl" and isinstance(b_norm, int) and isinstance(a_norm, int):
                if abs(a_norm - b_norm) <= 60 and a_norm >= 300 and b_norm >= 300:
                    continue

            fam, ct = _map_attr_to_change_type(entity_type, k, b_norm, a_norm)
            if fam == ChangeFamily.DOMAIN_DNS and not enable_semantic_dns:
                continue
            if fam == ChangeFamily.NETWORK and not enable_semantic_network:
                continue
            if fam == ChangeFamily.WEB and not enable_semantic_web:
                continue
            note = (
                "Version evidence shift only; does NOT assert vulnerability or upgrade verification."
                if ct in (ChangeType.TECH_VERSION_CHANGED, ChangeType.LIFECYCLE_STATUS_CHANGED)
                else ("Infrastructure provider change does NOT establish ownership transfer." if fam == ChangeFamily.INFRASTRUCTURE else "")
            )
            rec = AttributeDeltaRecord(
                comparison_id=comparison_id,
                canonical_id=canonical_id,
                attribute_name=k,
                comparison_mode=mode,
                before_value=b_norm,
                after_value=a_norm,
                meaningful_difference=True,
                source_precedence_note=note,
            )
            expl = f"Attribute '{k}' on {entity_type} changed: {b_norm} -> {a_norm}."
            if note:
                expl += f" Note: {note}"
            deltas.append((fam, ct, rec, expl))

        if (
            before_confidence is not None
            and after_confidence is not None
            and abs(after_confidence - before_confidence) >= 0.15
            and entity_type.lower() == "technology"
        ):
            rec = AttributeDeltaRecord(
                comparison_id=comparison_id,
                canonical_id=canonical_id,
                attribute_name="confidence",
                comparison_mode="numeric",
                before_value=round(before_confidence, 3),
                after_value=round(after_confidence, 3),
                meaningful_difference=True,
            )
            deltas.append((
                ChangeFamily.TECHNOLOGY,
                ChangeType.TECH_VERSION_CONFIDENCE_CHANGED,
                rec,
                f"Technology confidence shifted {before_confidence:.2f} -> {after_confidence:.2f}.",
            ))
        return deltas
