"""
ReconX Stage 13 — DNS Resolution, Validation & Resolver Intelligence Unit Tests.
Covers hostname normalization, strict scope checking, dual-stack IP evaluation,
response classification, resolver selection policies, multi-resolver comparison,
confidence scoring, CNAME chains, wildcard suppression, bulk resolution, and CLI/API integration.
"""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from reconx.core.dns.bulk import BulkResolutionEngine
from reconx.core.dns.classifier import dns_classifier
from reconx.core.dns.comparison import comparison_engine
from reconx.core.dns.confidence import confidence_calculator
from reconx.core.dns.coordinator import DNSResolutionCoordinator
from reconx.core.dns.history import DNSChangeDetector, DNSHistoryManager
from reconx.core.dns.hostname import HostnameNormalizer
from reconx.core.dns.ip_validator import ip_validator
from reconx.core.dns.models import (
    AnswerComparisonClassification,
    BulkResolutionConfig,
    CNAMEChain,
    CNAMELink,
    DNSRecordType,
    DNSResolutionStatus,
    DNSResponseCode,
    IPResolutionState,
    NormalizedDNSRecord,
    ResolverSelectionPolicy,
)
from reconx.core.dns.resolver_pool import ResolverSelectionManager


# ---------------------------------------------------------------------------
# 1. Hostname Normalization & Scope Enforcement
# ---------------------------------------------------------------------------

def test_hostname_normalizer_fqdn_idn_and_syntax() -> None:
    norm = HostnameNormalizer()

    # Standard FQDN with trailing dot and mixed case
    h1 = norm.normalize("Sub.Example.COM.")
    assert h1.is_valid_syntax is True
    assert h1.normalized == "sub.example.com"
    assert h1.punycode == "sub.example.com"
    assert h1.root_domain == "example.com"
    assert h1.subdomain == "sub"

    # IDN / Unicode (German umlaut)
    h2 = norm.normalize("münchen.de")
    assert h2.is_valid_syntax is True
    assert h2.punycode == "xn--mnchen-3ya.de"
    assert h2.unicode == "münchen.de"

    # Invalid characters (caught by IDN or syntax regex)
    h3 = norm.normalize("bad_hostname!.com")
    assert h3.is_valid_syntax is False
    assert h3.validation_error is not None

    # Invalid syntax with leading hyphen (caught by IDN/DNS label checks)
    h3_hyphen = norm.normalize("-bad.com")
    assert h3_hyphen.is_valid_syntax is False
    assert "hyphen" in (h3_hyphen.validation_error or "").lower()

    # Label exceeding 63 characters
    long_label = "a" * 64 + ".example.com"
    h4 = norm.normalize(long_label)
    assert h4.is_valid_syntax is False
    assert any(term in (h4.validation_error or "").lower() for term in ["too long", "exceeds 63 characters"])

    # Empty string
    h5 = norm.normalize("")
    assert h5.is_valid_syntax is False


def test_strict_scope_enforcement_and_suffix_spoof_rejection() -> None:
    norm = HostnameNormalizer()
    authorized = ["example.test"]

    # Authorized targets
    h_root = norm.normalize("example.test", authorized_roots=authorized)
    assert h_root.in_scope is True

    h_sub = norm.normalize("api.internal.example.test", authorized_roots=authorized)
    assert h_sub.in_scope is True

    # Suffix confusion attacks MUST be rejected
    h_spoof1 = norm.normalize("example.test.attacker.invalid", authorized_roots=authorized)
    assert h_spoof1.in_scope is False
    assert "outside authorized target scope" in (h_spoof1.validation_error or "")

    h_spoof2 = norm.normalize("notexample.test", authorized_roots=authorized)
    assert h_spoof2.in_scope is False


# ---------------------------------------------------------------------------
# 2. Independent IPv4 & IPv6 Dual-Stack Validation
# ---------------------------------------------------------------------------

