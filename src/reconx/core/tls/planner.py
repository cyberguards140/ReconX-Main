"""
ReconX Stage 21 — TLS Intelligence Discovery Planner & Scope Gate.
Plans non-intrusive TLS reconnaissance sessions, enforces RFC 1918 private IP gates,
and budgets connection volume per endpoint.
"""

from __future__ import annotations

import ipaddress
import logging
import socket
from typing import List, Optional

from reconx.core.tls.models import TLSCollectionPlan

logger = logging.getLogger("reconx.core.tls.planner")


class TLSDiscoveryPlanner:
    """Plans scoped and budgeted TLS collection tasks."""

    DEFAULT_TLS_PORTS = [443, 8443]

    @classmethod
    def create_plan(
        cls,
        target: str,
        ports: Optional[List[int]] = None,
        probe_protocols: bool = True,
        test_ciphers: bool = True,
        test_alpn: bool = True,
        test_resumption: bool = True,
        test_starttls: bool = False,
        timeout: float = 5.0,
        allow_private: bool = False,
    ) -> TLSCollectionPlan:
        """
        Validate scope and create bounded execution plan.
        """
        clean_target = target.strip().lower().rstrip(".")
        resolved_ports = ports or cls.DEFAULT_TLS_PORTS

        # Validate target IP scope
        is_private = False
        try:
            ip_obj = ipaddress.ip_address(clean_target)
            if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or clean_target == "169.254.169.254":
                is_private = True
        except ValueError:
            # Domain name; resolve IP for scope check
            try:
                addr_info = socket.getaddrinfo(clean_target, 443, family=socket.AF_UNSPEC, type=socket.SOCK_STREAM)
                if addr_info:
                    resolved_ip = addr_info[0][4][0]
                    ip_obj = ipaddress.ip_address(resolved_ip)
                    if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local:
                        is_private = True
            except Exception:
                pass

        if is_private and not allow_private:
            raise ValueError(f"Target '{clean_target}' resolves to private/loopback address and allow_private is False")

        endpoints = [(clean_target, p) for p in resolved_ports]
        protocols = ["TLSv1.3", "TLSv1.2", "TLSv1.1", "TLSv1.0"] if probe_protocols else []

        # Calculate probe budget per endpoint: 1 (main) + 1 (resumption) + N (protocol checks)
        probes_per_endpoint = 1
        if test_resumption:
            probes_per_endpoint += 1
        if probe_protocols:
            probes_per_endpoint += len(protocols)

        total_budget = len(endpoints) * probes_per_endpoint

        return TLSCollectionPlan(
            target=clean_target,
            endpoints=endpoints,
            probe_protocols=protocols,
            test_ciphers=test_ciphers,
            test_alpn=test_alpn,
            test_resumption=test_resumption,
            test_starttls=test_starttls,
            timeout=timeout,
            allow_private=allow_private,
            estimated_probe_count=total_budget,
        )


tls_planner = TLSDiscoveryPlanner()
