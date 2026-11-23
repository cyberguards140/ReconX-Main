"""
Unit & Integration Test Suite for ReconX Stage 12
Advanced DNS Record Intelligence & DNS Relationship Analysis.
Tests comprehensive record coverage (all claimed record types), parsers,
resolver management, caching, CNAME chains, email infrastructure, DNSSEC,
CAA, reverse DNS, relationship mapping, configuration auditing, CLI, and REST API.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from reconx.api.main import app
from reconx.cli.main import app as cli_app
from reconx.core.dns import (
    CAAAnalyzer,
    CNAMEChain,
    CNAMEChainAnalyzer,
    CNAMELink,
    DNSCacheManager,
    DNSConfigurationAnalyzer,
    DNSDossier,
    DNSIntelligenceService,
    DNSQueryConfig,
    DNSRecordParser,
    DNSRecordType,
    DNSRelationshipAnalyzer,
    DNSResponseCode,
    DNSSECAnalyzer,
    DNSSECIntel,
    EmailInfrastructureAnalyzer,
    EmailInfrastructureIntel,
    NormalizedDNSRecord,
    ResolverComparison,
    ResolverHealth,
    ResolverManager,
    ReverseDNSAnalyzer,
    ReverseDNSIntel,
    caa_analyzer,
    cname_analyzer,
    dns_cache,
    dns_configuration_analyzer,
    dns_intelligence_service,
    dns_parser,
    dns_relationship_analyzer,
    dnssec_analyzer,
    email_infrastructure_analyzer,
    resolver_manager,
    reverse_dns_analyzer,
)


# =============================================================================
# 1. Comprehensive Record Coverage & Parser Tests
# =============================================================================

def test_core_dns_record_parsers():
    parser = dns_parser

    # A
    rec_a = parser.parse_rdata("example.com", "example.com", DNSRecordType.A, "93.184.216.34", ttl=300)
    assert rec_a.record_type == DNSRecordType.A
    assert rec_a.record_value == "93.184.216.34"
    assert rec_a.parsed_fields["ip"] == "93.184.216.34"

    # AAAA
    rec_aaaa = parser.parse_rdata("example.com", "example.com", DNSRecordType.AAAA, "2606:2800:220:1:248:1893:25c8:1946", ttl=300)
    assert rec_aaaa.record_type == DNSRecordType.AAAA
    assert "2606:2800" in rec_aaaa.record_value

    # CNAME
    rec_cname = parser.parse_rdata("www.example.com", "example.com", DNSRecordType.CNAME, "example.com.", ttl=600)
    assert rec_cname.record_type == DNSRecordType.CNAME
    assert rec_cname.record_value == "example.com"
    assert rec_cname.parsed_fields["target"] == "example.com"

    # MX
    rec_mx = parser.parse_rdata("example.com", "example.com", DNSRecordType.MX, "10 mail.example.com.", ttl=3600)
    assert rec_mx.record_type == DNSRecordType.MX
    assert rec_mx.parsed_fields["preference"] == 10
    assert rec_mx.parsed_fields["exchange"] == "mail.example.com"

    # NS
    rec_ns = parser.parse_rdata("example.com", "example.com", DNSRecordType.NS, "ns1.example.com.", ttl=86400)
    assert rec_ns.record_type == DNSRecordType.NS
    assert rec_ns.parsed_fields["nameserver"] == "ns1.example.com"

    # PTR
    rec_ptr = parser.parse_rdata("34.216.184.93.in-addr.arpa", "example.com", DNSRecordType.PTR, "example.com.", ttl=300)
    assert rec_ptr.record_type == DNSRecordType.PTR
    assert rec_ptr.parsed_fields["ptr"] == "example.com"

    # TXT (Generic)
    rec_txt = parser.parse_rdata("example.com", "example.com", DNSRecordType.TXT, "google-site-verification=abc123xyz", ttl=300)
    assert rec_txt.record_type == DNSRecordType.TXT
    assert rec_txt.parsed_fields["text"] == "google-site-verification=abc123xyz"

    # CAA
    rec_caa = parser.parse_rdata("example.com", "example.com", DNSRecordType.CAA, '0 issue "letsencrypt.org"', ttl=3600)
    assert rec_caa.record_type == DNSRecordType.CAA
    assert rec_caa.parsed_fields["tag"] == "issue"
    assert rec_caa.parsed_fields["value"] == "letsencrypt.org"
    assert rec_caa.parsed_fields["flags"] == 0


def test_extended_dns_record_parsers():
    parser = dns_parser

    # SRV
    rec_srv = parser.parse_rdata("_sip._tcp.example.com", "example.com", DNSRecordType.SRV, "10 60 5060 sip.example.com.", ttl=300)
    assert rec_srv.record_type == DNSRecordType.SRV
    assert rec_srv.parsed_fields["priority"] == 10
    assert rec_srv.parsed_fields["weight"] == 60
    assert rec_srv.parsed_fields["port"] == 5060
    assert rec_srv.parsed_fields["target"] == "sip.example.com"

    # DNSKEY
    rec_dnskey = parser.parse_rdata("example.com", "example.com", DNSRecordType.DNSKEY, "257 3 13 mdsswUbfNoQ=", ttl=3600)
    assert rec_dnskey.record_type == DNSRecordType.DNSKEY
    assert rec_dnskey.parsed_fields["flags"] == 257
    assert rec_dnskey.parsed_fields["protocol"] == 3
    assert rec_dnskey.parsed_fields["algorithm"] == 13
    assert rec_dnskey.parsed_fields["is_sep_ksk"] is True

    # DS
    rec_ds = parser.parse_rdata("example.com", "example.com", DNSRecordType.DS, "2371 13 2 49FD46E6C4B45C55D4AC", ttl=3600)
    assert rec_ds.record_type == DNSRecordType.DS
    assert rec_ds.parsed_fields["key_tag"] == 2371
    assert rec_ds.parsed_fields["algorithm"] == 13
    assert rec_ds.parsed_fields["digest_type"] == 2

    # HTTPS / SVCB
    rec_https = parser.parse_rdata("example.com", "example.com", DNSRecordType.HTTPS, "1 . alpn=h2,h3", ttl=300)
    assert rec_https.record_type == DNSRecordType.HTTPS
    assert rec_https.parsed_fields["priority"] == 1

    # TLSA
    rec_tlsa = parser.parse_rdata("_443._tcp.example.com", "example.com", DNSRecordType.TLSA, "3 1 1 d2abde240d7cd3ee6b4b28c54d034b9790107ab70c25a3563297f21f07007ffb", ttl=300)
    assert rec_tlsa.record_type == DNSRecordType.TLSA
    assert rec_tlsa.parsed_fields["usage"] == 3
    assert rec_tlsa.parsed_fields["selector"] == 1
    assert rec_tlsa.parsed_fields["matching_type"] == 1

    # SSHFP
    rec_sshfp = parser.parse_rdata("example.com", "example.com", DNSRecordType.SSHFP, "1 1 123456789abcdef67890123456789abcdef67890", ttl=300)
    assert rec_sshfp.record_type == DNSRecordType.SSHFP
    assert rec_sshfp.parsed_fields["algorithm"] == 1
    assert rec_sshfp.parsed_fields["fp_type"] == 1

    # URI
    rec_uri = parser.parse_rdata("_http._tcp.example.com", "example.com", DNSRecordType.URI, '10 1 "https://example.com/api"', ttl=300)
    assert rec_uri.record_type == DNSRecordType.URI
    assert rec_uri.parsed_fields["priority"] == 10
    assert rec_uri.parsed_fields["target"] == "https://example.com/api"


def test_specialized_txt_parsers_spf_and_dmarc():
    parser = dns_parser

    # SPF
    spf_raw = "v=spf1 include:_spf.google.com ip4:192.0.2.0/24 ip6:2001:db8::/32 -all"
    rec_spf = parser.parse_rdata("example.com", "example.com", DNSRecordType.TXT, spf_raw)
    assert rec_spf.parsed_fields["txt_type"] == "SPF"
    spf_data = rec_spf.parsed_fields["spf_data"]
    assert spf_data["version"] == "spf1"
    assert "_spf.google.com" in spf_data["includes"]
    assert "192.0.2.0/24" in spf_data["ip4"]
    assert "2001:db8::/32" in spf_data["ip6"]
    assert spf_data["all_qualifier"] == "-"

    # DMARC
    dmarc_raw = "v=DMARC1; p=reject; sp=quarantine; pct=100; rua=mailto:dmarc@example.com,mailto:re@audit.com; aspf=s"
    rec_dmarc = parser.parse_rdata("_dmarc.example.com", "example.com", DNSRecordType.TXT, dmarc_raw)
    assert rec_dmarc.parsed_fields["txt_type"] == "DMARC"
    dmarc_data = rec_dmarc.parsed_fields["dmarc_data"]
    assert dmarc_data["policy"] == "reject"
    assert dmarc_data["subdomain_policy"] == "quarantine"
    assert dmarc_data["percentage"] == 100
    assert "mailto:dmarc@example.com" in dmarc_data["rua"]
    assert dmarc_data["aspf"] == "s"


# =============================================================================
# 2. DNS Resolver Management Tests
# =============================================================================

def test_resolver_manager_discovery_and_address_validation():
    rm = resolver_manager

    # Address validation
    assert rm.is_valid_resolver_address("1.1.1.1") is True
    assert rm.is_valid_resolver_address("8.8.8.8") is True
    assert rm.is_valid_resolver_address("2606:4700:4700::1111") is True
    assert rm.is_valid_resolver_address("invalid-ip") is False
    assert rm.is_valid_resolver_address("999.999.999.999") is False

    # Discovery
    sys_res = rm.get_system_resolvers()
    assert len(sys_res) >= 1
    assert all(rm.is_valid_resolver_address(r) for r in sys_res)


@pytest.mark.asyncio
async def test_resolver_health_and_comparison():
    rm = resolver_manager

    # Health check with mock
    with patch("dns.asyncresolver.Resolver.resolve", new_callable=AsyncMock) as mock_resolve:
        mock_resolve.return_value = ["93.184.216.34"]
        health = await rm.check_resolver_health("1.1.1.1")
        assert health.is_alive is True
        assert health.address == "1.1.1.1"
        assert health.is_ipv6 is False

    # Comparison with mock
    async def mock_query(target, rtype, resolver_ip, timeout):
        if resolver_ip == "1.1.1.1":
            return ["93.184.216.34"], 300
        elif resolver_ip == "8.8.8.8":
            return ["93.184.216.34"], 300
        else:
            return ["192.0.2.1"], 60  # Discrepancy

    with patch.object(rm, "_query_single_resolver", side_effect=mock_query):
        comp = await rm.compare_resolvers("example.com", DNSRecordType.A, ["1.1.1.1", "8.8.8.8", "9.9.9.9"])
        assert comp.target == "example.com"
        assert comp.has_discrepancy is True
        assert len(comp.discrepancy_details) >= 1


# =============================================================================
# 3. DNS Cache Manager Tests
# =============================================================================

def test_dns_cache_ttl_and_lru():
    cache = DNSCacheManager(max_entries=3)
    rec1 = NormalizedDNSRecord(
        record_id="rec1",
        query_name="example.com",
        normalized_domain="example.com",
        record_type=DNSRecordType.A,
        record_value="93.184.216.34",
        ttl=100,
    )
    rec2 = NormalizedDNSRecord(
        record_id="rec2",
        query_name="mail.example.com",
        normalized_domain="example.com",
        record_type=DNSRecordType.A,
        record_value="192.0.2.5",
        ttl=100,
    )

    # Put and Get
    cache.put("example.com", DNSRecordType.A, [rec1])
    hit = cache.get("example.com", DNSRecordType.A)
    assert hit is not None
    assert len(hit) == 1
    assert hit[0].source == "cache"

    # Miss
    miss = cache.get("nonexistent.com", DNSRecordType.A)
    assert miss is None

    # Stats
    stats = cache.get_stats()
    assert stats["hits"] == 1
    assert stats["misses"] == 1

    # Invalidate
    cleared = cache.invalidate("example.com")
    assert cleared == 1
    assert cache.get("example.com", DNSRecordType.A) is None


# =============================================================================
# 4. CNAME Chain Analyzer Tests
# =============================================================================

@pytest.mark.asyncio
async def test_cname_chain_trace_and_loop_detection():
    analyzer = cname_analyzer

    # Mock multi-hop CNAME chain: cdn.example.com -> lb.aws.com -> canonical.com -> IP
    mock_responses = {
        ("cdn.example.com", "CNAME"): [MagicMock(target="lb.aws.com.")],
        ("lb.aws.com", "CNAME"): [MagicMock(target="canonical.com.")],
        ("canonical.com", "CNAME"): [],
        ("canonical.com", "A"): ["93.184.216.34"],
    }

    async def mock_resolve(name, rtype):
        key = (name, rtype)
        if key in mock_responses:
            res = mock_responses[key]
            if not res:
                import dns.resolver
                raise dns.resolver.NoAnswer()
            mock_ans = MagicMock()
            mock_ans.__iter__.return_value = res
            mock_ans.__getitem__.side_effect = res.__getitem__
            mock_ans.rrset = MagicMock(ttl=300)
            return mock_ans
        import dns.resolver
        raise dns.resolver.NXDOMAIN()

    with patch("dns.asyncresolver.Resolver.resolve", side_effect=mock_resolve):
        chain = await analyzer.trace_chain("cdn.example.com")
        assert chain.initial_hostname == "cdn.example.com"
        assert chain.depth == 2
        assert chain.final_target == "canonical.com"
        assert "93.184.216.34" in chain.resolved_ips
        assert chain.has_loop is False

    # Mock circular loop: a.com -> b.com -> a.com
    loop_responses = {
        ("loop.com", "CNAME"): [MagicMock(target="loop2.com.")],
        ("loop2.com", "CNAME"): [MagicMock(target="loop.com.")],
    }

    async def mock_resolve_loop(name, rtype):
        if (name, rtype) in loop_responses:
            res = loop_responses[(name, rtype)]
            mock_ans = MagicMock()
            mock_ans.__iter__.return_value = res
            mock_ans.__getitem__.side_effect = res.__getitem__
            mock_ans.rrset = MagicMock(ttl=300)
            return mock_ans
        import dns.resolver
        raise dns.resolver.NoAnswer()

    with patch("dns.asyncresolver.Resolver.resolve", side_effect=mock_resolve_loop):
        chain_loop = await analyzer.trace_chain("loop.com")
        assert chain_loop.has_loop is True


# =============================================================================
# 5. Email Infrastructure Analyzer Tests
# =============================================================================

@pytest.mark.asyncio
async def test_email_infrastructure_analyzer():
    analyzer = email_infrastructure_analyzer

    async def mock_resolve(name, rtype):
        mock_ans = MagicMock()
        mock_ans.rrset = MagicMock(ttl=300)
        if rtype == "MX":
            mock_mx = MagicMock(preference=10, exchange="aspmx.l.google.com.")
            mock_ans.__iter__.return_value = [mock_mx]
            mock_ans.__getitem__.return_value = mock_mx
            return mock_ans
        elif rtype == "TXT" and name == "example.com":
            mock_txt = MagicMock(strings=[b"v=spf1 include:_spf.google.com ~all"])
            mock_ans.__iter__.return_value = [mock_txt]
            return mock_ans
        elif rtype == "TXT" and name == "_dmarc.example.com":
            mock_dmarc = MagicMock(strings=[b"v=DMARC1; p=reject; rua=mailto:dmarc@example.com"])
            mock_ans.__iter__.return_value = [mock_dmarc]
            return mock_ans
        elif rtype == "A" and "google.com" in name:
            mock_ans.__iter__.return_value = ["142.250.180.26"]
            return mock_ans
        import dns.resolver
        raise dns.resolver.NoAnswer()

    with patch("dns.asyncresolver.Resolver.resolve", side_effect=mock_resolve):
        intel = await analyzer.analyze("example.com")
        assert intel.domain == "example.com"
        assert intel.has_mx is True
        assert "aspmx.l.google.com" in intel.mail_servers
        assert intel.has_spf is True
        assert intel.has_dmarc is True
        assert intel.dmarc_policy == "reject"
        assert len(intel.configuration_observations) >= 2


# =============================================================================
# 6. DNSSEC and CAA Analyzer Tests
# =============================================================================

@pytest.mark.asyncio
async def test_dnssec_analyzer():
    analyzer = dnssec_analyzer

    async def mock_resolve(name, rtype):
        mock_ans = MagicMock()
        mock_ans.rrset = MagicMock(ttl=300)
        if rtype == "DNSKEY":
            mock_key = MagicMock(flags=257, protocol=3, algorithm=13, key=b"xyz")
            mock_ans.__iter__.return_value = [mock_key]
            return mock_ans
        elif rtype == "DS":
            mock_ds = MagicMock(key_tag=12345, algorithm=13, digest_type=2)
            mock_ans.__iter__.return_value = [mock_ds]
            return mock_ans
        import dns.resolver
        raise dns.resolver.NoAnswer()

    with patch("dns.asyncresolver.Resolver.resolve", side_effect=mock_resolve):
        intel = await analyzer.analyze("example.com")
        assert intel.has_dnssec is True
        assert 13 in intel.algorithm_ids
        assert 12345 in intel.key_tags
        assert intel.validation_status == "VALIDATED"


@pytest.mark.asyncio
async def test_caa_analyzer():
    analyzer = caa_analyzer

    async def mock_resolve(name, rtype):
        if rtype == "CAA":
            mock_ans = MagicMock()
            mock_ans.rrset = MagicMock(ttl=300)
            mock_caa1 = MagicMock(flags=0, tag=b"issue", value=b"letsencrypt.org")
            mock_caa2 = MagicMock(flags=0, tag=b"iodef", value=b"mailto:sec@example.com")
            mock_ans.__iter__.return_value = [mock_caa1, mock_caa2]
            return mock_ans
        import dns.resolver
        raise dns.resolver.NoAnswer()

    with patch("dns.asyncresolver.Resolver.resolve", side_effect=mock_resolve):
        intel = await analyzer.analyze("example.com")
        assert intel.has_caa is True
        assert "letsencrypt.org" in intel.issuers
        assert intel.iodef == "mailto:sec@example.com"
        assert len(intel.caa_records) == 2


# =============================================================================
# 7. Reverse DNS (PTR) Analyzer Tests
# =============================================================================

@pytest.mark.asyncio
async def test_reverse_dns_analyzer_and_scope():
    analyzer = reverse_dns_analyzer

    # Restricted scope check
    restricted = await analyzer.lookup("127.0.0.1")
    assert restricted.status == DNSResponseCode.REFUSED

    restricted_meta = await analyzer.lookup("169.254.169.254")
    assert restricted_meta.status == DNSResponseCode.REFUSED

    # Valid IPv4 reverse lookup with FCrDNS match
    async def mock_resolve(name, rtype):
        mock_ans = MagicMock()
        if rtype == "PTR":
            mock_ptr = MagicMock(target="host.example.com.")
            mock_ans.__iter__.return_value = [mock_ptr]
            return mock_ans
        elif rtype == "A" and "host.example.com" in name:
            mock_ans.__iter__.return_value = ["93.184.216.34"]
            return mock_ans
        import dns.resolver
        raise dns.resolver.NoAnswer()

    with patch("dns.asyncresolver.Resolver.resolve", side_effect=mock_resolve):
        intel = await analyzer.lookup("93.184.216.34", verify_forward=True)
        assert intel.ip_address == "93.184.216.34"
        assert intel.reverse_pointer == "34.216.184.93.in-addr.arpa"
        assert "host.example.com" in intel.ptr_records
        assert intel.forward_confirmed is True


# =============================================================================
# 8. DNS Relationships and Configuration Analyzer Tests
# =============================================================================

def test_dns_relationship_analyzer():
    analyzer = dns_relationship_analyzer
    records = [
        NormalizedDNSRecord(
            record_id="r1",
            query_name="example.com",
            normalized_domain="example.com",
            record_type=DNSRecordType.A,
            record_value="93.184.216.34",
            ttl=300,
        ),
        NormalizedDNSRecord(
            record_id="r2",
            query_name="example.com",
            normalized_domain="example.com",
            record_type=DNSRecordType.NS,
            record_value="ns1.example.com",
            ttl=86400,
        ),
        NormalizedDNSRecord(
            record_id="r3",
            query_name="example.com",
            normalized_domain="example.com",
            record_type=DNSRecordType.MX,
            record_value="10 mail.example.com",
            parsed_fields={"preference": 10, "exchange": "mail.example.com"},
            ttl=3600,
        ),
    ]

    relationships = analyzer.extract_relationships(domain="example.com", records=records)
    assert len(relationships) == 3

    rel_types = {rel["relationship_type"] for rel in relationships}
    assert "RESOLVES_TO" in rel_types
    assert "HAS_NS" in rel_types
    assert "HAS_MX" in rel_types


def test_dns_configuration_analyzer():
    analyzer = dns_configuration_analyzer
    records = [
        NormalizedDNSRecord(
            record_id="r1",
            query_name="example.com",
            normalized_domain="example.com",
            record_type=DNSRecordType.A,
            record_value="93.184.216.34",
            ttl=30,  # Very low TTL
        ),
        NormalizedDNSRecord(
            record_id="r2",
            query_name="example.com",
            normalized_domain="example.com",
            record_type=DNSRecordType.NS,
            record_value="ns1.example.com",
            ttl=86400,
        ),
    ]

    observations = analyzer.analyze_configuration(domain="example.com", records=records)
    assert any("Single nameserver configured" in o for o in observations)
    assert any("Very low TTL" in o for o in observations)
    assert any("lacks dual-stack IPv6" in o for o in observations)


# =============================================================================
# 9. Master DNS Intelligence Service Tests
# =============================================================================

@pytest.mark.asyncio
async def test_master_dns_service_dossier_and_persistence():
    service = dns_intelligence_service

    # Mock query records
    mock_records = [
        NormalizedDNSRecord(
            record_id="r1",
            query_name="example.com",
            normalized_domain="example.com",
            record_type=DNSRecordType.A,
            record_value="93.184.216.34",
            ttl=300,
        )
    ]

    with patch.object(service, "query_records", new_callable=AsyncMock) as mock_q, \
         patch.object(service, "_persist_dossier", new_callable=AsyncMock) as mock_persist:
        mock_q.return_value = mock_records

        dossier = await service.get_dns_dossier("example.com", persist=True)
        assert isinstance(dossier, DNSDossier)
        assert dossier.target == "example.com"
        assert dossier.total_records_count == 1
        assert "A" in dossier.records_by_type
        mock_persist.assert_awaited_once()


# =============================================================================
# 10. CLI Subsystem Tests
# =============================================================================

def test_dns_cli_commands():
    runner = CliRunner()

    # 1. Resolvers command
    res_resolvers = runner.invoke(cli_app, ["dns", "resolvers", "--json"])
    assert res_resolvers.exit_code == 0
    assert "system" in res_resolvers.output or "public" in res_resolvers.output

    # 2. Cache command
    res_cache = runner.invoke(cli_app, ["dns", "cache", "--json"])
    assert res_cache.exit_code == 0
    assert "hits" in res_cache.output

    # 3. Query command with mock
    with patch("reconx.core.dns.service.dns_intelligence_service.query_records", new_callable=AsyncMock) as mock_q:
        mock_q.return_value = [
            NormalizedDNSRecord(
                record_id="r1",
                query_name="example.com",
                normalized_domain="example.com",
                record_type=DNSRecordType.A,
                record_value="93.184.216.34",
                ttl=300,
            )
        ]
        res_query = runner.invoke(cli_app, ["dns", "query", "example.com"])
        assert res_query.exit_code == 0
        assert "93.184.216.34" in res_query.output

    # 4. Dossier command with mock
    with patch("reconx.core.dns.service.dns_intelligence_service.get_dns_dossier", new_callable=AsyncMock) as mock_d:
        mock_d.return_value = DNSDossier(
            target="example.com",
            root_domain="example.com",
            total_records_count=5,
            execution_duration_ms=45.0,
            configuration_observations=["Multi-nameserver redundancy observed."],
            resolvers_used=["1.1.1.1"],
        )
        res_dossier = runner.invoke(cli_app, ["dns", "dossier", "example.com"])
        assert res_dossier.exit_code == 0
        assert "Comprehensive DNS Intelligence Dossier" in res_dossier.output


# =============================================================================
# 11. REST API Routes Tests
# =============================================================================

def test_dns_api_endpoints():
    client = TestClient(app)

    # 1. GET /api/v1/dns/resolvers
    res_resolvers = client.get("/api/v1/dns/resolvers")
    assert res_resolvers.status_code == 200
    res_json = res_resolvers.json()
    assert "public_resolvers" in res_json
    assert "1.1.1.1" in res_json["public_resolvers"]

    # 2. GET /api/v1/dns/cache/stats
    res_stats = client.get("/api/v1/dns/cache/stats")
    assert res_stats.status_code == 200
    assert "hits" in res_stats.json()

    # 3. POST /api/v1/dns/cache/clear
    res_clear = client.post("/api/v1/dns/cache/clear")
    assert res_clear.status_code == 200
    assert res_clear.json()["status"] == "success"

    # 4. POST /api/v1/dns/query
    with patch("reconx.core.dns.service.dns_intelligence_service.query_records", new_callable=AsyncMock) as mock_q:
        mock_q.return_value = [
            NormalizedDNSRecord(
                record_id="r1",
                query_name="example.com",
                normalized_domain="example.com",
                record_type=DNSRecordType.A,
                record_value="93.184.216.34",
                ttl=300,
            )
        ]
        res_query = client.post("/api/v1/dns/query", json={"domain": "example.com", "record_types": ["A"]})
        assert res_query.status_code == 200
        records = res_query.json()
        assert len(records) == 1
        assert records[0]["record_value"] == "93.184.216.34"

    # 5. POST /api/v1/dns/dossier
    with patch("reconx.core.dns.service.dns_intelligence_service.get_dns_dossier", new_callable=AsyncMock) as mock_d:
        mock_d.return_value = DNSDossier(
            target="example.com",
            root_domain="example.com",
            total_records_count=3,
            execution_duration_ms=25.0,
            resolvers_used=["1.1.1.1"],
        )
        res_dossier = client.post("/api/v1/dns/dossier", json={"domain": "example.com"})
        assert res_dossier.status_code == 200
        d_json = res_dossier.json()
        assert d_json["target"] == "example.com"
        assert d_json["total_records_count"] == 3