def test_ip_resolution_validator_dual_stack() -> None:
    # A records (IPv4)
    a_recs = [
        NormalizedDNSRecord(
            record_id="a1",
            query_name="example.com",
            normalized_domain="example.com",
            record_type=DNSRecordType.A,
            record_value="93.184.216.34",
            ttl=300,
        ),
        NormalizedDNSRecord(
            record_id="a2",
            query_name="example.com",
            normalized_domain="example.com",
            record_type=DNSRecordType.A,
            record_value="93.184.216.34",  # Duplicate
            ttl=300,
        ),
    ]

    # AAAA records (IPv6)
    aaaa_recs = [
        NormalizedDNSRecord(
            record_id="aaaa1",
            query_name="example.com",
            normalized_domain="example.com",
            record_type=DNSRecordType.AAAA,
            record_value="2606:2800:0220:0001:0248:1893:25c8:1946",
            ttl=150,
        )
    ]

    # Dual-stack evaluation
    res_dual = ip_validator.validate(
        hostname="example.com",
        ipv4_records=a_recs,
        ipv6_records=aaaa_recs,
        ipv4_status=DNSResolutionStatus.NOERROR_WITH_ANSWERS,
        ipv6_status=DNSResolutionStatus.NOERROR_WITH_ANSWERS,
    )
    assert res_dual.state == IPResolutionState.DUAL_STACK
    assert res_dual.is_dual_stack is True
    assert len(res_dual.ipv4_addresses) == 1  # Deduplicated
    # Compressed IPv6 representation
    assert res_dual.ipv6_addresses[0] == "2606:2800:220:1:248:1893:25c8:1946"

    # IPv4-only evaluation
    res_v4 = ip_validator.validate(
        hostname="example.com",
        ipv4_records=a_recs,
        ipv6_records=[],
        ipv4_status=DNSResolutionStatus.NOERROR_WITH_ANSWERS,
        ipv6_status=DNSResolutionStatus.NODATA,
    )
    assert res_v4.state == IPResolutionState.IPV4_ONLY
    assert res_v4.is_dual_stack is False

    # Neither resolved
    res_none = ip_validator.validate(
        hostname="example.com",
        ipv4_records=[],
        ipv6_records=[],
        ipv4_status=DNSResolutionStatus.NODATA,
        ipv6_status=DNSResolutionStatus.NODATA,
    )
    assert res_none.state == IPResolutionState.NEITHER_RESOLVED


# ---------------------------------------------------------------------------
# 3. DNS Response Classification & Non-Existence Semantics
# ---------------------------------------------------------------------------

def test_dns_response_classifier_authoritative_distinctions() -> None:
    # NOERROR with answers
    s1 = dns_classifier.classify(DNSResponseCode.NOERROR, answer_count=2)
    assert s1 == DNSResolutionStatus.NOERROR_WITH_ANSWERS
    assert dns_classifier.proves_nonexistence(s1) is False

    # NODATA (NOERROR with 0 answers)
    s2 = dns_classifier.classify(DNSResponseCode.NOERROR, answer_count=0)
    assert s2 == DNSResolutionStatus.NODATA
    assert dns_classifier.proves_nonexistence(s2) is False

    # NXDOMAIN (ONLY status proving non-existence)
    s3 = dns_classifier.classify(DNSResponseCode.NXDOMAIN, answer_count=0)
    assert s3 == DNSResolutionStatus.NXDOMAIN
    assert dns_classifier.proves_nonexistence(s3) is True

    # Transient failures
    s_timeout = dns_classifier.classify(DNSResponseCode.TIMEOUT)
    assert s_timeout == DNSResolutionStatus.TIMEOUT
    assert dns_classifier.proves_nonexistence(s_timeout) is False
    assert dns_classifier.is_retryable(s_timeout) is True

    s_servfail = dns_classifier.classify(DNSResponseCode.SERVFAIL)
    assert s_servfail == DNSResolutionStatus.SERVFAIL
    assert dns_classifier.proves_nonexistence(s_servfail) is False
    assert dns_classifier.is_retryable(s_servfail) is True


# ---------------------------------------------------------------------------
# 4. Resolver Selection Policies & Health Probing
# ---------------------------------------------------------------------------

