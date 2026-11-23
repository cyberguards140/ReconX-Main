"""
ReconX Stage 14 — Network Intelligence (IP, ASN, CIDR & Ownership) Unit & Integration Tests.
Covers IPv4/IPv6 normalization, RFC scope categorization, reverse PTR formulation,
CIDR calculations and prefix matching, ASN intelligence and Cymru DNS resolution,
RDAP RIR lookups, provider attribution, geolocation enrichment, graph relationships,
historical network drift detection, CLI commands, and REST API endpoints.
"""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from typer.testing import CliRunner
from fastapi.testclient import TestClient

from reconx.core.network.models import (
    ASNInfo,
    CIDRInfo,
    IPGeolocationInfo,
    IPNetworkDossier,
    IPScopeCategory,
    IPVersion,
    NetworkChangeRecord,
    NetworkProviderInfo,
    NetworkProviderType,
    NetworkQueryConfig,
    NormalizedIPAddress,
    RDAPNetworkInfo,
    RDAPStatus,
    RouteStatus,
    RoutingIntelligence,
)
from reconx.core.network.normalizer import IPNormalizer
from reconx.core.network.cidr import CIDRService
from reconx.core.network.asn import ASNIntelligenceService
from reconx.core.network.rdap import RDAPClient
from reconx.core.network.routing import RoutingIntelligenceCollector
from reconx.core.network.provider import NetworkOrganizationResolver
from reconx.core.network.geo import IPGeolocationService
from reconx.core.network.relationships import NetworkRelationshipAnalyzer
from reconx.core.network.history import NetworkHistoryManager
from reconx.core.network.service import NetworkIntelligenceService, network_service
from reconx.cli.main import app as cli_app
from reconx.api.main import app as api_app

runner = CliRunner()
client = TestClient(api_app)


# ---------------------------------------------------------------------------
# 1. IP Address Normalization & Formatting
# ---------------------------------------------------------------------------

def test_ip_normalizer_ipv4_and_ipv6_formatting() -> None:
    norm = IPNormalizer()

    # Standard IPv4
    res_v4 = norm.normalize("192.0.2.1")
    assert res_v4.is_valid is True
    assert res_v4.version == IPVersion.IPV4
    assert res_v4.canonical_ip == "192.0.2.1"
    assert res_v4.integer_value == 3221225985
    assert res_v4.reverse_ptr == "1.2.0.192.in-addr.arpa"
    assert res_v4.scope_category == IPScopeCategory.DOCUMENTATION

    # Stripping whitespace and bracket notation for IPv6
    res_v6 = norm.normalize("  [2001:0db8:0000:0000:0000:0000:0000:0001]  ")
    assert res_v6.is_valid is True
    assert res_v6.version == IPVersion.IPV6
    # RFC 5952 canonical compressed format
    assert res_v6.canonical_ip == "2001:db8::1"
    assert res_v6.expanded == "2001:0db8:0000:0000:0000:0000:0000:0001"
    assert res_v6.reverse_ptr is not None
    assert res_v6.reverse_ptr.endswith(".ip6.arpa")
    assert res_v6.scope_category == IPScopeCategory.DOCUMENTATION


