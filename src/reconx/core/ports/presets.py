"""
ReconX Stage 18 — Port Selection Engine & Preset Registry.
Maintains curated, standardized port collections and validation rules.
"""

from __future__ import annotations

from typing import Optional
from reconx.core.ports.models import PortPreset, PortProtocol
from reconx.core.ports.normalizer import PortNormalizer

# Curated port collections
TOP_10_PORTS = [21, 22, 23, 25, 80, 110, 139, 443, 445, 3389]

TOP_50_PORTS = sorted(list(set(
    TOP_10_PORTS + [
        53, 111, 135, 143, 465, 587, 993, 995, 1433, 1521, 1723, 2049,
        3000, 3306, 5000, 5432, 5900, 6379, 8000, 8080, 8443, 8888,
        9000, 9200, 11211, 27017, 21, 22, 69, 79, 88, 113, 119, 137,
        138, 179, 389, 514, 515, 520, 554, 587, 631, 636, 873, 902, 990
    ]
)))[:50]

TOP_100_PORTS = sorted(list(set(
    TOP_50_PORTS + [
        7, 9, 13, 19, 26, 37, 53, 79, 81, 88, 102, 106, 113, 119, 135, 139,
        143, 179, 199, 389, 427, 444, 465, 513, 514, 515, 543, 544, 548, 554,
        587, 631, 646, 873, 990, 993, 995, 1025, 1026, 1027, 1028, 1029, 1110,
        1234, 1433, 1521, 1720, 1723, 1755, 1900, 2000, 2001, 2049, 2121, 2717,
        3000, 3128, 3306, 3389, 3986, 4899, 5000, 5009, 5051, 5060, 5101, 5190,
        5357, 5432, 5631, 5666, 5800, 5900, 6000, 6001, 6379, 6646, 7070, 8000,
        8008, 8009, 8080, 8081, 8443, 8888, 9000, 9090, 9100, 9200, 9999, 10000,
        11211, 27017, 49152, 49153, 49154
    ]
)))[:100]

WEB_PORTS = [80, 443, 8000, 8008, 8080, 8081, 8443, 8888, 3000, 5000, 9000, 9443]
MAIL_PORTS = [25, 110, 143, 465, 587, 993, 995]
DNS_PORTS = [53, 853]
DATABASE_PORTS = [1433, 1521, 3306, 5432, 6379, 9200, 11211, 27017]
ADMIN_PORTS = [21, 22, 23, 3389, 5900, 5901, 5902]
UDP_COMMON_PORTS = [53, 67, 68, 69, 123, 137, 138, 161, 500, 4500, 5060]


class PortPresetRegistry:
    """Authoritative registry for curated port presets."""

    _PRESETS: dict[str, PortPreset] = {
        "web": PortPreset(
            id="web",
            name="Common Web Ports",
            category="web",
            description="Standard and alternative HTTP/HTTPS web application ports",
            ports=WEB_PORTS,
            protocols=[PortProtocol.TCP],
        ),
        "mail": PortPreset(
            id="mail",
            name="Mail Infrastructure Ports",
            category="mail",
            description="Standard SMTP, submission, IMAP, and POP3 ports (plain and encrypted)",
            ports=MAIL_PORTS,
            protocols=[PortProtocol.TCP],
        ),
        "dns": PortPreset(
            id="dns",
            name="DNS Services Ports",
            category="dns",
            description="Standard DNS (53) and DNS-over-TLS (853)",
            ports=DNS_PORTS,
            protocols=[PortProtocol.TCP, PortProtocol.UDP],
        ),
        "database": PortPreset(
            id="database",
            name="Common Databases",
            category="database",
            description="Popular relational, NoSQL, in-memory, and cache databases (MySQL, Postgres, Mongo, Redis, MSSQL)",
            ports=DATABASE_PORTS,
            protocols=[PortProtocol.TCP],
        ),
        "admin": PortPreset(
            id="admin",
            name="Remote Administration",
            category="admin",
            description="SSH, Telnet, RDP, VNC, and FTP remote access management ports",
            ports=ADMIN_PORTS,
            protocols=[PortProtocol.TCP],
        ),
        "top_10": PortPreset(
            id="top_10",
            name="Top 10 TCP Ports",
            category="fast",
            description="Ten most frequently open internet ports",
            ports=TOP_10_PORTS,
            protocols=[PortProtocol.TCP],
        ),
        "top_50": PortPreset(
            id="top_50",
            name="Top 50 TCP Ports",
            category="fast",
            description="Top 50 most common ports for rapid perimeter assessment",
            ports=TOP_50_PORTS,
            protocols=[PortProtocol.TCP],
        ),
        "top_100": PortPreset(
            id="top_100",
            name="Top 100 TCP Ports",
            category="standard",
            description="Top 100 ports representing standard network infrastructure",
            ports=TOP_100_PORTS,
            protocols=[PortProtocol.TCP],
        ),
        "udp_common": PortPreset(
            id="udp_common",
            name="Common UDP Services",
            category="udp",
            description="Essential UDP services (DNS, NTP, SNMP, DHCP, TFTP, IKE, SIP)",
            ports=UDP_COMMON_PORTS,
            protocols=[PortProtocol.UDP],
        ),
        "full_tcp": PortPreset(
            id="full_tcp",
            name="Full TCP Range (1-65535)",
            category="exhaustive",
            description="Comprehensive all-port TCP scan. High resource and packet volume cost.",
            ports=list(range(1, 65536)),
            protocols=[PortProtocol.TCP],
        ),
    }

    @classmethod
    def get(cls, preset_id: str) -> Optional[PortPreset]:
        """Retrieve a preset by identifier (case-insensitive)."""
        clean_id = (preset_id or "").strip().lower()
        return cls._PRESETS.get(clean_id)

    @classmethod
    def list_presets(cls) -> list[PortPreset]:
        """Return all registered presets sorted by category."""
        return list(cls._PRESETS.values())

    @classmethod
    def resolve_ports(cls, input_spec: str) -> list[int]:
        """
        Resolve an input specification which may be a preset name (e.g. 'web', 'top_10')
        or a comma-separated range/list of ports (e.g. '80,443,8000-8010').
        """
        clean = (input_spec or "").strip()
        if not clean:
            # Default to top_100
            return cls._PRESETS["top_100"].ports

        clean_lower = clean.lower()
        if clean_lower in cls._PRESETS:
            return cls._PRESETS[clean_lower].ports

        # Otherwise parse as numeric list / range
        return PortNormalizer.parse_ports(clean)


# Global singleton
port_preset_registry = PortPresetRegistry()