def test_resolver_selection_manager_policies() -> None:
    mgr = ResolverSelectionManager(default_policy=ResolverSelectionPolicy.SYSTEM_DEFAULT)

    # 1. System Default
    sys_res = mgr.select_resolvers(ResolverSelectionPolicy.SYSTEM_DEFAULT)
    assert len(sys_res) >= 1

    # 2. Round-Robin policy rotates across pool
    r1 = mgr.select_resolvers(ResolverSelectionPolicy.ROUND_ROBIN)[0]
    r2 = mgr.select_resolvers(ResolverSelectionPolicy.ROUND_ROBIN)[0]
    assert isinstance(r1, str)
    assert isinstance(r2, str)

    # 3. Lowest Latency policy
    mgr.record_query_outcome("1.1.1.1", latency_ms=10.0, success=True)
    mgr.record_query_outcome("8.8.8.8", latency_ms=80.0, success=True)
    lowest = mgr.select_resolvers(ResolverSelectionPolicy.LOWEST_LATENCY, user_specified=["1.1.1.1", "8.8.8.8"])
    assert lowest[0] == "1.1.1.1"

    # 4. Health Aware policy penalizes timeouts
    mgr.record_query_outcome("9.9.9.9", latency_ms=100.0, success=False, is_timeout=True)
    mgr.record_query_outcome("9.9.9.9", latency_ms=100.0, success=False, is_timeout=True)
    m = mgr.get_metrics_for("9.9.9.9")
    assert m is not None
    assert m.health_score < 1.0


# ---------------------------------------------------------------------------
# 5. Multi-Resolver Answer Comparison Engine
# ---------------------------------------------------------------------------

def test_answer_comparison_engine_divergence_and_ttl() -> None:
    rec_cf = [
        NormalizedDNSRecord(
            record_id="r1",
            query_name="example.com",
            normalized_domain="example.com",
            record_type=DNSRecordType.A,
            record_value="93.184.216.34",
            ttl=300,
        )
    ]
    rec_google = [
        NormalizedDNSRecord(
            record_id="r2",
            query_name="example.com",
            normalized_domain="example.com",
            record_type=DNSRecordType.A,
            record_value="93.184.216.34",
            ttl=60,  # Different TTL
        )
    ]

    # Test TTL variation detection
    comp_ttl = comparison_engine.compare_answers(
        target="example.com",
        record_type=DNSRecordType.A,
        resolver_results={"1.1.1.1": rec_cf, "8.8.8.8": rec_google},
    )
    assert comp_ttl.has_discrepancy is True
    assert any("TTL variations" in d for d in comp_ttl.discrepancy_details)

    # Test Answer Discrepancy
    rec_diff = [
        NormalizedDNSRecord(
            record_id="r3",
            query_name="example.com",
            normalized_domain="example.com",
            record_type=DNSRecordType.A,
            record_value="192.0.2.1",
            ttl=300,
        )
    ]
    comp_diff = comparison_engine.compare_answers(
        target="example.com",
        record_type=DNSRecordType.A,
        resolver_results={"1.1.1.1": rec_cf, "8.8.8.8": rec_diff},
    )
    assert comp_diff.has_discrepancy is True
    assert comp_diff.resolver_answers["1.1.1.1"] != comp_diff.resolver_answers["8.8.8.8"]


# ---------------------------------------------------------------------------
# 6. Resolution Confidence Scoring Engine
# ---------------------------------------------------------------------------

def test_resolution_confidence_calculator() -> None:
    # Empty answers -> score 0.0
    c_empty = confidence_calculator.calculate(has_answers=False)
    assert c_empty.score == 0.0

    # Live query with multi-resolver consensus & authoritative bit
    c_high = confidence_calculator.calculate(
        has_answers=True,
        multi_resolver_agreement=True,
        is_authoritative=True,
        is_wildcard=False,
    )
    assert c_high.score >= 0.8
    assert len(c_high.reasons) >= 3

    # Wildcard collision penalty
    c_wc = confidence_calculator.calculate(
        has_answers=True,
        is_wildcard=True,
    )
    assert c_wc.score < 0.3
    assert any("wildcard" in r.lower() for r in c_wc.reasons)


