"""Target normalization, classification, and centralized scope evaluation for ReconX."""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import urlsplit, urlunsplit


class TargetValidationError(ValueError):
    """Raised when a target cannot be normalized or validated."""
    pass


@dataclass(frozen=True)
class NormalizedTarget:
    value: str
    target_type: str


@dataclass(frozen=True)
class ScopeDecision:
    target: str
    normalized_target: str
    target_type: str
    status: str  # "IN_SCOPE", "OUT_OF_SCOPE", "UNKNOWN"
    matched_rule_id: str | None = None
    matched_rule_pattern: str | None = None
    reason: str = ""

    @property
    def in_scope(self) -> bool:
        return self.status == "IN_SCOPE"


class ScopeRuleLike(Protocol):
    id: str
    rule_type: str  # "INCLUDE" or "EXCLUDE"
    pattern: str
    normalized_pattern: str
    resource_type: str
    is_active: bool


def get_configured_lab_cidrs() -> list[str]:
    """Retrieve configured authorized lab CIDRs from defaults.yaml or environment."""
    try:
        from reconx.core.config.manager import config_manager
        return config_manager.get_authorized_lab_cidrs()
    except Exception:
        import os
        env_val = os.getenv("RECONX_AUTHORIZED_LAB_CIDRS")
        return [c.strip() for c in env_val.split(",") if c.strip()] if env_val else []


def is_restricted_target_address(
    host_or_ip: str,
    authorized_lab_cidrs: list[str] | None = None,
) -> bool:
    """Check if an address is restricted: loopback, link-local / cloud metadata (169.254.x.x), localhost, or unspecified.

    When authorized_lab_cidrs is provided or configured, private IP addresses within those CIDRs
    are permitted for authorized lab research, while unauthorized internal addresses and
    localhost/metadata remain strictly blocked.
    """
    cleaned = host_or_ip.strip().lower().strip("[]")
    if "://" in cleaned or "/" in cleaned:
        try:
            parsed = urlsplit(cleaned if "://" in cleaned else f"http://{cleaned}")
            if parsed.hostname:
                cleaned = parsed.hostname.lower()
        except Exception:
            pass

    if cleaned in {
        "localhost",
        "127.0.0.1",
        "0.0.0.0",
        "169.254.169.254",
        "::1",
    } or cleaned.endswith(".localhost"):
        return True

    ip_obj = None
    try:
        ip_obj = ipaddress.ip_address(cleaned)
    except ValueError:
        try:
            val = int(cleaned, 0)
            if 0 <= val <= 0xFFFFFFFF:
                ip_obj = ipaddress.IPv4Address(val)
        except (ValueError, OverflowError):
            pass

        if not ip_obj:
            try:
                import socket
                packed = socket.inet_aton(cleaned)
                if len(packed) == 4 and cleaned.replace(".", "").isalnum():
                    ip_obj = ipaddress.IPv4Address(packed)
            except (socket.error, ValueError, OSError):
                pass

    if ip_obj:
        if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped:
            ip_obj = ip_obj.ipv4_mapped

        # 1. Unconditionally restricted: loopback, link-local, unspecified, multicast, cloud metadata
        if (
            ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_unspecified
            or ip_obj.is_multicast
            or str(ip_obj) == "0.0.0.0"
            or str(ip_obj) == "169.254.169.254"
        ):
            return True

        # 2. RFC 5737 documentation test nets are permitted for test suites
        is_test_net = (
            ip_obj.version == 4
            and (
                ip_obj in ipaddress.ip_network("192.0.2.0/24")
                or ip_obj in ipaddress.ip_network("198.51.100.0/24")
                or ip_obj in ipaddress.ip_network("203.0.113.0/24")
            )
        )
        if is_test_net:
            return False

        # 3. Check explicitly authorized private lab CIDRs
        active_lab_cidrs = (
            authorized_lab_cidrs
            if authorized_lab_cidrs is not None
            else get_configured_lab_cidrs()
        )
        if active_lab_cidrs:
            for cidr in active_lab_cidrs:
                try:
                    net = ipaddress.ip_network(cidr.strip(), strict=False)
                    if ip_obj in net:
                        return False  # Target matches explicitly authorized private lab network
                except ValueError:
                    pass

        # 4. Standard private, reserved, and carrier-grade NAT blocks are restricted
        return (
            ip_obj.is_private
            or ip_obj.is_reserved
            or (ip_obj.version == 4 and ip_obj in ipaddress.ip_network("100.64.0.0/10"))
        )

    return False


