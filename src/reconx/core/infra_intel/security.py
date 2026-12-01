"""
ReconX Stage 39 — Security Hardening, SSRF/Private-IP Boundaries, Loop-Safe CNAME Tracing,
ReDoS Defense & Sensitive Header/Cookie/Secret Redaction.
"""

from __future__ import annotations

import ipaddress
import re
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

from pathlib import Path
from reconx.core.tech_intel.security import (
    hosts_match_boundary,
    normalize_host_idn,
    parse_origin_parts,
    redact_excerpt,
    redact_header_names_only,
    redact_url_query_values,
    sanitize_csv_cell,
    sanitize_header_pair,
    sanitize_source_location,
    validate_safe_export_path as _base_validate_export_path,
    validate_safe_regex,
)


def validate_safe_export_path(output_path: str, base_dir: Optional[str] = None) -> Path:
    """Block traversal segments, non-report file extensions, and base_dir escapes."""
    raw = str(output_path or "").strip()
    if not raw or "\x00" in raw:
        raise ValueError("Invalid export path.")
    if ".." in Path(raw).parts:
        raise ValueError(f"Path traversal sequence '..' is forbidden in export path '{raw}'.")
    resolved = _base_validate_export_path(raw, base_dir=base_dir)
    if resolved.suffix.lower() not in {".json", ".md", ".markdown", ".html", ".csv"}:
        raise ValueError(f"Disallowed export extension '{resolved.suffix}'. Allowed: .json, .md, .markdown, .html, .csv")
    return resolved


__all__ = [
    "bounded_cname_trace",
    "hosts_match_boundary",
    "is_public_safe_host_or_ip",
    "normalize_host_idn",
    "normalize_ip_address",
    "parse_origin_parts",
    "redact_excerpt",
    "redact_header_names_only",
    "redact_url_query_values",
    "sanitize_csv_cell",
    "sanitize_domain",
    "sanitize_header_pair",
    "sanitize_source_location",
    "validate_safe_export_path",
    "validate_safe_regex",
    "validate_safe_validation_url",
]

_FORBIDDEN_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata.goog",
    "instance-data",
}


def sanitize_domain(raw_domain: str) -> str:
    clean = (raw_domain or "").strip().lower().rstrip(".")
    if "://" in clean:
        parsed = urlparse(clean)
        clean = (parsed.hostname or "").lower().rstrip(".")
    clean = clean.split("/")[0].split(":")[0]
    clean = re.sub(r"[\x00-\x1f\x7f<>\"'`]", "", clean)
    return normalize_host_idn(clean) if clean else "unknown.invalid"


def normalize_ip_address(raw_ip: str) -> Tuple[str, int, str]:
    """Normalize IPv4/IPv6 string cleanly, returning (canonical_ip, version, rfc_scope)."""
    clean = (raw_ip or "").strip().strip("[]").split("%")[0]
    ip_obj = ipaddress.ip_address(clean)
    if ip_obj.is_loopback:
        scope = "LOOPBACK"
    elif ip_obj.is_link_local:
        scope = "LINK_LOCAL"
    elif ip_obj.is_private:
        scope = "PRIVATE"
    elif ip_obj.is_multicast:
        scope = "MULTICAST"
    elif ip_obj.is_reserved or ip_obj.is_unspecified:
        scope = "RESERVED"
    else:
        scope = "PUBLIC"
    return str(ip_obj), int(ip_obj.version), scope


def is_public_safe_host_or_ip(host_or_ip: str) -> bool:
    """Reject loopback, RFC1918 private, link-local, cloud metadata 169.254.169.254 & reserved hosts."""
    clean = sanitize_domain(host_or_ip)
    if not clean or clean in _FORBIDDEN_HOSTNAMES or clean.endswith(".local") or clean.endswith(".internal"):
        return False
    raw = (host_or_ip or "").strip().strip("[]").split("%")[0]
    try:
        ip_obj = ipaddress.ip_address(raw)
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
            or not ip_obj.is_global
        ):
            return False
    except ValueError:
        pass
    return True


def validate_safe_validation_url(url: str) -> str:
    """Enforce HTTP/HTTPS public-only non-metadata target URL for optional opt-in validation."""
    clean = (url or "").strip()
    if any(ch in clean for ch in ("\r", "\n", "\x00")):
        raise ValueError("Validation URL contains unsafe control characters.")
    parsed = urlparse(clean)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Validation URL must use http/https with an explicit hostname.")
    if not is_public_safe_host_or_ip(parsed.hostname):
        raise ValueError(f"Blocked validation against restricted/private/metadata host '{parsed.hostname}'.")
    return clean


def bounded_cname_trace(
    initial_host: str,
    links: List[Dict[str, object]],
    *,
    max_depth: int = 10,
) -> Tuple[List[Dict[str, object]], Optional[str], bool]:
    """Traverse ordered CNAME edges safely with cycle & depth enforcement."""
    start = sanitize_domain(initial_host)
    visited = {start}
    cur = start
    ordered: List[Dict[str, object]] = []
    has_loop = False
    cap = max(1, min(int(max_depth), 25))

    edge_map: Dict[str, Dict[str, object]] = {}
    for item in links:
        src = sanitize_domain(str(item.get("source") or item.get("from") or ""))
        if src and src not in edge_map:
            edge_map[src] = item

    for step in range(cap):
        row = edge_map.get(cur)
        if not row:
            break
        tgt = sanitize_domain(str(row.get("target") or row.get("to") or ""))
        if not tgt:
            break
        hop = {"source": cur, "target": tgt, "ttl": int(row.get("ttl") or 300), "order": step + 1}
        ordered.append(hop)
        if tgt in visited:
            has_loop = True
            cur = tgt
            break
        visited.add(tgt)
        cur = tgt

    final_tgt = ordered[-1]["target"] if ordered else None
    return ordered, final_tgt, has_loop