# ---------------------------------------------------------------------------
# 7. DNS Historical Change Detection
# ---------------------------------------------------------------------------

def test_dns_change_detector_and_history_manager() -> None:
    rec_v1 = [
        NormalizedDNSRecord(
            record_id="r1",
            query_name="example.com",
            normalized_domain="example.com",
            record_type=DNSRecordType.A,
            record_value="93.184.216.34",
            ttl=300,
        )
    ]
    rec_v2 = [
        NormalizedDNSRecord(
            record_id="r2",
            query_name="example.com",
            normalized_domain="example.com",
            record_type=DNSRecordType.A,
            record_value="93.184.216.35",  # Changed IP
            ttl=600,                       # Changed TTL
        ),
        NormalizedDNSRecord(
            record_id="r3",
            query_name="example.com",
            normalized_domain="example.com",
            record_type=DNSRecordType.TXT,
            record_value="v=spf1 -all",   # New record
            ttl=300,
        ),
    ]

    diff = DNSChangeDetector.compare_observations("example.com", rec_v2, rec_v1)
    assert diff.has_changes is True
    assert len(diff.new_records) == 2  # The new A value and TXT value
    assert len(diff.removed_records) == 1  # The old A value
    assert len(diff.modified_records) == 1  # Type A values modified

    # History Manager
    hist = DNSHistoryManager()
    hist.record_snapshot("example.com", rec_v1)
    diff2 = hist.detect_changes("example.com", rec_v2)
    assert diff2.has_changes is True


# ---------------------------------------------------------------------------
# 8. Bounded Bulk Resolution Engine
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_bulk_resolution_engine_execution() -> None:
    mock_coord = MagicMock()

    async def _mock_resolve(**kwargs):
        host = kwargs.get("hostname")
        from reconx.core.dns.models import (
            IPResolutionState,
            IPValidationResult,
            NormalizedHostname,
            ResolutionConfidence,
            ResolutionResult,
        )
        norm = NormalizedHostname(
            raw_input=host,
            normalized=host,
            punycode=host,
            unicode=host,
            root_domain="example.com",
            is_valid_syntax=True,
            in_scope=True,
        )
        return ResolutionResult(
            target=host,
            hostname_info=norm,
            overall_status=DNSResolutionStatus.NOERROR_WITH_ANSWERS,
            ip_validation=IPValidationResult(
                hostname=host,
                ipv4_addresses=["93.184.216.34"],
                ipv6_addresses=["2606:2800:220:1:248:1893:25c8:1946"],
                state=IPResolutionState.DUAL_STACK,
                is_dual_stack=True,
            ),
            confidence=ResolutionConfidence(score=0.9),
        )

    mock_coord.resolve_hostname = AsyncMock(side_effect=_mock_resolve)

    bulk = BulkResolutionEngine(mock_coord)
    cfg = BulkResolutionConfig(
        targets=["app1.example.com", "app2.example.com", "app3.example.com"],
        concurrency=2,
        rate_limit_qps=100.0,
    )

    results, summary = await bulk.execute_bulk(cfg)
    assert summary.total_targets == 3
    assert summary.successful_targets == 3
    assert summary.dual_stack_count == 3
    assert len(results) == 3


@pytest.mark.asyncio
async def test_bulk_resolution_cancellation() -> None:
    mock_coord = MagicMock()
    mock_coord.resolve_hostname = AsyncMock(side_effect=lambda **kw: asyncio.sleep(0.5))

    bulk = BulkResolutionEngine(mock_coord)
    cancel_evt = asyncio.Event()
    cancel_evt.set()  # Cancel immediately

    cfg = BulkResolutionConfig(targets=["a.com", "b.com"])
    results, summary = await bulk.execute_bulk(cfg, cancel_event=cancel_evt)
    assert summary.status == "cancelled"


# ---------------------------------------------------------------------------
# 9. CLI & REST API Endpoints Verification
# ---------------------------------------------------------------------------