def _is_hostname(value: str, allow_single_label: bool = False) -> bool:
    if len(value) > 253:
        return False
    if "." not in value:
        if not allow_single_label:
            return False
        return (
            0 < len(value) <= 63
            and value[0] != "-"
            and value[-1] != "-"
            and all(char.isalnum() or char == "-" for char in value)
        )
    return all(
        0 < len(label) <= 63
        and label[0] != "-"
        and label[-1] != "-"
        and all(char.isalnum() or char == "-" for char in label)
        for label in value.split(".")
    )


def normalize_target(
    value: str,
    declared_type: str | None = None,
    *,
    allow_wildcard: bool = False,
    allow_internal: bool = False,
) -> NormalizedTarget:
    raw = value.strip()
    if not raw:
        raise TargetValidationError("Target cannot be empty")

    if raw == "*":
        raise TargetValidationError(
            "Bare wildcard '*' is disallowed. Specify a domain wildcard such as '*.example.com'."
        )

    wildcard = raw.startswith("*.")
    if wildcard:
        if not allow_wildcard:
            raise TargetValidationError("Wildcards are permitted only in scope rules")
        raw = raw[2:]

    # Check for unconditionally restricted targets (loopback, metadata, localhost, unspecified)
    if is_restricted_target_address(raw, authorized_lab_cidrs=[]):
        cleaned_check = raw.strip().lower().strip("[]")
        # Standard private lab IPs are allowed if allow_internal=True or if standard RFC1918 (for scope definition)
        # But loopback, metadata, 0.0.0.0, and localhost are unconditionally restricted
        if (
            cleaned_check in {"localhost", "0.0.0.0", "127.0.0.1", "169.254.169.254", "::1", "::"}
            or cleaned_check.startswith("127.")
            or cleaned_check.startswith("169.254.")
            or cleaned_check.endswith(".localhost")
        ):
            raise TargetValidationError(f"Target '{value}' is restricted (loopback/internal/metadata)")

    try:
        network = ipaddress.ip_network(raw, strict=False)
        actual_type = "ip" if network.prefixlen == network.max_prefixlen else "cidr"
        if network.is_loopback or network.is_link_local or network.is_unspecified:
            raise TargetValidationError(f"Target '{value}' is restricted (loopback/internal/metadata)")
        normalized = str(network.network_address) if actual_type == "ip" else str(network)
    except ValueError:
        parsed = urlsplit(raw)
        if parsed.scheme:
            if parsed.scheme.lower() not in {"http", "https"}:
                raise TargetValidationError("Only HTTP and HTTPS URLs are supported")
            host = parsed.hostname
            if not host:
                raise TargetValidationError("URL has no host")
            cleaned_host = host.strip().lower().strip("[]")
            if (
                cleaned_host in {"localhost", "0.0.0.0", "127.0.0.1", "169.254.169.254", "::1", "::"}
                or cleaned_host.startswith("127.")
                or cleaned_host.startswith("169.254.")
                or cleaned_host.endswith(".localhost")
            ):
                raise TargetValidationError(f"Target URL host '{host}' is restricted (loopback/internal/metadata)")
            port = parsed.port
            host_str = f"[{host}]" if ":" in host and not host.startswith("[") else host
            netloc = f"{host_str}:{port}" if port and port not in (80, 443) else host_str
            normalized = urlunsplit((parsed.scheme.lower(), netloc, parsed.path or "/", parsed.query, ""))
            actual_type = "url"
        else:
            if not _is_hostname(raw):
                raise TargetValidationError(f"Invalid domain or hostname: {raw}")
            normalized = raw.lower()
            actual_type = "subdomain" if normalized.count(".") > 1 else "domain"

    if wildcard:
        normalized = f"*.{normalized}"

    if declared_type and declared_type != actual_type:
        if not (
            (declared_type == "domain" and actual_type == "subdomain")
            or (declared_type == "subdomain" and actual_type == "domain")
        ):
            raise TargetValidationError(
                f"Target type mismatch: declared '{declared_type}', deduced '{actual_type}'"
            )

    return NormalizedTarget(value=normalized, target_type=actual_type)


def scope_allows(
    target: NormalizedTarget,
    include_rules: list[NormalizedTarget],
    exclude_rules: list[NormalizedTarget],
) -> bool:
    """Return true only when included by a boundary-safe rule and not excluded."""
    if any(_rule_matches(rule, target) for rule in exclude_rules):
        return False
    return any(_rule_matches(rule, target) for rule in include_rules)


