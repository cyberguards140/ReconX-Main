"""
ReconX Stage 18 — Port Normalizer & Scope Validation Subsystem.
Provides standards-compliant port specification parsing, state normalization,
and multi-boundary scope validation to prevent unauthorized active scanning.
"""

from __future__ import annotations

import ipaddress
import logging
import re
import socket
from typing import Optional

from reconx.core.ports.models import (
    NormalizedTarget,
    PortProtocol,
    PortState,
    TargetScopeSpec,
)

logger = logging.getLogger("reconx.core.ports.normalizer")

# Special address definitions
CLOUD_METADATA_IP = "169.254.169.254"


class PortNormalizer:
    """Provides validated parsing of port lists, ranges, and tool state normalization."""

    @staticmethod
    def parse_ports(spec: str) -> list[int]:
        """
        Parse comma-separated port numbers and ranges (e.g. '80,443,8000-8005') into sorted,
        deduplicated integers. Validates strict numeric bounds (1-65535).
        """
        if not spec or not str(spec).strip():
            raise ValueError("Port specification cannot be empty")

        cleaned = str(spec).strip()
        ports: set[int] = set()

        # Split on commas
        tokens = [t.strip() for t in cleaned.split(",") if t.strip()]
        if not tokens:
            raise ValueError("No valid port tokens found in specification")

        for token in tokens:
            # Check for range: e.g. "8000-8010"
            if "-" in token:
                parts = token.split("-")
                if len(parts) != 2:
                    raise ValueError(f"Malformed port range token: '{token}'")
                try:
                    start = int(parts[0].strip())
                    end = int(parts[1].strip())
                except ValueError:
                    raise ValueError(f"Non-numeric values in port range: '{token}'")

                if start < 1 or end > 65535:
                    raise ValueError(f"Port range {start}-{end} outside valid bounds (1-65535)")
                if start > end:
                    raise ValueError(f"Inverted port range: start ({start}) exceeds end ({end})")

                for p in range(start, end + 1):
                    ports.add(p)
            else:
                # Single port token
                try:
                    p = int(token)
                except ValueError:
                    raise ValueError(f"Invalid non-numeric port token: '{token}'")

                if p < 1 or p > 65535:
                    raise ValueError(f"Port {p} outside valid bounds (1-65535)")
                ports.add(p)

        if not ports:
            raise ValueError("No valid ports parsed from specification")

        return sorted(list(ports))

    @staticmethod
    def normalize_state(raw_state: str, reason: Optional[str] = None) -> tuple[PortState, float]:
        """
        Normalize raw probe state string to canonical PortState with confidence score.
        Never collapses ambiguous states into definitive open/closed.
        """
        raw = (raw_state or "").strip().lower()
        res = (reason or "").strip().lower()

        if raw == "open" or "syn-ack" in res or "open" in raw:
            if "filtered" in raw or "open|filtered" in raw:
                return PortState.OPEN_FILTERED, 0.50
            return PortState.OPEN, 1.0

        if raw == "closed" or "conn-refused" in res or "reset" in res or "rst" in res:
            return PortState.CLOSED, 1.0

        if raw == "filtered" or "no-response" in res or "timeout" in res:
            return PortState.FILTERED, 0.85

        if raw == "open|filtered":
            return PortState.OPEN_FILTERED, 0.50

        if raw == "unfiltered":
            return PortState.UNFILTERED, 0.60

        if "unreachable" in raw or "host-unreachable" in res or "net-unreach" in res:
            return PortState.HOST_UNREACHABLE, 0.90

        if "no-response" in raw:
            return PortState.NO_RESPONSE, 0.70

        return PortState.UNKNOWN, 0.30