def test_ip_normalizer_rfc_scopes() -> None:
    norm = IPNormalizer()

    # Loopback
    assert norm.normalize("127.0.0.1").scope_category == IPScopeCategory.LOOPBACK
    assert norm.normalize("::1").scope_category == IPScopeCategory.LOOPBACK

    # Private
    assert norm.normalize("10.0.0.1").scope_category == IPScopeCategory.PRIVATE
    assert norm.normalize("172.16.5.4").scope_category == IPScopeCategory.PRIVATE
    assert norm.normalize("192.168.1.1").scope_category == IPScopeCategory.PRIVATE
    assert norm.normalize("fd00::1").scope_category == IPScopeCategory.PRIVATE

    # Shared CGNAT (RFC 6598 - 100.64.0.0/10)
    assert norm.normalize("100.64.1.1").scope_category == IPScopeCategory.SHARED_CGNAT
    assert norm.normalize("100.127.255.254").scope_category == IPScopeCategory.SHARED_CGNAT

    # Link Local
    assert norm.normalize("169.254.1.1").scope_category == IPScopeCategory.LINK_LOCAL
    assert norm.normalize("fe80::1").scope_category == IPScopeCategory.LINK_LOCAL

    # Multicast
    assert norm.normalize("224.0.0.1").scope_category == IPScopeCategory.MULTICAST
    assert norm.normalize("ff02::1").scope_category == IPScopeCategory.MULTICAST

    # Public
    assert norm.normalize("1.1.1.1").scope_category == IPScopeCategory.PUBLIC
    assert norm.normalize("8.8.8.8").scope_category == IPScopeCategory.PUBLIC
    assert norm.normalize("2606:4700:4700::1111").scope_category == IPScopeCategory.PUBLIC


def test_ip_normalizer_invalid_inputs() -> None:
    norm = IPNormalizer()

    res_empty = norm.normalize("")
    assert res_empty.is_valid is False
    assert res_empty.validation_error is not None

    res_bad = norm.normalize("999.999.999.999")
    assert res_bad.is_valid is False
    assert "Invalid IP address" in (res_bad.validation_error or "")

    res_alpha = norm.normalize("not_an_ip")
    assert res_alpha.is_valid is False


# ---------------------------------------------------------------------------
# 2. CIDR Prefix Calculations & Memory Safety
# ---------------------------------------------------------------------------

def test_cidr_service_parsing_and_capacity() -> None:
    cidr_svc = CIDRService()

    # IPv4 /24
    c24 = cidr_svc.parse_cidr("192.0.2.0/24")
    assert c24 is not None
    assert c24.network_address == "192.0.2.0"
    assert c24.broadcast_address == "192.0.2.255"
    assert c24.netmask == "255.255.255.0"
    assert c24.prefix_length == 24
    assert c24.total_addresses == 256
    assert c24.usable_addresses == 254

    # Point-to-point /31
    c31 = cidr_svc.parse_cidr("198.51.100.0/31")
    assert c31 is not None
    assert c31.usable_addresses == 2

    # Host route /32
    c32 = cidr_svc.parse_cidr("203.0.113.5/32")
    assert c32 is not None
    assert c32.usable_addresses == 1

    # Large /16 calculation: must calculate host count without expanding memory
    c16 = cidr_svc.parse_cidr("10.0.0.0/16")
    assert c16 is not None
    assert c16.total_addresses == 65536
    assert c16.usable_addresses == 65534

    # IPv6 /64: huge integer capacity
    c64 = cidr_svc.parse_cidr("2001:db8::/64")
    assert c64 is not None
    assert c64.total_addresses == 18446744073709551616
    assert c64.usable_addresses == 18446744073709551616


def test_cidr_service_containment_and_longest_prefix() -> None:
    cidr_svc = CIDRService()

    assert cidr_svc.contains_ip("192.168.0.0/16", "192.168.1.50") is True
    assert cidr_svc.contains_ip("192.168.0.0/24", "192.168.1.50") is False

    assert cidr_svc.contains_network("10.0.0.0/8", "10.1.0.0/16") is True
    assert cidr_svc.contains_network("10.1.0.0/16", "10.0.0.0/8") is False

    # Longest prefix match
    prefixes = ["10.0.0.0/8", "10.1.0.0/16", "10.1.2.0/24"]
    match = cidr_svc.find_longest_prefix("10.1.2.45", prefixes)
    assert match == "10.1.2.0/24"

    match_broader = cidr_svc.find_longest_prefix("10.1.99.1", prefixes)
    assert match_broader == "10.1.0.0/16"