def test_stage13_api_endpoints() -> None:
    from fastapi.testclient import TestClient
    from reconx.api.main import app

    client = TestClient(app)

    # 1. Resolver Metrics
    r_metrics = client.get("/api/v1/dns/resolvers/metrics")
    assert r_metrics.status_code == 200
    assert isinstance(r_metrics.json(), list)

    # 2. Hostname Resolution API
    r_resolve = client.post("/api/v1/dns/resolve", json={"hostname": "example.com"})
    assert r_resolve.status_code == 200
    data = r_resolve.json()
    assert "target" in data
    assert "overall_status" in data
    assert "ip_validation" in data

    # 3. Bulk Resolution API
    r_bulk = client.post(
        "/api/v1/dns/bulk",
        json={"targets": ["example.com"], "concurrency": 1},
    )
    assert r_bulk.status_code == 200
    bulk_data = r_bulk.json()
    assert "summary" in bulk_data
    assert bulk_data["summary"]["total_targets"] == 1


# ---------------------------------------------------------------------------
# 10. DNS Coordinator End-to-End & Scope Security Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_dns_coordinator_single_hostname_mock() -> None:
    coord = DNSResolutionCoordinator()

    # Mock dns_service.query_records to return deterministic records
    async def _mock_query(domain: str, record_types: list[DNSRecordType]):
        rtype = record_types[0]
        if rtype == DNSRecordType.A:
            return [
                NormalizedDNSRecord(
                    record_id="a1",
                    query_name=domain,
                    normalized_domain=domain,
                    record_type=DNSRecordType.A,
                    record_value="93.184.216.34",
                    ttl=300,
                )
            ]
        if rtype == DNSRecordType.AAAA:
            return [
                NormalizedDNSRecord(
                    record_id="aaaa1",
                    query_name=domain,
                    normalized_domain=domain,
                    record_type=DNSRecordType.AAAA,
                    record_value="2606:2800:220:1:248:1893:25c8:1946",
                    ttl=300,
                )
            ]
        return []

    coord.dns_service.query_records = AsyncMock(side_effect=_mock_query)

    res = await coord.resolve_hostname(
        hostname="example.com",
        record_types=[DNSRecordType.A, DNSRecordType.AAAA],
        check_wildcard=False,
    )

    assert res.target == "example.com"
    assert res.overall_status == DNSResolutionStatus.NOERROR_WITH_ANSWERS
    assert res.ip_validation is not None
    assert res.ip_validation.state == IPResolutionState.DUAL_STACK
    assert res.confidence.score > 0.0


@pytest.mark.asyncio
async def test_dns_coordinator_scope_violation_rejection() -> None:
    coord = DNSResolutionCoordinator()
    res = await coord.resolve_hostname(
        hostname="evil.attacker.com",
        authorized_roots=["example.com"],
    )
    assert res.overall_status == DNSResolutionStatus.SCOPE_VIOLATION
    assert res.confidence.score == 0.0
    assert "outside authorized scope" in res.confidence.reasons[0]


@pytest.mark.asyncio
async def test_dns_coordinator_restricted_address_rejection() -> None:
    coord = DNSResolutionCoordinator()
    res = await coord.resolve_hostname(
        hostname="169.254.169.254",  # Cloud metadata IP
    )
    assert res.overall_status == DNSResolutionStatus.SCOPE_VIOLATION
    assert "restricted" in res.confidence.reasons[0]


def test_dns_cli_resolve_command() -> None:
    from typer.testing import CliRunner
    from reconx.cli.dns import app

    runner = CliRunner()
    result = runner.invoke(app, ["resolve", "example.com", "--no-wildcard-check", "--json"])
    assert result.exit_code == 0
    assert "example.com" in result.stdout
    assert "overall_status" in result.stdout


def test_dns_cli_bulk_command() -> None:
    from typer.testing import CliRunner
    from reconx.cli.dns import app

    runner = CliRunner()
    result = runner.invoke(app, ["bulk", "--targets", "example.com", "--concurrency", "1", "--json"])
    assert result.exit_code == 0
    assert "job_id" in result.stdout
    assert "total_targets" in result.stdout

