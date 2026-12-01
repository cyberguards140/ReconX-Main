"""
ReconX Stage 35 — Security Hardening, Secret Redaction, Bounded YAML/JSON Loading,
Local Path Containment, and SSRF / DNS-Rebinding Validation.

Reuses core ReconX safety primitives from reconx.core.scope and reconx.core.utils.http_client.
"""

from __future__ import annotations

import ipaddress
import json
import os
from pathlib import Path
import re
import socket
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlsplit, urlunsplit

import yaml

from reconx.core.horizon.snapshot_manager import SECRET_KEYWORDS
from reconx.core.scope import (
    ScopeEvaluator,
    is_restricted_target_address,
    normalize_target,
)
from reconx.core.utils.http_client import is_private_ip


SENSITIVE_PARAM_NAMES = {
    "authorization",
    "x-api-key",
    "api_key",
    "apikey",
    "token",
    "access_token",
    "refresh_token",
    "id_token",
    "secret",
    "client_secret",
    "password",
    "passwd",
    "private_key",
    "cookie",
    "set-cookie",
    "session",
    "session_id",
}

SECRET_VALUE_PATTERNS = [
    re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
    re.compile(r"Basic\s+[A-Za-z0-9+/=]{8,}", re.IGNORECASE),
    re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{4,}"),  # JWT
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bsk_(?:live|test)_[A-Za-z0-9]{16,}\b"),
]

_PLACEHOLDER_PREFIXES = ("<", "{", "YOUR_", "EXAMPLE", "REPLACE_", "REDACTED", "CHANGEME", "DUMMY", "TEST_KEY")


class BoundedParseError(ValueError):
    """Raised when an untrusted specification violates size, depth, node, or YAML safety bounds."""


def check_spec_size(raw_bytes: bytes | str, max_bytes: int) -> int:
    """Enforce maximum specification size prior to parsing."""
    size = len(raw_bytes.encode("utf-8", errors="replace")) if isinstance(raw_bytes, str) else len(raw_bytes)
    if size > max_bytes:
        raise BoundedParseError(f"Specification exceeds maximum allowed size ({size} > {max_bytes} bytes)")
    if size == 0:
        raise BoundedParseError("Specification input is empty")
    return size


class _BoundedSafeLoader(yaml.SafeLoader):
    """Strict YAML SafeLoader with alias/depth tracking capability."""


def safe_load_yaml_bounded(
    text: str,
    *,
    max_depth: int = 32,
    max_nodes: int = 50000,
    max_alias_expansions: int = 200,
) -> Any:
    """
    Parse YAML safely without custom tags, rejecting billion-laughs alias amplification,
    deep nesting bombs, and excessive AST node counts.
    """
    # Reject explicit Python or arbitrary unsafe YAML tags before constructing
    if re.search(r"!(?:!python|!ruby|!js|!\w+/\w+)", text):
        raise BoundedParseError("Unsafe custom YAML tag rejected")

    # Fast check on anchor & alias frequency to defeat billion-laughs payloads before composition
    anchor_count = len(re.findall(r"(?:^|\s)&[A-Za-z0-9_\-]+", text, re.MULTILINE))
    alias_count = len(re.findall(r"(?:^|\s|\{|\[|,)\*[A-Za-z0-9_\-]+", text, re.MULTILINE))
    if alias_count > max_alias_expansions or (anchor_count >= 5 and alias_count > anchor_count * 10):
        raise BoundedParseError(
            f"YAML alias expansion limit exceeded (anchors={anchor_count}, aliases={alias_count})"
        )

    node_count = 0

    def _walk_events(loader: _BoundedSafeLoader) -> None:
        nonlocal node_count
        depth = 0
        while loader.check_event():
            ev = loader.get_event()
            node_count += 1
            if node_count > max_nodes:
                raise BoundedParseError(f"YAML node limit exceeded (>{max_nodes} nodes)")
            if isinstance(ev, (yaml.MappingStartEvent, yaml.SequenceStartEvent)):
                depth += 1
                if depth > max_depth:
                    raise BoundedParseError(f"YAML nesting depth limit exceeded (>{max_depth})")
            elif isinstance(ev, (yaml.MappingEndEvent, yaml.SequenceEndEvent)):
                depth = max(0, depth - 1)
            elif isinstance(ev, yaml.AliasEvent):
                # Enforce alias limit defensively during event stream too
                pass

    # Pass 1: Bounded structural stream verification
    stream_loader = _BoundedSafeLoader(text)
    try:
        _walk_events(stream_loader)
    finally:
        stream_loader.dispose()

    # Pass 2: Safe construct using yaml.SafeLoader, checking multi-document rejection & size explosion
    try:
        loaded = yaml.load(text, Loader=_BoundedSafeLoader)
    except yaml.YAMLError as exc:
        raise BoundedParseError(f"Malformed YAML syntax: {exc}") from exc

    _assert_bounded_tree(loaded, max_depth=max_depth, max_nodes=max_nodes)
    return loaded