def _rule_matches(rule: NormalizedTarget, target: NormalizedTarget) -> bool:
    if rule.target_type in {"domain", "subdomain"}:
        rule_host = rule.value
        target_host = _host_for(target)
        if target_host is None:
            return False
        if rule_host.startswith("*."):
            suffix = rule_host[2:]
            return target_host.endswith(f".{suffix}")
        return target_host == rule_host
    if rule.target_type in {"ip", "cidr"}:
        try:
            target_ip = ipaddress.ip_address(_host_for(target) or "")
            return target_ip in ipaddress.ip_network(rule.value, strict=False)
        except ValueError:
            return False
    if rule.target_type == "url" and target.target_type == "url":
        rule_url, target_url = urlsplit(rule.value), urlsplit(target.value)
        rule_path = rule_url.path.rstrip("/")
        target_path = target_url.path.rstrip("/")
        path_matches = (
            target_path == rule_path
            or target_url.path.startswith(rule_path + "/")
            or rule_path == ""
        )
        return (
            rule_url.scheme == target_url.scheme
            and rule_url.netloc == target_url.netloc
            and path_matches
        )
    return False


def _host_for(target: NormalizedTarget) -> str | None:
    if target.target_type == "url":
        return urlsplit(target.value).hostname
    return target.value if target.target_type in {"domain", "subdomain", "ip"} else None


class ScopeEvaluator:
    """Centralized scope evaluator enforcing fail-closed boundary isolation."""

    def __init__(self, rules: list[Any] | None = None):
        self.rules: list[Any] = list(rules) if rules is not None else []

    def evaluate(
        self,
        target: str | NormalizedTarget,
        rules: list[Any] | None = None,
        *,
        allow_internal: bool = False,
        authorized_lab_cidrs: list[str] | None = None,
    ) -> ScopeDecision:
        active_rules = self.rules if rules is None else list(rules)
        if isinstance(target, NormalizedTarget):
            norm_target = target
            raw_str = target.value
        else:
            raw_str = str(target).strip()
            try:
                norm_target = normalize_target(
                    raw_str, allow_wildcard=False, allow_internal=allow_internal
                )
            except TargetValidationError as e:
                return ScopeDecision(
                    target=raw_str,
                    normalized_target=raw_str,
                    target_type="unknown",
                    status="OUT_OF_SCOPE",
                    reason=f"Target validation failed: {e}",
                )

        candidate_host = _host_for(norm_target) or norm_target.value
        if not allow_internal and is_restricted_target_address(
            candidate_host, authorized_lab_cidrs=authorized_lab_cidrs
        ):
            return ScopeDecision(
                target=raw_str,
                normalized_target=norm_target.value,
                target_type=norm_target.target_type,
                status="OUT_OF_SCOPE",
                reason=f"Address '{candidate_host}' is in a restricted or cloud-metadata address block (SSRF protection)",
            )

        exclude_rules: list[tuple[NormalizedTarget, str, str]] = []
        include_rules: list[tuple[NormalizedTarget, str, str]] = []

        for r in active_rules:
            if isinstance(r, dict):
                if not r.get("is_active", True):
                    continue
                rtype = str(r.get("rule_type", "")).upper()
                pat = str(r.get("normalized_pattern") or r.get("pattern", ""))
                rid = str(r.get("id", ""))
                raw_pat = str(r.get("pattern", pat))
            else:
                if not getattr(r, "is_active", True):
                    continue
                rtype = str(getattr(r, "rule_type", "")).upper()
                pat = str(getattr(r, "normalized_pattern", None) or getattr(r, "pattern", ""))
                rid = str(getattr(r, "id", ""))
                raw_pat = str(getattr(r, "pattern", pat))

            try:
                rule_norm = normalize_target(
                    pat, allow_wildcard=True, allow_internal=allow_internal
                )
                if rtype == "EXCLUDE":
                    exclude_rules.append((rule_norm, rid, raw_pat))
                elif rtype == "INCLUDE":
                    include_rules.append((rule_norm, rid, raw_pat))
            except TargetValidationError:
                pass

        for rule_norm, rid, raw_pat in exclude_rules:
            if _rule_matches(rule_norm, norm_target):
                return ScopeDecision(
                    target=raw_str,
                    normalized_target=norm_target.value,
                    target_type=norm_target.target_type,
                    status="OUT_OF_SCOPE",
                    matched_rule_id=rid,
                    matched_rule_pattern=raw_pat,
                    reason=f"Target matches exclusion rule: {raw_pat}",
                )

        for rule_norm, rid, raw_pat in include_rules:
            if _rule_matches(rule_norm, norm_target):
                return ScopeDecision(
                    target=raw_str,
                    normalized_target=norm_target.value,
                    target_type=norm_target.target_type,
                    status="IN_SCOPE",
                    matched_rule_id=rid,
                    matched_rule_pattern=raw_pat,
                    reason=f"Target matches inclusion rule: {raw_pat}",
                )

        return ScopeDecision(
            target=raw_str,
            normalized_target=norm_target.value,
            target_type=norm_target.target_type,
            status="UNKNOWN",
            matched_rule_id=None,
            matched_rule_pattern=None,
            reason="Target does not match any project inclusion rule (default deny: do not execute active testing)",
        )
