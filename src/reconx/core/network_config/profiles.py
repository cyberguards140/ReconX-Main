"""
ReconX Stage 23 — Unified Network Configuration Profiles.
Pre-loads authoritative built-in configuration profiles across all 10 network domains,
and manages custom profile creation, editing, duplication, validation, and persistence.
"""

from __future__ import annotations

import copy
from datetime import datetime, timezone
import json
import logging
from typing import Any, Dict, List, Optional

from reconx.core.network_config.models import (
    NetworkConfigurationProfile,
    NetworkProfileDomain,
    NetworkProfileLimits,
    NetworkWorkflowStepConfig,
)

logger = logging.getLogger(__name__)


class NetworkProfileManager:
    """Manager for built-in and user-defined network configuration profiles."""

    def __init__(self) -> None:
        self._profiles: Dict[str, NetworkConfigurationProfile] = {}
        self._initialize_builtin_profiles()

    def _initialize_builtin_profiles(self) -> None:
        """Register the 10 authoritative built-in network configuration profiles."""
        now = datetime.now(timezone.utc)

        # 1. Port Discovery
        self._register_profile(NetworkConfigurationProfile(
            profile_id="port_discovery_default",
            name="Fast TCP Port Discovery",
            domain=NetworkProfileDomain.PORT_DISCOVERY,
            description="High-speed SYN/Connect discovery across top 100 common network ports.",
            version="1.0.0",
            is_builtin=True,
            limits=NetworkProfileLimits(max_rate_pps=1000, max_concurrency=25, timeout_seconds=45),
            tool_configurations={
                "nmap": {
                    "syn_scan": True,
                    "top_ports": 100,
                    "timing": "T4",
                    "open_only": True,
                },
                "naabu": {
                    "top_ports": "100",
                    "scan_type": "s",
                    "rate": 1000,
                    "silent": True,
                },
            },
            workflow_steps=[
                NetworkWorkflowStepConfig(
                    step_id="step_port_discovery",
                    tool_id="nmap",
                    stage="PORT_DISCOVERY",
                    fallback_tool_id="native_socket",
                    options={"top_ports": 100, "syn_scan": True, "open_only": True},
                ),
            ],
            created_at=now,
            updated_at=now,
        ))

        # 2. TCP Discovery
        self._register_profile(NetworkConfigurationProfile(
            profile_id="tcp_thorough_discovery",
            name="Thorough TCP Port & Handshake Discovery",
            domain=NetworkProfileDomain.TCP_DISCOVERY,
            description="Comprehensive TCP scan across standard 1-1000 ports with connect verification.",
            version="1.0.0",
            is_builtin=True,
            limits=NetworkProfileLimits(max_rate_pps=500, max_concurrency=20, timeout_seconds=90),
            tool_configurations={
                "nmap": {
                    "ports": "1-1000",
                    "syn_scan": True,
                    "timing": "T3",
                    "open_only": True,
                    "min_rate": 100,
                },
            },
            workflow_steps=[
                NetworkWorkflowStepConfig(
                    step_id="step_tcp_thorough",
                    tool_id="nmap",
                    stage="PORT_DISCOVERY",
                    fallback_tool_id="native_socket",
                    options={"ports": "1-1000", "timing": "T3", "open_only": True},
                ),
            ],
            created_at=now,
            updated_at=now,
        ))

        # 3. UDP Discovery
        self._register_profile(NetworkConfigurationProfile(
            profile_id="udp_authorized_discovery",
            name="Authorized UDP Service Discovery",
            domain=NetworkProfileDomain.UDP_DISCOVERY,
            description="Carefully scoped probe targeting essential UDP services (DNS, NTP, SNMP, DHCP).",
            version="1.0.0",
            is_builtin=True,
            limits=NetworkProfileLimits(max_rate_pps=100, max_concurrency=10, timeout_seconds=60),
            tool_configurations={
                "nmap": {
                    "udp_scan": True,
                    "ports": "53,67,68,123,161",
                    "timing": "T3",
                    "open_only": True,
                },
            },
            workflow_steps=[
                NetworkWorkflowStepConfig(
                    step_id="step_udp_discovery",
                    tool_id="nmap",
                    stage="PORT_DISCOVERY",
                    options={"udp_scan": True, "ports": "53,67,68,123,161"},
                ),
            ],
            created_at=now,
            updated_at=now,
        ))

        # 4. Host Discovery
        self._register_profile(NetworkConfigurationProfile(
            profile_id="host_discovery_ping",
            name="Non-Intrusive Host Discovery",
            domain=NetworkProfileDomain.HOST_DISCOVERY,
            description="Discovers active responsive hosts via ICMP/TCP SYN pings without port scanning.",
            version="1.0.0",
            is_builtin=True,
            limits=NetworkProfileLimits(max_rate_pps=500, max_concurrency=15, timeout_seconds=30),
            tool_configurations={
                "nmap": {
                    "ping_scan_only": True,
                    "tcp_syn_ping": "80,443",
                },
            },
            workflow_steps=[
                NetworkWorkflowStepConfig(
                    step_id="step_host_ping",
                    tool_id="nmap",
                    stage="PORT_DISCOVERY",
                    options={"ping_scan_only": True, "tcp_syn_ping": "80,443"},
                ),
            ],
            created_at=now,
            updated_at=now,
        ))

        # 5. Service Identification
        self._register_profile(NetworkConfigurationProfile(
            profile_id="service_identification_standard",
            name="Multi-Protocol Service Identification",
            domain=NetworkProfileDomain.SERVICE_IDENTIFICATION,
            description="Identifies protocols and daemons operating behind discovered ports.",
            version="1.0.0",
            is_builtin=True,
            limits=NetworkProfileLimits(max_rate_pps=300, max_concurrency=10, timeout_seconds=60),
            tool_configurations={
                "nmap": {
                    "service_version": True,
                    "version_intensity": 7,
                    "open_only": True,
                },
                "native_service": {
                    "grab_banner": True,
                    "tls_autodetect": True,
                },
            },
            workflow_steps=[
                NetworkWorkflowStepConfig(
                    step_id="step_service_id",
                    tool_id="native_service",
                    stage="SERVICE_DETECTION",
                    fallback_tool_id="nmap",
                    options={"grab_banner": True, "tls_autodetect": True},
                ),
            ],
            created_at=now,
            updated_at=now,
        ))

        # 6. Version & Banner Collection
        self._register_profile(NetworkConfigurationProfile(
            profile_id="version_banner_intelligence",
            name="Service Version & Banner Fingerprinting",
            domain=NetworkProfileDomain.VERSION_BANNER,
            description="Extracts raw response banners and normalizes product vendors and version strings.",
            version="1.0.0",
            is_builtin=True,
            limits=NetworkProfileLimits(max_rate_pps=200, max_concurrency=10, timeout_seconds=45),
            tool_configurations={
                "native_banner": {
                    "cpe_matching": True,
                    "normalize_product": True,
                    "max_bytes": 4096,
                },
            },
            workflow_steps=[
                NetworkWorkflowStepConfig(
                    step_id="step_version_banner",
                    tool_id="native_banner",
                    stage="VERSION_BANNER",
                    options={"cpe_matching": True, "normalize_product": True},
                ),
            ],
            created_at=now,
            updated_at=now,
        ))

        # 7. TLS Collection
        self._register_profile(NetworkConfigurationProfile(
            profile_id="tls_cryptographic_collection",
            name="Advanced TLS & Cryptographic Profiling",
            domain=NetworkProfileDomain.TLS_COLLECTION,
            description="Inspects TLS protocols, negotiated cipher suites, ALPN, and OCSP stapling.",
            version="1.0.0",
            is_builtin=True,
            limits=NetworkProfileLimits(max_rate_pps=100, max_concurrency=5, timeout_seconds=45),
            tool_configurations={
                "native_tls": {
                    "test_alpn": True,
                    "test_ciphers": True,
                    "test_ocsp": True,
                },
                "openssl": {
                    "showcerts": True,
                    "brief": True,
                    "alpn": "h2,http/1.1",
                },
            },
            workflow_steps=[
                NetworkWorkflowStepConfig(
                    step_id="step_tls_profile",
                    tool_id="native_tls",
                    stage="TLS",
                    fallback_tool_id="openssl",
                    options={"test_alpn": True, "test_ciphers": True, "test_ocsp": True},
                ),
            ],
            created_at=now,
            updated_at=now,
        ))

        # 8. Certificate Collection
        self._register_profile(NetworkConfigurationProfile(
            profile_id="certificate_chain_discovery",
            name="Certificate & Trust Chain Discovery",
            domain=NetworkProfileDomain.CERTIFICATE_COLLECTION,
            description="Collects full certificate chains, Subject Alternative Names (SANs), and CA issuers.",
            version="1.0.0",
            is_builtin=True,
            limits=NetworkProfileLimits(max_rate_pps=100, max_concurrency=5, timeout_seconds=30),
            tool_configurations={
                "openssl": {
                    "showcerts": True,
                },
                "native_tls": {
                    "test_ciphers": False,
                    "test_alpn": False,
                },
            },
            workflow_steps=[
                NetworkWorkflowStepConfig(
                    step_id="step_cert_chain",
                    tool_id="openssl",
                    stage="TLS",
                    fallback_tool_id="native_tls",
                    options={"showcerts": True},
                ),
            ],
            created_at=now,
            updated_at=now,
        ))

        # 9. Network Relationship Queries
        self._register_profile(NetworkConfigurationProfile(
            profile_id="network_relationship_mapping",
            name="Infrastructure Topology & Dependency Query",
            domain=NetworkProfileDomain.NETWORK_RELATIONSHIP,
            description="Queries network ownership, CIDR prefixes, BGP ASNs, and PTR reverse DNS.",
            version="1.0.0",
            is_builtin=True,
            limits=NetworkProfileLimits(max_rate_pps=200, max_concurrency=10, timeout_seconds=30),
            tool_configurations={
                "dnsx": {
                    "ptr": True,
                    "resp": True,
                    "silent": True,
                },
            },
            workflow_steps=[
                NetworkWorkflowStepConfig(
                    step_id="step_topology_query",
                    tool_id="dnsx",
                    stage="TOPOLOGY",
                    options={"ptr": True, "resp": True, "silent": True},
                ),
            ],
            created_at=now,
            updated_at=now,
        ))

        # 10. Combined Network Recon Pipeline
        self._register_profile(NetworkConfigurationProfile(
            profile_id="combined_network_recon_pipeline",
            name="Unified Network Reconnaissance Pipeline",
            domain=NetworkProfileDomain.COMBINED_NETWORK_RECON,
            description="Sequential pipeline: Port discovery ➔ Service identification ➔ Version intelligence ➔ TLS profiling.",
            version="1.0.0",
            is_builtin=True,
            limits=NetworkProfileLimits(max_rate_pps=500, max_concurrency=15, timeout_seconds=120),
            tool_configurations={
                "nmap": {
                    "syn_scan": True,
                    "top_ports": 100,
                    "timing": "T4",
                    "open_only": True,
                },
                "native_service": {
                    "grab_banner": True,
                    "tls_autodetect": True,
                },
                "native_banner": {
                    "cpe_matching": True,
                    "normalize_product": True,
                },
                "native_tls": {
                    "test_alpn": True,
                    "test_ciphers": True,
                },
            },
            workflow_steps=[
                NetworkWorkflowStepConfig(
                    step_id="step1_ports",
                    tool_id="nmap",
                    stage="PORT_DISCOVERY",
                    fallback_tool_id="native_socket",
                    options={"top_ports": 100, "syn_scan": True, "open_only": True},
                ),
                NetworkWorkflowStepConfig(
                    step_id="step2_services",
                    tool_id="native_service",
                    stage="SERVICE_DETECTION",
                    is_optional=True,
                    options={"grab_banner": True, "tls_autodetect": True},
                ),
                NetworkWorkflowStepConfig(
                    step_id="step3_versions",
                    tool_id="native_banner",
                    stage="VERSION_BANNER",
                    is_optional=True,
                    options={"cpe_matching": True},
                ),
                NetworkWorkflowStepConfig(
                    step_id="step4_tls",
                    tool_id="native_tls",
                    stage="TLS",
                    is_optional=True,
                    fallback_tool_id="openssl",
                    options={"test_alpn": True, "test_ciphers": True},
                ),
            ],
            created_at=now,
            updated_at=now,
        ))

    def _register_profile(self, profile: NetworkConfigurationProfile) -> None:
        """Add profile to active registry."""
        self._profiles[profile.profile_id] = profile

    def get_profile(self, profile_id: str) -> Optional[NetworkConfigurationProfile]:
        """Retrieve profile by ID."""
        return self._profiles.get(profile_id)

    def list_profiles(
        self,
        domain: Optional[NetworkProfileDomain] = None,
    ) -> List[NetworkConfigurationProfile]:
        """List all available profiles, optionally filtered by domain."""
        profs = list(self._profiles.values())
        if domain:
            profs = [p for p in profs if p.domain == domain]
        return profs

    def save_custom_profile(
        self,
        profile: NetworkConfigurationProfile,
    ) -> NetworkConfigurationProfile:
        """Create or update a custom configuration profile."""
        profile.is_builtin = False
        profile.updated_at = datetime.now(timezone.utc)
        self._profiles[profile.profile_id] = profile
        return profile

    def duplicate_profile(
        self,
        source_profile_id: str,
        new_profile_id: str,
        new_name: str,
    ) -> Optional[NetworkConfigurationProfile]:
        """Clone an existing profile with a new ID and name."""
        src = self.get_profile(source_profile_id)
        if not src:
            return None

        cloned = copy.deepcopy(src)
        cloned.profile_id = new_profile_id
        cloned.name = new_name
        cloned.is_builtin = False
        now = datetime.now(timezone.utc)
        cloned.created_at = now
        cloned.updated_at = now

        self._profiles[new_profile_id] = cloned
        return cloned

    def delete_custom_profile(self, profile_id: str) -> bool:
        """Remove a custom profile (built-in profiles cannot be deleted)."""
        p = self.get_profile(profile_id)
        if not p or p.is_builtin:
            return False
        del self._profiles[profile_id]
        return True

    def reset_to_defaults(self) -> None:
        """Restore registry to original 10 built-in profiles."""
        self._profiles.clear()
        self._initialize_builtin_profiles()


# Global singleton instance
network_profile_manager = NetworkProfileManager()