class PortScopeValidator:
    """
    Enforces multi-stage target scope boundaries, IDN normalization, IP validation,
    and DNS rebinding prevention.
    """

    @classmethod
    def normalize_and_validate_target(
        cls,
        target: str,
        scope: Optional[TargetScopeSpec] = None,
    ) -> NormalizedTarget:
        """
        Perform target classification, normalization, resolution, and scope check.
        """
        raw = (target or "").strip()
        if not raw:
            return NormalizedTarget(
                raw_target=raw,
                target_type="invalid",
                canonical_host="",
                is_in_scope=False,
                scope_violation_reason="Target string cannot be empty",
            )

        scope = scope or TargetScopeSpec()

        # Check explicit target exclusions first
        if raw in scope.excluded_targets:
            return NormalizedTarget(
                raw_target=raw,
                target_type="excluded",
                canonical_host=raw,
                is_in_scope=False,
                scope_violation_reason=f"Target '{raw}' is explicitly listed in scope exclusions",
            )

        # 1. Check if raw target is an IP address
        try:
            ip_obj = ipaddress.ip_address(raw.strip("[]"))
            is_ip = True
            is_v4 = ip_obj.version == 4
            target_type = "ipv4" if is_v4 else "ipv6"
            canonical_host = str(ip_obj)
            is_private = ip_obj.is_private
            is_loopback = ip_obj.is_loopback
            resolved_ips = [canonical_host]
        except ValueError:
            is_ip = False
            is_private = False
            is_loopback = False

        # 2. Check if CIDR network
        if not is_ip and "/" in raw:
            try:
                net_obj = ipaddress.ip_network(raw, strict=False)
                canonical_host = str(net_obj)
                # Ensure CIDR is not an entire massive internet range without explicit scope
                if (net_obj.version == 4 and net_obj.prefixlen < 24) or (net_obj.version == 6 and net_obj.prefixlen < 64):
                    if str(net_obj) not in scope.authorized_cidrs:
                        return NormalizedTarget(
                            raw_target=raw,
                            target_type="cidr",
                            canonical_host=canonical_host,
                            is_in_scope=False,
                            scope_violation_reason=f"Large CIDR network /{net_obj.prefixlen} requires explicit authorization in authorized_cidrs",
                        )
                return NormalizedTarget(
                    raw_target=raw,
                    target_type="cidr",
                    canonical_host=canonical_host,
                    is_in_scope=True,
                    is_private=net_obj.is_private,
                    is_loopback=net_obj.is_loopback,
                )
            except ValueError:
                pass

        # 3. Hostname / Domain processing
        if not is_ip:
            # Handle IDN punycode
            clean_host = raw.strip().lower()
            if clean_host.startswith("http://") or clean_host.startswith("https://"):
                clean_host = clean_host.split("://", 1)[1].split("/", 1)[0].split(":", 1)[0]
            try:
                canonical_host = clean_host.encode("idna").decode("ascii")
            except Exception:
                canonical_host = clean_host

            target_type = "domain"
            resolved_ips = []
            try:
                addr_infos = socket.getaddrinfo(canonical_host, None, family=socket.AF_UNSPEC, type=socket.SOCK_STREAM)
                for addr in addr_infos:
                    ip_str = addr[4][0]
                    if ip_str not in resolved_ips:
                        resolved_ips.append(ip_str)
            except Exception as e:
                logger.debug(f"Could not resolve host '{canonical_host}' during scope check: {e}")

            # Check if any resolved IP is loopback or private
            for ip_str in resolved_ips:
                try:
                    ip_o = ipaddress.ip_address(ip_str)
                    if ip_o.is_loopback:
                        is_loopback = True
                    if ip_o.is_private:
                        is_private = True
                    if ip_str == CLOUD_METADATA_IP:
                        return NormalizedTarget(
                            raw_target=raw,
                            target_type=target_type,
                            canonical_host=canonical_host,
                            resolved_ips=resolved_ips,
                            is_in_scope=False,
                            scope_violation_reason=f"Resolved IP {ip_str} is forbidden cloud metadata endpoint (SSRF defense)",
                        )
                except ValueError:
                    pass

        # Boundary checks: Cloud Metadata Protection
        if canonical_host == CLOUD_METADATA_IP:
            return NormalizedTarget(
                raw_target=raw,
                target_type=target_type,
                canonical_host=canonical_host,
                is_in_scope=False,
                scope_violation_reason="Target is forbidden cloud metadata IP (169.254.169.254)",
            )

        # Boundary checks: Loopback Protection
        if is_loopback and not scope.allow_loopback:
            return NormalizedTarget(
                raw_target=raw,
                target_type=target_type,
                canonical_host=canonical_host,
                resolved_ips=resolved_ips,
                is_in_scope=False,
                is_loopback=True,
                scope_violation_reason="Loopback address (127.0.0.0/8 or ::1) is disallowed without explicit allow_loopback=True",
            )

        # Boundary checks: Private IP Protection (excluding loopback)
        if is_private and not is_loopback and not scope.allow_private:
            return NormalizedTarget(
                raw_target=raw,
                target_type=target_type,
                canonical_host=canonical_host,
                resolved_ips=resolved_ips,
                is_in_scope=False,
                is_private=True,
                scope_violation_reason="RFC1918 private IP is disallowed without explicit allow_private=True authorization",
            )

        # Check explicit authorized lists if provided
        if scope.authorized_targets:
            is_matched = False
            for auth in scope.authorized_targets:
                if canonical_host == auth or canonical_host.endswith(f".{auth}") or raw == auth:
                    is_matched = True
                    break
                # Check resolved IPs
                if any(ip == auth for ip in resolved_ips):
                    is_matched = True
                    break
            if not is_matched:
                return NormalizedTarget(
                    raw_target=raw,
                    target_type=target_type,
                    canonical_host=canonical_host,
                    resolved_ips=resolved_ips,
                    is_in_scope=False,
                    scope_violation_reason=f"Target '{canonical_host}' is outside explicitly configured authorized targets",
                )

        return NormalizedTarget(
            raw_target=raw,
            target_type=target_type,
            canonical_host=canonical_host,
            resolved_ips=resolved_ips,
            is_in_scope=True,
            is_private=is_private,
            is_loopback=is_loopback,
        )
