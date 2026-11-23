"""
ReconX Stage 19 — Service Normalizer, Confidence Engine & Scope Enforcer.
Evaluates evidence-based confidence levels, standardizes protocol keys,
classifies service states, and prevents unauthorized scanning out-of-scope.
"""

from __future__ import annotations

import ipaddress
import logging
import socket
from typing import Optional

from reconx.core.ports.models import NormalizedTarget, TargetScopeSpec
from reconx.core.ports.normalizer import PortScopeValidator
from reconx.core.services.catalogue import ProtocolCatalogueRegistry
from reconx.core.services.models import (
    HostServiceDossier,
    RecognitionMethod,
    ServiceConfidence,
    ServiceObservation,
    ServiceState,
)

logger = logging.getLogger("reconx.core.services.normalizer")


class ServiceNormalizer:
    """Normalizes service names, protocols, and evaluates explainable confidence."""

    PROTOCOL_ALIASES: dict[str, str] = {
        "http-alt": "http",
        "web": "http",
        "ssl/http": "https",
        "https-alt": "https",
        "ssl/https": "https",
        "domain": "dns",
        "named": "dns",
        "netbios-ssn": "smb",
        "microsoft-ds": "smb",
        "ms-sql-s": "mssql",
        "ms-sql": "mssql",
        "postgres": "postgresql",
        "pg": "postgresql",
        "sshd": "ssh",
        "ftpd": "ftp",
        "smtpd": "smtp",
        "esmtp": "smtp",
        "imapd": "imap",
        "pop3d": "pop3",
        "k8s": "k8s_api",
        "kube-apiserver": "k8s_api",
        "sunrpc": "rpc",
        "portmapper": "rpc",
        "mosquitto": "mqtt",
    }

    @classmethod
    def normalize_protocol_id(cls, raw_protocol: str) -> str:
        """Map raw protocol strings into canonical catalogue protocol keys."""
        cleaned = (raw_protocol or "").strip().lower()
        return cls.PROTOCOL_ALIASES.get(cleaned, cleaned)

    @classmethod
    def evaluate_confidence(
        cls,
        state: ServiceState,
        method: RecognitionMethod,
        has_handshake: bool = False,
        has_banner: bool = False,
        has_product: bool = False,
        has_tls: bool = False,
    ) -> tuple[ServiceConfidence, float]:
        """
        Calculates explainable confidence score.
        A port number alone is strictly LOW confidence (0.35) and PROBABLE state.
        """
        if state in (ServiceState.UNKNOWN, ServiceState.NO_RESPONSE, ServiceState.TIMEOUT, ServiceState.ERROR):
            return ServiceConfidence.UNKNOWN, 0.10

        if method == RecognitionMethod.PORT_INFERRED:
            return ServiceConfidence.LOW, 0.35

        if has_handshake or (has_banner and has_product):
            return ServiceConfidence.CONFIRMED, 1.0

        if has_banner or has_product or (has_tls and method == RecognitionMethod.TLS_ALPN):
            return ServiceConfidence.HIGH, 0.85

        if method == RecognitionMethod.NMAP_SERVICE:
            return ServiceConfidence.HIGH, 0.85

        return ServiceConfidence.MEDIUM, 0.60

    @classmethod
    def build_dossier(
        cls,
        target: str,
        canonical_ip: str,
        observations: list[ServiceObservation],
        duration_seconds: float = 0.0,
        tool_id: str = "native_prober",
        execution_id: str = "",
    ) -> HostServiceDossier:
        """Aggregate individual service observations into a comprehensive host dossier."""
        identified = sum(1 for obs in observations if obs.state == ServiceState.IDENTIFIED)
        probable = sum(1 for obs in observations if obs.state == ServiceState.PROBABLE)
        unknown = sum(1 for obs in observations if obs.state == ServiceState.UNKNOWN)

        return HostServiceDossier(
            target=target,
            canonical_ip=canonical_ip,
            total_services_checked=len(observations),
            identified_count=identified,
            probable_count=probable,
            unknown_count=unknown,
            services=observations,
            duration_seconds=round(duration_seconds, 2),
            tool_id=tool_id,
            execution_id=execution_id,
        )


class ServiceScopeValidator:
    """Delegates to PortScopeValidator to ensure target authorization before probing."""

    @classmethod
    def validate_target(
        cls,
        target: str,
        scope: Optional[TargetScopeSpec] = None,
    ) -> NormalizedTarget:
        """Enforces scope boundaries and IP resolution safety."""
        return PortScopeValidator.normalize_and_validate_target(target, scope=scope)