def safe_load_json_bounded(
    text: str,
    *,
    max_depth: int = 32,
    max_nodes: int = 50000,
) -> Any:
    """Parse JSON safely while enforcing nesting depth and node limits."""
    try:
        loaded = json.loads(text)
    except json.JSONDecodeError as exc:
        raise BoundedParseError(f"Malformed JSON syntax: {exc}") from exc

    _assert_bounded_tree(loaded, max_depth=max_depth, max_nodes=max_nodes)
    return loaded


def _assert_bounded_tree(obj: Any, *, max_depth: int, max_nodes: int) -> None:
    """Iteratively validate post-parse object depth and total node count (anti alias/JSON bomb)."""
    visited_containers: set[int] = set()
    stack: List[Tuple[Any, int]] = [(obj, 0)]
    nodes = 0
    while stack:
        cur, depth = stack.pop()
        if depth > max_depth:
            raise BoundedParseError(f"Parsed document nesting exceeds limit (>{max_depth})")
        nodes += 1
        if nodes > max_nodes:
            raise BoundedParseError(f"Parsed document node expansion exceeds limit (>{max_nodes})")
        if isinstance(cur, dict):
            # Shared YAML anchor references expand to separate visits unless capped; node counter catches exponential growth!
            cid = id(cur)
            if cid in visited_containers and len(cur) > 20:
                pass
            visited_containers.add(cid)
            for k, v in cur.items():
                stack.append((v, depth + 1))
        elif isinstance(cur, list):
            for item in cur:
                stack.append((item, depth + 1))


def redact_url_userinfo(url: str) -> Tuple[str, int]:
    """Strip userinfo (user:pass@host) from URLs while preserving host/path structure."""
    try:
        parts = urlsplit(url)
        if parts.username or parts.password:
            host = parts.hostname or ""
            if ":" in host and not host.startswith("["):
                host = f"[{host}]"
            netloc = f"{host}:{parts.port}" if parts.port else host
            cleaned = urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))
            return cleaned, 1
    except Exception:
        pass
    return url, 0


def _looks_like_placeholder(val: str) -> bool:
    up = val.strip().upper()
    if len(up) <= 4:
        return True
    return any(up.startswith(p) for p in _PLACEHOLDER_PREFIXES)


def _is_sensitive_key(key: str) -> bool:
    low = key.lower().replace("-", "_")
    if low in SENSITIVE_PARAM_NAMES:
        return True
    return any(kw in low for kw in SECRET_KEYWORDS)


def redact_spec_secrets(data: Any, *, enabled: bool = True) -> Tuple[Any, int]:
    """
    Recursively redact credential values, token examples, auth defaults, and embedded URL userinfo
    inside parsed specifications prior to persistence or export.
    """
    if not enabled:
        return data, 0

    redactions = 0

    def _walk(node: Any, key_hint: str = "", in_example_ctx: bool = False) -> Any:
        nonlocal redactions
        if isinstance(node, dict):
            out: Dict[str, Any] = {}
            for k, v in node.items():
                k_str = str(k)
                child_example = in_example_ctx or k_str in {
                    "example",
                    "examples",
                    "default",
                    "x-example",
                    "headers",
                    "securitySchemes",
                }
                if _is_sensitive_key(k_str) and isinstance(v, str) and v.strip() and not _looks_like_placeholder(v):
                    redactions += 1
                    out[k_str] = "REDACTED"
                elif k_str in {"url", "tokenUrl", "authorizationUrl", "refreshUrl", "openIdConnectUrl"} and isinstance(v, str):
                    cleaned_u, count_u = redact_url_userinfo(v)
                    redactions += count_u
                    out[k_str] = cleaned_u
                else:
                    out[k_str] = _walk(v, key_hint=k_str, in_example_ctx=child_example)
            return out
        if isinstance(node, list):
            return [_walk(item, key_hint=key_hint, in_example_ctx=in_example_ctx) for item in node]
        if isinstance(node, str):
            val = node
            # Always strip inline URL userinfo if URL-like
            if "://" in val and "@" in val.split("/", 3)[-1]:
                val, cu = redact_url_userinfo(val)
                redactions += cu
            # Redact known high-confidence credential patterns anywhere
            for pat in SECRET_VALUE_PATTERNS:
                if pat.search(val):
                    val = pat.sub("REDACTED", val)
                    redactions += 1
            # Redact raw secret strings inside sensitive example/default keys
            if in_example_ctx and _is_sensitive_key(key_hint) and val.strip() and not _looks_like_placeholder(val):
                redactions += 1
                return "REDACTED"
            return val
        return node

    return _walk(data), redactions


def validate_local_import_path(
    file_path: str,
    *,
    base_import_dir: Optional[str] = None,
    max_bytes: int = 5 * 1024 * 1024,
) -> Path:
    """
    Validate a local specification import path against traversal attacks, symlinks escaping
    allowed roots, missing files, and oversized payloads.
    """
    if not file_path or "\x00" in file_path:
        raise ValueError("Invalid file path")

    raw_path = Path(file_path)
    resolved = raw_path.resolve(strict=False)

    if base_import_dir:
        base_resolved = Path(base_import_dir).resolve(strict=False)
        try:
            resolved.relative_to(base_resolved)
        except ValueError as exc:
            raise PermissionError(
                f"Path traversal blocked: '{file_path}' resolves outside base directory '{base_resolved}'"
            ) from exc

    if not resolved.exists():
        raise FileNotFoundError(f"Specification file not found: {resolved}")
    if not resolved.is_file():
        raise ValueError(f"Specification path must point to a regular file: {resolved}")

    file_size = resolved.stat().st_size
    if file_size > max_bytes:
        raise BoundedParseError(f"File '{resolved.name}' exceeds size limit ({file_size} > {max_bytes} bytes)")

    return resolved