def test_cidr_service_overlap_and_summarization() -> None:
    cidr_svc = CIDRService()

    assert cidr_svc.overlaps("192.0.2.0/24", "192.0.2.128/25") is True
    assert cidr_svc.overlaps("192.0.2.0/25", "192.0.2.128/25") is False

    # Summarize / collapse adjacent prefixes
    summarized = cidr_svc.summarize_networks(["192.0.2.0/25", "192.0.2.128/25"])
    assert summarized == ["192.0.2.0/24"]


# ---------------------------------------------------------------------------
# 3. ASN Intelligence & Multi-Source Mapping
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_asn_curated_lookup_and_reserved_handling() -> None:
    asn_svc = ASNIntelligenceService()

    # Cloudflare AS13335
    info = await asn_svc.lookup_asn_details(13335)
    assert info is not None
    assert info.asn == 13335
    assert "CLOUDFLARE" in info.as_name.upper()
    assert info.registry == "ARIN"

    # Google AS15169
    g_info = await asn_svc.lookup_asn_details(15169)
    assert g_info is not None
    assert g_info.asn == 15169
    assert "GOOGLE" in g_info.as_name.upper()

    # Private ASN range (RFC 6996: 64512-65534)
    priv_info = await asn_svc.lookup_asn_details(64512)
    assert priv_info is not None
    assert "AS64512" in priv_info.as_name


@pytest.mark.asyncio
async def test_asn_cymru_dns_txt_lookup_mocked() -> None:
    asn_svc = ASNIntelligenceService()

    with patch("dns.asyncresolver.Resolver.resolve", AsyncMock(return_value=["13335 | 1.1.1.0/24 | US | arin | 2010-07-14"])):
        asn_res = await asn_svc.lookup_ip_asn("1.1.1.1")
        assert asn_res is not None
        assert asn_res.asn == 13335
        assert asn_res.announced_prefixes == ["1.1.1.0/24"]
        assert asn_res.country == "US"
        assert asn_res.registry == "arin"


# ---------------------------------------------------------------------------
# 4. RDAP Client & RIR Fallbacks
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_rdap_client_private_and_fallback_handling() -> None:
    rdap = RDAPClient()

    # Private IP check: should return None immediately (skip external RIR)
    priv_rdap = await rdap.lookup_ip_rdap("10.0.0.1")
    assert priv_rdap is None

    # Mocking external RIR query for public IP
    mock_json = {
        "handle": "NET-1-1-1-0-1",
        "startAddress": "1.1.1.0",
        "endAddress": "1.1.1.255",
        "ipVersion": "v4",
        "name": "CLOUDFLARENET",
        "type": "DIRECT ALLOCATION",
        "country": "US",
        "entities": [
            {
                "handle": "C-1234",
                "roles": ["registrant"],
                "vcardArray": ["vcard", [["fn", {}, "text", "Cloudflare, Inc."]]],
            },
            {
                "handle": "ABUSE-1",
                "roles": ["abuse"],
                "vcardArray": ["vcard", [["email", {}, "text", "abuse@cloudflare.com"]]],
            },
        ],
        "events": [
            {"eventAction": "registration", "eventDate": "2010-07-14T00:00:00Z"}
        ],
    }

    mock_resp = AsyncMock()
    mock_resp.status_code = 200
    mock_resp.json = MagicMock(return_value=mock_json)

    with patch("httpx.AsyncClient.get", AsyncMock(return_value=mock_resp)):
        pub_rdap = await rdap.lookup_ip_rdap("1.1.1.1")
        assert pub_rdap is not None
        assert pub_rdap.handle == "NET-1-1-1-0-1"
        assert pub_rdap.org_name == "Cloudflare, Inc."
        assert pub_rdap.abuse_contacts == ["abuse@cloudflare.com"]


# ---------------------------------------------------------------------------
# 5. Routing Intelligence & Provider Attribution
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_routing_intelligence_collector() -> None:
    collector = RoutingIntelligenceCollector()

    route = await collector.get_routing_intel("1.1.1.1", origin_asn=13335)
    assert route.route_status == RouteStatus.ANNOUNCED
    assert route.prefix == "1.1.1.1/24"
    assert route.origin_asn == 13335


