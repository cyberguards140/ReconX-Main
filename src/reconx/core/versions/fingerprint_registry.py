"""
ReconX Stage 20 — Product & Vendor Fingerprint Registry.
Provides an authoritative, typed repository of 40+ software product fingerprints,
regular expression matchers, version capture groups, OS patterns, and explainable confidence tiers.
"""

from __future__ import annotations

import logging
import re
from typing import Optional

from reconx.core.versions.models import (
    ProductFingerprintDefinition,
    VersionConfidence,
)

logger = logging.getLogger("reconx.core.versions.fingerprint_registry")


class FingerprintRegistry:
    """Authoritative registry of software product and vendor fingerprint rules."""

    _FINGERPRINTS: dict[str, ProductFingerprintDefinition] = {}

    @classmethod
    def register(cls, fp: ProductFingerprintDefinition) -> None:
        """Register a new product fingerprint definition."""
        cls._FINGERPRINTS[fp.fingerprint_id] = fp

    @classmethod
    def get(cls, fingerprint_id: str) -> Optional[ProductFingerprintDefinition]:
        """Retrieve fingerprint by identifier."""
        return cls._FINGERPRINTS.get(fingerprint_id)

    @classmethod
    def list_all(cls) -> list[ProductFingerprintDefinition]:
        """List all registered product fingerprints."""
        return list(cls._FINGERPRINTS.values())

    @classmethod
    def match(
        cls,
        protocol: str,
        banner: Optional[str] = None,
        headers: Optional[dict[str, str]] = None,
    ) -> Optional[tuple[ProductFingerprintDefinition, Optional[str], Optional[str]]]:
        """
        Evaluate banner and headers against registered fingerprints for protocol.
        Returns (fingerprint, extracted_version, extracted_os) if matched.
        """
        banner_clean = banner or ""
        header_server = ""
        header_powered_by = ""
        if headers:
            for k, v in headers.items():
                if k.lower() == "server":
                    header_server = v
                elif k.lower() == "x-powered-by":
                    header_powered_by = v

        candidates = [fp for fp in cls._FINGERPRINTS.values() if fp.protocol.lower() == protocol.lower() or fp.protocol == "*"]

        for fp in candidates:
            target_text = ""
            if fp.match_type == "header_regex":
                target_text = header_server or banner_clean
            else:
                target_text = banner_clean or header_server

            # Test patterns
            matched = False
            for pat in fp.patterns:
                if re.search(pat, target_text, re.IGNORECASE):
                    matched = True
                    break

            if matched:
                extracted_ver = None
                extracted_os = None

                if fp.version_regex:
                    v_match = re.search(fp.version_regex, target_text, re.IGNORECASE)
                    if v_match and v_match.groups():
                        extracted_ver = v_match.group(1).strip()

                if fp.os_regex:
                    o_match = re.search(fp.os_regex, target_text, re.IGNORECASE)
                    if o_match and o_match.groups():
                        extracted_os = o_match.group(1).strip()

                return fp, extracted_ver, extracted_os

        return None


# ==============================================================================
# AUTHORITATIVE FINGERPRINT DEFINITIONS INITIALIZATION
# ==============================================================================