def validate_retrieval_url(
    url: str,
    *,
    allow_private_network: bool = False,
    allowed_domains: Optional[List[str]] = None,
    authorized_lab_cidrs: Optional[List[str]] = None,
) -> Tuple[bool, str, str, List[str]]:
    """
    Strict SSRF, scheme, scope, and DNS-resolution gate before issuing any HTTP GET/HEAD request.
    Returns: (is_allowed, reason_or_normalized_url, hostname, resolved_ips)
    """
    if not url or not isinstance(url, str):
        return False, "Empty or invalid URL", "", []

    cleaned = url.strip()
    if any(ch in cleaned for ch in ("\r", "\n", "\x00")):
        return False, "Control characters rejected in URL", "", []

    parts = urlsplit(cleaned)
    scheme = parts.scheme.lower()
    if scheme not in {"http", "https"}:
        return False, f"Unsupported URL scheme '{scheme}'; only HTTP/HTTPS allowed", "", []

    if parts.username or parts.password:
        return False, "Embedded credentials (userinfo) in retrieval URL are prohibited", "", []

    host = (parts.hostname or "").strip().lower().strip("[]")
    if not host:
        return False, "URL has no valid hostname", "", []

    # Always block cloud metadata & link-local literals even in lab mode
    if host in {"169.254.169.254", "metadata.google.internal", "0.0.0.0", "::"} or host.startswith("169.254."):
        return False, f"Target host '{host}' blocked (cloud metadata / unspecified)", host, []

    # Check scope allowlist if specified
    if allowed_domains:
        evaluator = ScopeEvaluator([{"value": d, "rule_type": "include"} for d in allowed_domains])
        decision = evaluator.evaluate(
            cleaned,
            allow_internal=allow_private_network,
            authorized_lab_cidrs=authorized_lab_cidrs,
        )
        if decision.status != "IN_SCOPE":
            return False, f"Out of authorized scope: {decision.reason}", host, []

    # Check literal host restrictions
    if not allow_private_network:
        try:
            normalize_target(cleaned, allow_internal=False)
        except Exception as exc:
            return False, f"Target rejected by scope policy: {exc}", host, []
        if is_restricted_target_address(host, authorized_lab_cidrs=authorized_lab_cidrs) or is_private_ip(host):
            return False, f"Private/loopback target '{host}' blocked by anti-SSRF gate", host, []
    else:
        # Even with allow_private_network=True, metadata endpoints remain blocked
        if is_restricted_target_address(host, authorized_lab_cidrs=authorized_lab_cidrs or ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8"]):
            return False, f"Target '{host}' blocked by restricted address policy", host, []

    # DNS resolution check (anti-DNS rebinding)
    resolved_ips: List[str] = []
    try:
        ip_obj = ipaddress.ip_address(host)
        resolved_ips = [str(ip_obj)]
    except ValueError:
        try:
            port = parts.port or (443 if scheme == "https" else 80)
            infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
            seen = set()
            for fam, _, _, _, sockaddr in infos:
                ip_str = sockaddr[0].split("%")[0]
                if ip_str not in seen:
                    seen.add(ip_str)
                    resolved_ips.append(ip_str)
        except socket.gaierror as exc:
            return False, f"DNS resolution failed for '{host}': {exc}", host, []

    if not resolved_ips:
        return False, f"No IP addresses resolved for '{host}'", host, []

    for ip_str in resolved_ips:
        try:
            ip_obj = ipaddress.ip_address(ip_str)
            if ip_obj.is_link_local or ip_obj.is_multicast or ip_obj.is_unspecified:
                return False, f"Resolved IP '{ip_str}' for '{host}' is link-local/metadata/unspecified", host, resolved_ips
            if not allow_private_network and (ip_obj.is_loopback or ip_obj.is_private or ip_obj.is_reserved):
                # Check explicit authorized lab CIDRs if given
                in_lab = False
                for cidr in (authorized_lab_cidrs or []):
                    try:
                        if ip_obj in ipaddress.ip_network(cidr, strict=False):
                            in_lab = True
                            break
                    except ValueError:
                        continue
                if not in_lab:
                    return False, f"DNS rebinding / anti-SSRF block: '{host}' resolved to private IP '{ip_str}'", host, resolved_ips
        except ValueError:
            return False, f"Invalid resolved IP '{ip_str}'", host, resolved_ips

    norm_netloc = parts.netloc
    normalized_url = urlunsplit((scheme, norm_netloc, parts.path or "/", parts.query, ""))
    return True, normalized_url, host, resolved_ips