def test_network_organization_resolver_cloud_and_cdn() -> None:
    resolver = NetworkOrganizationResolver()

    # Cloudflare attribution
    cf_prov = resolver.resolve_provider(
        asn_info=ASNInfo(asn=13335, as_name="CLOUDFLARENET", org_name="Cloudflare, Inc.")
    )
    assert cf_prov.provider_type == NetworkProviderType.CDN_PROVIDER
    assert cf_prov.cloud_platform == "Cloudflare"

    # AWS attribution
    aws_prov = resolver.resolve_provider(
        asn_info=ASNInfo(asn=16509, as_name="AMAZON-02", org_name="Amazon.com, Inc.")
    )
    assert aws_prov.provider_type == NetworkProviderType.CLOUD_PROVIDER
    assert aws_prov.cloud_platform == "AWS"


# ---------------------------------------------------------------------------
# 6. Geolocation & Relationships
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_ip_geolocation_service_and_disclaimer() -> None:
    geo_svc = IPGeolocationService()

    # Private IP geolocation returns None
    priv_geo = await geo_svc.get_geolocation("192.168.1.1")
    assert priv_geo is None

    # Public IP with sample location
    pub_geo = await geo_svc.get_geolocation("1.1.1.1")
    assert pub_geo is not None
    assert pub_geo.country_code == "US"
    assert "does not establish physical server location" in pub_geo.disclaimer


def test_network_relationship_analyzer() -> None:
    analyzer = NetworkRelationshipAnalyzer()

    norm = IPNormalizer().normalize("1.1.1.1")
    asn_info = ASNInfo(asn=13335, as_name="CLOUDFLARENET", org_name="Cloudflare, Inc.", registry="ARIN")
    cidr_info = CIDRInfo(
        cidr="1.1.1.0/24",
        version=IPVersion.IPV4,
        network_address="1.1.1.0",
        broadcast_address="1.1.1.255",
        prefix_length=24,
        netmask="255.255.255.0",
        total_addresses=256,
        usable_addresses=254,
        is_private=False,
    )

    rels = analyzer.extract_relationships(
        ip_info=norm,
        asn_info=asn_info,
        cidr_info=cidr_info,
        associated_domains=["cloudflare.com", "one.one.one.one"],
    )
    assert len(rels) >= 4

    rel_types = [r["type"] for r in rels]
    assert "RESOLVES_TO" in rel_types
    assert "PART_OF_CIDR" in rel_types
    assert "PART_OF_ASN" in rel_types
    assert "BELONGS_TO_ORG" in rel_types


# ---------------------------------------------------------------------------
# 7. Historical Drift & Service Integration
# ---------------------------------------------------------------------------

def test_network_history_drift_detection() -> None:
    history = NetworkHistoryManager()

    asn_old = ASNInfo(asn=64500, as_name="OLD-NET", org_name="OldOrg")
    cidr_old = CIDRInfo(
        cidr="203.0.113.0/24",
        version=IPVersion.IPV4,
        network_address="203.0.113.0",
        netmask="255.255.255.0",
        prefix_length=24,
        total_addresses=256,
        usable_addresses=254,
    )
    history.record_snapshot(ip="203.0.113.10", asn_info=asn_old, cidr_info=cidr_old)

    asn_new = ASNInfo(asn=64501, as_name="NEW-NET", org_name="NewOrg")
    cidr_new = CIDRInfo(
        cidr="203.0.113.0/25",
        version=IPVersion.IPV4,
        network_address="203.0.113.0",
        netmask="255.255.255.128",
        prefix_length=25,
        total_addresses=128,
        usable_addresses=126,
    )
    changes = history.record_snapshot(ip="203.0.113.10", asn_info=asn_new, cidr_info=cidr_new)

    assert len(changes) == 3
    change_types = [c.change_type for c in changes]
    assert "ASN_CHANGED" in change_types
    assert "CIDR_CHANGED" in change_types
    assert "ORG_CHANGED" in change_types