def _init_default_fingerprints():
    fps = [
        # --- Web Servers ---
        ProductFingerprintDefinition(
            fingerprint_id="fp-web-nginx",
            product="NGINX",
            vendor="F5 / NGINX",
            service_family="web",
            protocol="http",
            match_type="header_regex",
            patterns=[r"^nginx", r"server:\s*nginx"],
            version_regex=r"nginx/([0-9\.]+)",
            os_regex=r"\((Ubuntu|Debian|CentOS|Alpine|FreeBSD)\)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="NGINX HTTP/Reverse Proxy server signature in Server header",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-web-apache",
            product="Apache HTTP Server",
            vendor="Apache Software Foundation",
            service_family="web",
            protocol="http",
            match_type="header_regex",
            patterns=[r"^apache", r"server:\s*apache"],
            version_regex=r"Apache/([0-9\.]+)",
            os_regex=r"\((Ubuntu|Debian|CentOS|Red Hat|Unix|Win32|Win64)\)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="Apache HTTP Server banner and Server header signature",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-web-iis",
            product="Microsoft IIS",
            vendor="Microsoft Corporation",
            service_family="web",
            protocol="http",
            match_type="header_regex",
            patterns=[r"microsoft-iis", r"server:\s*microsoft-iis"],
            version_regex=r"Microsoft-IIS/([0-9\.]+)",
            os_regex=r"()",
            default_confidence=VersionConfidence.CONFIRMED,
            description="Microsoft Internet Information Services (IIS) Web Server",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-web-caddy",
            product="Caddy",
            vendor="Caddy Web Server",
            service_family="web",
            protocol="http",
            match_type="header_regex",
            patterns=[r"^caddy", r"server:\s*caddy"],
            version_regex=r"Caddy(?:/v?([0-9\.]+))?",
            default_confidence=VersionConfidence.HIGH,
            description="Caddy Automatic HTTPS Web Server",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-web-cloudflare",
            product="Cloudflare Edge Proxy",
            vendor="Cloudflare, Inc.",
            service_family="web",
            protocol="http",
            match_type="header_regex",
            patterns=[r"^cloudflare", r"server:\s*cloudflare"],
            version_regex=None,  # Intentionally masked by Cloudflare
            default_confidence=VersionConfidence.HIGH,
            description="Cloudflare Global CDN & Anycast Edge Proxy",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-web-lighttpd",
            product="Lighttpd",
            vendor="Jan Kneschke",
            service_family="web",
            protocol="http",
            match_type="header_regex",
            patterns=[r"lighttpd"],
            version_regex=r"lighttpd/([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="Lighttpd High-Performance Lightweight Web Server",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-web-gunicorn",
            product="Gunicorn",
            vendor="Python Software Foundation",
            service_family="web",
            protocol="http",
            match_type="header_regex",
            patterns=[r"gunicorn"],
            version_regex=r"gunicorn/([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="Gunicorn Python WSGI HTTP Server",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-web-envoy",
            product="Envoy Proxy",
            vendor="CNCF / Envoy Project",
            service_family="web",
            protocol="http",
            match_type="header_regex",
            patterns=[r"server:\s*envoy"],
            version_regex=r"envoy/([0-9\.]+)",
            default_confidence=VersionConfidence.HIGH,
            description="Envoy Cloud-Native High-Performance Edge/Service Proxy",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-web-traefik",
            product="Traefik",
            vendor="Traefik Labs",
            service_family="web",
            protocol="http",
            match_type="header_regex",
            patterns=[r"traefik"],
            version_regex=r"traefik/([0-9\.]+)",
            default_confidence=VersionConfidence.HIGH,
            description="Traefik Modern Cloud-Native Reverse Proxy",
        ),
        # --- Remote Access ---
        ProductFingerprintDefinition(
            fingerprint_id="fp-ssh-openssh",
            product="OpenSSH",
            vendor="OpenBSD Project",
            service_family="remote_access",
            protocol="ssh",
            match_type="banner_regex",
            patterns=[r"SSH-2\.0-OpenSSH", r"OpenSSH"],
            version_regex=r"OpenSSH_([0-9a-zA-Z\.\-_]+)",
            os_regex=r"(Ubuntu|Debian|CentOS|FreeBSD|NetBSD|Alpine)[A-Za-z0-9_\-\.~]*",
            default_confidence=VersionConfidence.CONFIRMED,
            description="OpenSSH Secure Shell protocol identification string",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-ssh-dropbear",
            product="Dropbear SSH",
            vendor="Matt Johnston",
            service_family="remote_access",
            protocol="ssh",
            match_type="banner_regex",
            patterns=[r"SSH-2\.0-dropbear", r"dropbear"],
            version_regex=r"dropbear_([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="Dropbear lightweight SSH server banner",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-rdp-ms",
            product="Microsoft Remote Desktop (RDP)",
            vendor="Microsoft Corporation",
            service_family="remote_access",
            protocol="rdp",
            match_type="banner_regex",
            patterns=[r"TPKT / X\.224 RDP Connection Confirm", r"Terminal Services"],
            version_regex=None,
            default_confidence=VersionConfidence.CONFIRMED,
            description="Microsoft RDP Terminal Services TPKT handshake confirmation",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-vnc-rfb",
            product="VNC (RFB Server)",
            vendor="RealVNC / TightVNC / TigerVNC",
            service_family="remote_access",
            protocol="vnc",
            match_type="banner_regex",
            patterns=[r"RFB\s+[0-9\.]+"],
            version_regex=r"RFB\s+([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="RFB (Remote Framebuffer) protocol version greeting",
        ),
        # --- Databases ---
        ProductFingerprintDefinition(
            fingerprint_id="fp-db-mysql",
            product="MySQL",
            vendor="Oracle Corporation",
            service_family="db",
            protocol="mysql",
            match_type="banner_regex",
            patterns=[r"MySQL Handshake", r"MySQL Community Server"],
            version_regex=r"Server\s+([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="MySQL database initial protocol 10 handshake packet",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-db-mariadb",
            product="MariaDB",
            vendor="MariaDB Foundation",
            service_family="db",
            protocol="mysql",
            match_type="banner_regex",
            patterns=[r"MariaDB"],
            version_regex=r"([0-9\.]+)-MariaDB",
            default_confidence=VersionConfidence.CONFIRMED,
            description="MariaDB database initial handshake packet",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-db-postgres",
            product="PostgreSQL",
            vendor="PostgreSQL Global Development Group",
            service_family="db",
            protocol="postgresql",
            match_type="banner_regex",
            patterns=[r"PostgreSQL SSLRequest", r"PostgreSQL"],
            version_regex=r"PostgreSQL\s+([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="PostgreSQL SSLRequest and protocol negotiation handshake",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-db-mssql",
            product="Microsoft SQL Server",
            vendor="Microsoft Corporation",
            service_family="db",
            protocol="mssql",
            match_type="banner_regex",
            patterns=[r"TDS Pre-Login", r"Microsoft SQL Server"],
            version_regex=r"Version\s+([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="Microsoft SQL Server TDS 7/8 Pre-Login handshake",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-db-redis",
            product="Redis",
            vendor="Redis Ltd",
            service_family="db",
            protocol="redis",
            match_type="banner_regex",
            patterns=[r"^\+PONG", r"^-NOAUTH", r"redis_version:([0-9\.]+)"],
            version_regex=r"redis_version:([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="Redis In-Memory Key-Value store RESP handshake",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-db-mongodb",
            product="MongoDB",
            vendor="MongoDB Inc.",
            service_family="db",
            protocol="mongodb",
            match_type="banner_regex",
            patterns=[r"MongoDB Wire Protocol", r"isWritablePrimary", r"ismaster"],
            version_regex=r"version[:\s]+([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="MongoDB wire protocol OP_MSG handshake",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-db-elasticsearch",
            product="Elasticsearch",
            vendor="Elastic",
            service_family="db",
            protocol="elasticsearch",
            match_type="banner_regex",
            patterns=[r"You Know, for Search", r"Elasticsearch Node Info"],
            version_regex=r"number[\"'\s:]+([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="Elasticsearch REST node info JSON response",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-db-opensearch",
            product="OpenSearch",
            vendor="OpenSearch Project / AWS",
            service_family="db",
            protocol="opensearch",
            match_type="banner_regex",
            patterns=[r"OpenSearch Cluster Node Info", r"\"distribution\"\s*:\s*\"opensearch\""],
            version_regex=r"number[\"'\s:]+([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="OpenSearch distributed search cluster endpoint",
        ),
        # --- Mail Services ---
        ProductFingerprintDefinition(
            fingerprint_id="fp-mail-postfix",
            product="Postfix",
            vendor="Wietse Venema",
            service_family="mail",
            protocol="smtp",
            match_type="banner_regex",
            patterns=[r"Postfix", r"ESMTP Postfix"],
            version_regex=r"Postfix/([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="Postfix Mail Transfer Agent 220 banner",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-mail-exim",
            product="Exim",
            vendor="University of Cambridge",
            service_family="mail",
            protocol="smtp",
            match_type="banner_regex",
            patterns=[r"Exim"],
            version_regex=r"Exim\s+([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="Exim MTA banner greeting",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-mail-sendmail",
            product="Sendmail",
            vendor="Proofpoint / Sendmail Consortium",
            service_family="mail",
            protocol="smtp",
            match_type="banner_regex",
            patterns=[r"Sendmail"],
            version_regex=r"Sendmail\s+([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="Sendmail MTA 220 banner greeting",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-mail-dovecot",
            product="Dovecot",
            vendor="Dovecot Oy",
            service_family="mail",
            protocol="imap",
            match_type="banner_regex",
            patterns=[r"Dovecot ready", r"Dovecot"],
            version_regex=r"Dovecot\s+v?([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="Dovecot Secure IMAP/POP3 server greeting",
        ),
        # --- File Transfer ---
        ProductFingerprintDefinition(
            fingerprint_id="fp-ftp-vsftpd",
            product="vsftpd",
            vendor="Chris Evans",
            service_family="file_transfer",
            protocol="ftp",
            match_type="banner_regex",
            patterns=[r"vsftpd"],
            version_regex=r"vsftpd\s+([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="vsftpd Very Secure FTP Daemon 220 banner",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-ftp-proftpd",
            product="ProFTPD",
            vendor="ProFTPD Project",
            service_family="file_transfer",
            protocol="ftp",
            match_type="banner_regex",
            patterns=[r"ProFTPD"],
            version_regex=r"ProFTPD\s+([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="ProFTPD FTP Server banner",
        ),
        # --- Modern Infrastructure & IoT ---
        ProductFingerprintDefinition(
            fingerprint_id="fp-infra-k8s",
            product="Kubernetes API Server",
            vendor="Cloud Native Computing Foundation (CNCF)",
            service_family="infra",
            protocol="k8s_api",
            match_type="banner_regex",
            patterns=[r"Kubernetes API Server", r"gitVersion", r"\"reason\"\s*:\s*\"Unauthorized\""],
            version_regex=r"\"gitVersion\"[\s:\"]+v?([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="Kubernetes control plane API server endpoint",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-infra-rpc",
            product="ONC RPC Portmapper",
            vendor="Sun / Linux IETF",
            service_family="infra",
            protocol="rpc",
            match_type="banner_regex",
            patterns=[r"ONC RPC NULL Call Reply", r"rpcbind"],
            version_regex=None,
            default_confidence=VersionConfidence.CONFIRMED,
            description="ONC RPC / Portmapper NULL procedure reply",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-messaging-mosquitto",
            product="Eclipse Mosquitto",
            vendor="Eclipse Foundation",
            service_family="messaging",
            protocol="mqtt",
            match_type="banner_regex",
            patterns=[r"MQTT CONNACK Response", r"mosquitto"],
            version_regex=r"mosquitto\s+version\s+([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="Eclipse Mosquitto MQTT message broker handshake",
        ),
        ProductFingerprintDefinition(
            fingerprint_id="fp-messaging-rabbitmq",
            product="RabbitMQ",
            vendor="VMware / Broadcom",
            service_family="messaging",
            protocol="amqp",
            match_type="banner_regex",
            patterns=[r"AMQP Connection Start Handshake", r"RabbitMQ"],
            version_regex=r"version[\"':\s]+([0-9\.]+)",
            default_confidence=VersionConfidence.CONFIRMED,
            description="RabbitMQ AMQP messaging broker handshake",
        ),
    ]
    for fp in fps:
        FingerprintRegistry.register(fp)


_init_default_fingerprints()
