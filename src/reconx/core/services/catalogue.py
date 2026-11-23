"""
ReconX Stage 19 — Authoritative Protocol Recognition Catalogue.
Maintains protocol metadata, default ports, transport types, safety classifications,
and recognition objectives for all 32 required network protocols.
"""

from __future__ import annotations

from typing import Optional
from reconx.core.services.models import ProtocolEntry

# Authoritative Catalogue of 32 Network Protocols
PROTOCOL_CATALOGUE: dict[str, ProtocolEntry] = {
    # 1. Web Protocols
    "http": ProtocolEntry(
        id="http",
        name="Hypertext Transfer Protocol (HTTP)",
        category="web",
        default_ports=[80, 8080, 8000, 8008, 8888, 3000, 5000, 9000],
        transport="tcp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="HTTP response parsing, Server header extraction, status line identification",
    ),
    "https": ProtocolEntry(
        id="https",
        name="HTTP over TLS (HTTPS)",
        category="web",
        default_ports=[443, 8443, 9443],
        transport="tcp",
        tls_required=True,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="Encapsulated HTTP over TLS, ALPN protocol negotiation (h2, http/1.1), peer certificate association",
    ),

    # 2. Remote Access & Administration
    "ssh": ProtocolEntry(
        id="ssh",
        name="Secure Shell (SSH)",
        category="remote_access",
        default_ports=[22, 2222],
        transport="tcp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="SSH-2.0 protocol identification string grab and key exchange negotiation metadata",
    ),
    "telnet": ProtocolEntry(
        id="telnet",
        name="Telnet Protocol",
        category="remote_access",
        default_ports=[23],
        transport="tcp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="Interpret As Command (IAC) negotiation bytes greeting (RFC 854)",
    ),
    "rdp": ProtocolEntry(
        id="rdp",
        name="Remote Desktop Protocol (RDP)",
        category="remote_access",
        default_ports=[3389],
        transport="tcp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="TPKT (RFC 1006) and X.224 Connection Request protocol negotiation",
    ),
    "vnc": ProtocolEntry(
        id="vnc",
        name="Virtual Network Computing (RFB)",
        category="remote_access",
        default_ports=[5900, 5901, 5902],
        transport="tcp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="Remote Framebuffer (RFB 003.008) protocol version greeting verification",
    ),

    # 3. File Transfer
    "ftp": ProtocolEntry(
        id="ftp",
        name="File Transfer Protocol (FTP)",
        category="file_transfer",
        default_ports=[21],
        transport="tcp",
        tls_required=False,
        starttls_supported=True,
        is_safe=True,
        requires_auth_for_meta=False,
        description="220 service greeting, AUTH TLS feature negotiation (RFC 4217)",
    ),
    "ftps": ProtocolEntry(
        id="ftps",
        name="FTP over Implicit TLS (FTPS)",
        category="file_transfer",
        default_ports=[990],
        transport="tcp",
        tls_required=True,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="Implicit TLS tunnel followed by FTP 220 banner handshake",
    ),

    # 4. Mail Infrastructure
    "smtp": ProtocolEntry(
        id="smtp",
        name="Simple Mail Transfer Protocol (SMTP)",
        category="mail",
        default_ports=[25],
        transport="tcp",
        tls_required=False,
        starttls_supported=True,
        is_safe=True,
        requires_auth_for_meta=False,
        description="220 ESMTP greeting banner and EHLO capability listing with STARTTLS detection",
    ),
    "smtps": ProtocolEntry(
        id="smtps",
        name="SMTP over Implicit TLS (SMTPS)",
        category="mail",
        default_ports=[465],
        transport="tcp",
        tls_required=True,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="Implicit TLS handshake followed by ESMTP 220 banner greeting",
    ),
    "submission": ProtocolEntry(
        id="submission",
        name="Mail Message Submission (Submission)",
        category="mail",
        default_ports=[587],
        transport="tcp",
        tls_required=False,
        starttls_supported=True,
        is_safe=True,
        requires_auth_for_meta=False,
        description="RFC 6409 message submission port greeting with mandatory STARTTLS capability",
    ),
    "imap": ProtocolEntry(
        id="imap",
        name="Internet Message Access Protocol (IMAP)",
        category="mail",
        default_ports=[143, 993],
        transport="tcp",
        tls_required=False,
        starttls_supported=True,
        is_safe=True,
        requires_auth_for_meta=False,
        description="IMAP4rev1 * OK service greeting, CAPABILITY check, and STARTTLS support",
    ),
    "pop3": ProtocolEntry(
        id="pop3",
        name="Post Office Protocol version 3 (POP3)",
        category="mail",
        default_ports=[110, 995],
        transport="tcp",
        tls_required=False,
        starttls_supported=True,
        is_safe=True,
        requires_auth_for_meta=False,
        description="POP3 +OK server greeting, STLS command negotiation",
    ),

    # 5. Name Services
    "dns": ProtocolEntry(
        id="dns",
        name="Domain Name System (DNS)",
        category="dns",
        default_ports=[53],
        transport="udp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="Standard RFC 1035 transaction ID query and response header parsing over UDP/TCP",
    ),
    "dot": ProtocolEntry(
        id="dot",
        name="DNS over TLS (DoT)",
        category="dns",
        default_ports=[853],
        transport="tcp",
        tls_required=True,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="RFC 7858 two-byte length prefixed DNS query inside TLS session",
    ),
    "doh": ProtocolEntry(
        id="doh",
        name="DNS over HTTPS (DoH)",
        category="dns",
        default_ports=[443],
        transport="tcp",
        tls_required=True,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="RFC 8484 DNS queries over HTTPS application/dns-message endpoint",
    ),

    # 6. Windows & Directory Infrastructure
    "smb": ProtocolEntry(
        id="smb",
        name="Server Message Block (SMB)",
        category="infra",
        default_ports=[445, 139],
        transport="tcp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="NetBIOS session request and SMBv2/SMBv3 NEGOTIATE PROTOCOL request without authentication",
    ),
    "ldap": ProtocolEntry(
        id="ldap",
        name="Lightweight Directory Access Protocol (LDAP)",
        category="infra",
        default_ports=[389],
        transport="tcp",
        tls_required=False,
        starttls_supported=True,
        is_safe=True,
        requires_auth_for_meta=False,
        description="RFC 4511 root DSE search request / bind response parsing",
    ),
    "ldaps": ProtocolEntry(
        id="ldaps",
        name="LDAP over TLS (LDAPS)",
        category="infra",
        default_ports=[636],
        transport="tcp",
        tls_required=True,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="TLS tunnel encapsulation followed by ASN.1 BER LDAP greeting",
    ),

    # 7. Database Engines
    "mysql": ProtocolEntry(
        id="mysql",
        name="MySQL Database Protocol",
        category="db",
        default_ports=[3306],
        transport="tcp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="Initial Handshake Packet (Protocol Version 10, server version string, auth plugin hint)",
    ),
    "postgresql": ProtocolEntry(
        id="postgresql",
        name="PostgreSQL Protocol",
        category="db",
        default_ports=[5432],
        transport="tcp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="PostgreSQL SSLRequest probe (80877103) receiving 'S' (SSL ok) or 'N' (SSL denied)",
    ),
    "mssql": ProtocolEntry(
        id="mssql",
        name="Microsoft SQL Server (TDS)",
        category="db",
        default_ports=[1433],
        transport="tcp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="Tabular Data Stream (TDS 7.x/8.0) Pre-Login message negotiation packet",
    ),
    "redis": ProtocolEntry(
        id="redis",
        name="Redis In-Memory Data Store (RESP)",
        category="db",
        default_ports=[6379],
        transport="tcp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="REdis Serialization Protocol (RESP) PING probe yielding +PONG or -NOAUTH Authentication required",
    ),
    "mongodb": ProtocolEntry(
        id="mongodb",
        name="MongoDB Wire Protocol",
        category="db",
        default_ports=[27017],
        transport="tcp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="OP_MSG / isMaster hello BSON handshake message parsing",
    ),
    "elasticsearch": ProtocolEntry(
        id="elasticsearch",
        name="Elasticsearch REST Engine",
        category="db",
        default_ports=[9200],
        transport="tcp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="HTTP GET / probe verifying tagline 'You Know, for Search' or cluster_name metadata",
    ),
    "opensearch": ProtocolEntry(
        id="opensearch",
        name="OpenSearch REST Engine",
        category="db",
        default_ports=[9200],
        transport="tcp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="HTTP GET / probe verifying distribution: 'opensearch' metadata",
    ),

    # 8. Modern Infrastructure & Orchestration
    "k8s_api": ProtocolEntry(
        id="k8s_api",
        name="Kubernetes API Server",
        category="infra",
        default_ports=[6443],
        transport="tcp",
        tls_required=True,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="TLS-encapsulated HTTPS endpoint returning Kubernetes API version or /livez probe response",
    ),
    "rpc": ProtocolEntry(
        id="rpc",
        name="Open Network Computing Remote Procedure Call (ONC RPC / Portmapper)",
        category="infra",
        default_ports=[111],
        transport="tcp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="RPC Portmapper program 100000 v2/v3 GETPORT or DUMP call without modification",
    ),

    # 9. IoT & Messaging
    "mqtt": ProtocolEntry(
        id="mqtt",
        name="Message Queuing Telemetry Transport (MQTT)",
        category="messaging",
        default_ports=[1883, 8883],
        transport="tcp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="MQTT 3.1.1/5.0 CONNECT control packet (0x10) receiving CONNACK (0x20)",
    ),
    "amqp": ProtocolEntry(
        id="amqp",
        name="Advanced Message Queuing Protocol (AMQP)",
        category="messaging",
        default_ports=[5672, 5671],
        transport="tcp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="AMQP protocol header handshake (AMQP\x00\x00\x09\x01) validation",
    ),

    # 10. Telecom & Network Management
    "sip": ProtocolEntry(
        id="sip",
        name="Session Initiation Protocol (SIP)",
        category="telecom",
        default_ports=[5060, 5061],
        transport="udp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=False,
        description="SIP OPTIONS probe request receiving 200 OK or 401 Unauthorized SIP response",
    ),
    "snmp": ProtocolEntry(
        id="snmp",
        name="Simple Network Management Protocol (SNMP)",
        category="network_mgmt",
        default_ports=[161],
        transport="udp",
        tls_required=False,
        starttls_supported=False,
        is_safe=True,
        requires_auth_for_meta=True,
        description="SNMPv2c GetRequest for sysDescr (1.3.6.1.2.1.1.1.0) with default public community (Opt-in only)",
    ),
}


class ProtocolCatalogueRegistry:
    """Authoritative registry querying the 32-protocol recognition catalogue."""

    @classmethod
    def get(cls, proto_id: str) -> Optional[ProtocolEntry]:
        """Lookup protocol entry by ID (case-insensitive)."""
        return PROTOCOL_CATALOGUE.get((proto_id or "").strip().lower())

    @classmethod
    def list_all(cls) -> list[ProtocolEntry]:
        """Return all catalogued protocol specifications."""
        return list(PROTOCOL_CATALOGUE.values())

    @classmethod
    def get_by_port(cls, port: int, transport: str = "tcp") -> list[ProtocolEntry]:
        """Find candidate protocols associated with a default port."""
        candidates = []
        for p in PROTOCOL_CATALOGUE.values():
            if port in p.default_ports and p.transport == transport:
                candidates.append(p)
        return candidates


# Global singleton
protocol_catalogue_registry = ProtocolCatalogueRegistry()