@pytest.mark.asyncio
async def test_network_service_inspect_ip_and_bulk() -> None:
    # Single IP inspect
    dossier = await network_service.inspect_ip("1.1.1.1", config=NetworkQueryConfig(enable_rdap=False, enable_geo=False))
    assert dossier.ip_info.canonical_ip == "1.1.1.1"
    assert dossier.asn_info is not None
    assert dossier.asn_info.asn == 13335
    assert dossier.provider_info.provider_type == NetworkProviderType.CDN_PROVIDER

    # Bulk inspect
    ips = ["1.1.1.1", "8.8.8.8", "127.0.0.1"]
    dossiers = await network_service.bulk_inspect_ips(ips, config=NetworkQueryConfig(enable_rdap=False, enable_geo=False), concurrency=2)
    assert len(dossiers) == 3
    canonicals = [d.ip_info.canonical_ip for d in dossiers]
    assert "1.1.1.1" in canonicals
    assert "8.8.8.8" in canonicals
    assert "127.0.0.1" in canonicals


# ---------------------------------------------------------------------------
# 8. CLI Command Tests
# ---------------------------------------------------------------------------

def test_cli_network_inspect() -> None:
    result = runner.invoke(cli_app, ["network", "inspect", "1.1.1.1", "--no-rdap"])
    assert result.exit_code == 0
    assert "1.1.1.1" in result.output
    assert "13335" in result.output


def test_cli_network_asn() -> None:
    result = runner.invoke(cli_app, ["network", "asn", "15169"])
    assert result.exit_code == 0
    assert "15169" in result.output
    assert "GOOGLE" in result.output.upper()


def test_cli_network_cidr() -> None:
    result = runner.invoke(cli_app, ["network", "cidr", "192.0.2.0/24"])
    assert result.exit_code == 0
    assert "192.0.2.0" in result.output
    assert "255.255.255.0" in result.output
    assert "254" in result.output


def test_cli_network_rdap_private() -> None:
    result = runner.invoke(cli_app, ["network", "rdap", "10.0.0.1"])
    assert result.exit_code == 1
    assert "invalid/private" in result.output.lower() or "failed" in result.output.lower()

    # Public IP works
    result_pub = runner.invoke(cli_app, ["network", "rdap", "1.1.1.1"])
    assert result_pub.exit_code == 0


# ---------------------------------------------------------------------------
# 9. REST API Route Tests
# ---------------------------------------------------------------------------

def test_api_network_inspect_ip() -> None:
    resp = client.get("/api/v1/network/ip/1.1.1.1?enable_rdap=false&enable_geo=false")
    assert resp.status_code == 200
    data = resp.json()
    assert data["ip_info"]["canonical_ip"] == "1.1.1.1"
    assert data["asn_info"]["asn"] == 13335
    assert "Cloudflare" in data["provider_info"]["provider_name"]


def test_api_network_inspect_asn() -> None:
    resp = client.get("/api/v1/network/asn/15169")
    assert resp.status_code == 200
    data = resp.json()
    assert data["asn"] == 15169
    assert "GOOGLE" in data["as_name"].upper()


def test_api_network_inspect_cidr() -> None:
    resp = client.get("/api/v1/network/cidr/192.0.2.0/24")
    assert resp.status_code == 200
    data = resp.json()
    assert data["cidr"] == "192.0.2.0/24"
    assert data["usable_addresses"] == 254


def test_api_network_bulk() -> None:
    payload = {
        "ips": ["1.1.1.1", "8.8.8.8"],
        "concurrency": 5,
        "enable_rdap": False,
        "enable_geo": False,
    }
    resp = client.post("/api/v1/network/bulk", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
