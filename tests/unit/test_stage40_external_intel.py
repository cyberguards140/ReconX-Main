"""
ReconX Stage 40 — Comprehensive External Intelligence Integration, Adapter Contract (all 23 + 5),
AES-256-GCM Secret Vault, Dry-Run Planner, Privacy/Scope, Quota/Cache, Correlation, History,
75-Parameter Parity, CLI, Authenticated API & Dashboard V2 Tests.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from typer.testing import CliRunner

from reconx.api.dependencies import get_current_user, require_operator
from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.external_intel import (
    AuthScheme,
    CacheRetentionPolicy,
    CircuitState,
    ConfigValueSource,
    ConflictKind,
    ExtChangeType,
    ExternalIntelCache,
    ExternalIntelConfig,
    ExternalIntelRepository,
    ExternalIntelService,
    LocalSecretVault,
    MANDATORY_PRIVACY_AND_SAFETY_GUARDS,
    ProviderCategory,
    ProviderHealthState,
    QueryType,
    QuotaRateLimitManager,
    STAGE40_PROFILES,
    SecretVaultKeyError,
    get_stage40_parameter_schema,
    resolve_stage40_config,
)
from reconx.core.external_intel.providers.adapters import (
    build_operational_adapters,
    build_reference_only_profiles,
)
from reconx.core.external_intel.providers.base import ProviderHttpRequest
from reconx.core.external_intel.providers.registry import ExternalProviderRegistry
from reconx.core.intelligence.enrichment import EnrichmentEngine
from reconx.core.parameters.definitions import ParameterType
from reconx.core.parameters.registry import parameter_registry


def _make_isolated_service(tmp_path: Path, name: str = "s40_test.db") -> ExternalIntelService:
    eng = create_engine(f"sqlite:///{tmp_path / name}")
    repo = ExternalIntelRepository(engine=eng)
    vault = LocalSecretVault(key_file=tmp_path / f"{name}.master_key")
    reg = ExternalProviderRegistry()
    cache = ExternalIntelCache()
    quota = QuotaRateLimitManager()
    return ExternalIntelService(registry=reg, vault=vault, cache=cache, quota_mgr=quota, repository=repo)


_MOCK_ADAPTER_RESPONSES = {
    "securitytrails": {"subdomains": ["api", "admin", "dev"]},
    "whoisxml": {"result": {"records": [{"domain": "sub1.example.com", "firstSeen": 1700000000, "lastSeen": 1710000000}]}},
    "dnsdumpster": {"a": [{"host": "api.example.com", "ips": [{"ip": "93.184.216.34", "asn": "15133"}]}]},
    "google_dns": {"Status": 0, "Answer": [{"name": "example.com", "type": 1, "TTL": 300, "data": "93.184.216.34"}]},
    "cloudflare_doh": {"Status": 0, "Answer": [{"name": "example.com", "type": 1, "TTL": 300, "data": "93.184.216.34"}]},
    "ripestat": {"status": "ok", "data": {"asns": [15133], "holder": "EDGECAST - Edgecast Inc.", "prefix": "93.184.216.0/24"}},
    "ipinfo": {"ip": "93.184.216.34", "org": "AS15133 Edgecast Inc.", "country": "US", "city": "Los Angeles"},
    "ip2location": {"ip": "93.184.216.34", "as": "AS15133", "country_code": "US", "isp": "Edgecast"},
    "crtsh": [
        {"name_value": "api.example.com\nwww.example.com", "issuer_name": "DigiCert Inc", "not_after": "2027-01-01T00:00:00"},
    ],
    "certspotter": [
        {"id": "123", "dns_names": ["auth.example.com", "example.com"], "not_after": "2027-06-01T00:00:00Z"},
    ],
    "shodan": {"ip_str": "93.184.216.34", "asn": "AS15133", "org": "Edgecast", "ports": [80, 443], "hostnames": ["www.example.com"]},
    "censys": {
        "result": {
            "ip": "93.184.216.34",
            "autonomous_system": {"asn": 15133, "name": "EDGECAST"},
            "services": [{"port": 443, "service_name": "HTTPS", "software": [{"product": "nginx", "version": "1.25.3"}]}],
        }
    },
    "wayback": [
        ["original", "timestamp", "statuscode", "mimetype"],
        ["https://example.com/api/v1/users", "20260101000000", "200", "application/json"],
    ],
    "commoncrawl": "\n".join([json.dumps({"url": "https://example.com/login", "status": "200", "mime": "text/html"})]),
    "urlscan": {
        "results": [
            {"task": {"url": "https://example.com/app", "time": "2026-06-01T12:00:00Z"}, "page": {"domain": "example.com", "ip": "93.184.216.34", "server": "nginx"}}
        ]
    },
    "virustotal": {
        "data": {
            "id": "example.com",
            "attributes": {"last_analysis_stats": {"malicious": 0, "suspicious": 0, "harmless": 70}, "reputation": 5},
        }
    },
    "abuseipdb": {"data": {"ipAddress": "93.184.216.34", "abuseConfidenceScore": 0, "isp": "Edgecast Inc.", "usageType": "Data Center"}},
    "alienvault_otx": {
        "passive_dns": [{"hostname": "api.example.com", "address": "93.184.216.34", "record_type": "A"}],
        "pulse_info": {"count": 1},
    },
    "urlhaus": {"query_status": "no_results", "urls": []},
    "threatfox": {"query_status": "no_result", "data": []},
    "hackertarget": "api.example.com,93.184.216.34\ncdn.example.com,93.184.216.35",
    "threatminer": {"status_code": "200", "results": ["mail.example.com", "vpn.example.com"]},
    "rdap_org": {
        "ldhName": "EXAMPLE.COM",
        "status": ["client transfer prohibited"],
        "events": [{"eventAction": "registration", "eventDate": "1995-08-14T04:00:00Z"}],
    },
}


def test_stage40_provider_registry_taxonomy_and_security():
    reg = ExternalProviderRegistry()
    all_profs = reg.list_profiles()
    op_profs = reg.list_profiles(operational_only=True)
    assert len(all_profs) == 28
    assert len(op_profs) == 23
    cats = {p.primary_category for p in op_profs} | {c for p in op_profs for c in p.secondary_categories}
    assert cats == set(ProviderCategory)

    exported = reg.export_config_without_secrets()
    assert len(exported) == 28
    assert all(x["has_secrets_exported"] is False for x in exported)

    # Configuring ordinary overrides MUST refuse raw secret keys
    for forbidden_key in ("api_key", "secret_token", "auth_key", "password"):
        with pytest.raises(ValueError, match="Refused secret field"):
            reg.configure_provider("shodan", {forbidden_key: "plaintext-oops"})

    # Valid non-secret configuration bumps config_version
    updated = reg.configure_provider("google_dns", {"default_cache_ttl_seconds": 1800, "region_hint": "us"})
    assert updated.default_cache_ttl_seconds == 1800
    assert updated.config_overrides["region_hint"] == "us"

    # Toggle off marks DISABLED; historical adapters remain clean
    reg.set_enabled("ripestat", False)
    assert reg.get_profile("ripestat").health_status == ProviderHealthState.DISABLED
    reg.set_enabled("ripestat", True)
    assert reg.get_profile("ripestat").health_status == ProviderHealthState.UNKNOWN


def test_stage40_all_23_operational_adapters_section27_contracts(tmp_path):
    svc = _make_isolated_service(tmp_path, "all_23.db")

    # Configure fake test credentials ONLY in isolated test vault
    for prof in svc.list_providers(operational_only=True):
        if prof.requires_credentials:
            if prof.provider_id == "censys":
                svc.set_credential("censys", {"api_id": "CID-TEST-1234", "api_secret": "CSEC-TEST-5678"})
            else:
                svc.set_credential(prof.provider_id, {"api_key": f"TESTKEY-{prof.provider_id.upper()}-987654"})

    observed_requests = {}

    def mock_fetcher(pid: str, req: ProviderHttpRequest, timeout_sec: float, max_bytes: int):
        observed_requests.setdefault(pid, []).append(req)
        payload = _MOCK_ADAPTER_RESPONSES[pid]
        body = payload if isinstance(payload, str) else json.dumps(payload)
        return 200, {"X-RateLimit-Remaining": "95"}, body

    for adapter in build_operational_adapters():
        pid = adapter.profile.provider_id
        qt = adapter.profile.supported_query_types[0]
        target = "93.184.216.34" if qt in (QueryType.IP_LOOKUP, QueryType.HOST_ASSETS) else "example.com"
        if qt == QueryType.ASN_LOOKUP:
            target = "93.184.216.34"
        sess = svc.enrich_target(
            target,
            query_type=qt,
            explicit_overrides={
                "selected_providers": pid,
                "enable_reputation_providers": True,
                "enable_reputation_queries": True,
                "enable_graph_integration": False,
                "max_pages": 1,
            },
            http_fetcher=mock_fetcher,
        )
        assert sess.status == "completed", f"Adapter {pid} failed: {sess.warnings}"
        assert pid in observed_requests
        req0 = observed_requests[pid][0]
        assert req0.url.startswith("https://")
        assert len(sess.executions) >= 1
        assert sess.executions[0].status == "completed"
        assert len(sess.results) >= 1 or pid in ("urlhaus", "threatfox")
        for r in sess.results:
            assert r.provider_id == pid
            assert r.api_version == adapter.profile.api_version
            assert r.normalized_entity
            assert len(r.attributes) >= 1

    # Verify paginated Shodan TECH_LOOKUP query accumulates multiple pages up to max_pages
    page_calls = {"n": 0}

    def paginated_fetcher(pid: str, req: ProviderHttpRequest, _t: float, _m: int):
        page_calls["n"] += 1
        return 200, {}, json.dumps({"has_more": page_calls["n"] < 3, "matches": [{"ip_str": f"93.184.216.{page_calls['n']}", "port": 443, "org": "Edgecast"}]})

    psess = svc.enrich_target(
        "example.com",
        query_type=QueryType.TECH_LOOKUP,
        explicit_overrides={
            "selected_providers": "shodan",
            "force_refresh": True,
            "enable_pagination": True,
            "max_pages": 3,
            "enable_graph_integration": False,
        },
        http_fetcher=paginated_fetcher,
    )
    assert page_calls["n"] == 3
    assert len(psess.results) == 3

    # Verify reference-only 5 profiles are catalogued without operational adapter leakage
    refs = build_reference_only_profiles()
    assert {r.provider_id for r in refs} == {"domaintools", "maxmind", "bgpview", "zoomeye", "fofa"}


def test_stage40_existing_stage_reuse_and_enrichment_engine_compat():
    reg = ExternalProviderRegistry()
    reused_ids = [p.provider_id for p in reg.list_profiles() if p.is_reused_existing]
    assert {"crtsh", "wayback", "commoncrawl", "urlscan", "alienvault_otx", "hackertarget", "threatminer", "rdap_org"}.issubset(
        set(reused_ids)
    )
    import asyncio

    out = asyncio.run(EnrichmentEngine().enrich_asset({"host": "example.com", "ip": "93.184.216.34"}))
    assert out["host"] == "example.com"


def test_stage40_vault_aes256gcm_rotation_deletion_env_and_key_loss(tmp_path, monkeypatch):
    key_file = tmp_path / "vault.key"
    repo = ExternalIntelRepository(db_url=f"sqlite:///{tmp_path / 'vault.db'}")
    vault = LocalSecretVault(key_file=key_file)
    reg = ExternalProviderRegistry()
    svc = ExternalIntelService(registry=reg, vault=vault, repository=repo)

    raw_secret = "VT-KEY-PLAIN-DO-NOT-LEAK-7788"
    ref1 = svc.set_credential("virustotal", {"api_key": raw_secret}, label="v1")
    assert ref1.masked_preview.startswith("VT-K")
    assert raw_secret not in ref1.masked_preview

    # Ensure SQLite row holds ciphertext ONLY and zero plaintext
    envs = repo.load_credential_envelopes()
    assert len(envs) == 1
    stored_ref, stored_env = envs[0]
    assert stored_env["ciphertext_b64"]
    assert raw_secret not in stored_env["ciphertext_b64"]

    # Rotation updates rotated_at without losing ID
    ref2 = svc.set_credential("virustotal", {"api_key": "VT-KEY-ROTATED-990011"}, label="v2")
    assert ref2.cred_ref_id == ref1.cred_ref_id
    assert ref2.rotated_at is not None

    # Key loss or wrong key raises SecretVaultKeyError with ZERO plaintext fallback
    wrong_vault = LocalSecretVault(key_file=tmp_path / "wrong.key")
    for cr, env in repo.load_credential_envelopes():
        wrong_vault.load_stored_envelope(cr, env)
    with pytest.raises(SecretVaultKeyError):
        wrong_vault.resolve_secret_fields("virustotal")

    # Wrong env override triggers authenticated decryption failure cleanly
    monkeypatch.setenv("RECONX_EXT_SECRET_KEY", "wrong-master-key-0123456789")
    with pytest.raises(SecretVaultKeyError):
        vault.resolve_secret_fields("virustotal")
    monkeypatch.delenv("RECONX_EXT_SECRET_KEY", raising=False)

    # Validation check returns safe summary without leaking secret
    val_res = svc.validate_credential("virustotal")
    assert val_res["valid"] is True
    assert "VT-KEY-ROTATED" not in json.dumps(val_res)

    # Delete removes from memory + SQLite
    assert svc.delete_credential("virustotal") is True
    assert repo.load_credential_envelopes() == []

    # Environment variable fallback resolves cleanly without persisting plaintext into DB
    monkeypatch.setenv("CENSYS_API_ID", "ENV-CENSYS-ID-11")
    monkeypatch.setenv("CENSYS_API_SECRET", "ENV-CENSYS-SECRET-22")
    fields, env_ref = vault.resolve_secret_fields("censys")
    assert fields == {"api_id": "ENV-CENSYS-ID-11", "api_secret": "ENV-CENSYS-SECRET-22"}
    assert env_ref.source_kind == "environment"
    assert repo.load_credential_envelopes() == []


def test_stage40_query_planner_dry_run_and_all_skip_reasons(tmp_path):
    svc = _make_isolated_service(tmp_path, "planner.db")
    calls = 0

    def forbid_fetcher(*args, **kwargs):
        nonlocal calls
        calls += 1
        return 200, {}, "{}"

    # 1. Dry-run guarantees zero outbound requests even when enrich_target is called with dry_run=True
    sess = svc.enrich_target(
        "example.com",
        query_type=QueryType.SUBDOMAIN_ENUM,
        profile="dry_run_audit_only",
        http_fetcher=forbid_fetcher,
    )
    assert sess.status == "dry_run"
    assert sess.dry_run is True
    assert calls == 0
    assert sess.plan is not None and sess.plan.expected_calls > 0

    # Verify skip reasons in dry-run items
    reasons = {it.provider_id: it.skip_reason for it in sess.plan.items if not it.selected}
    assert "securitytrails" in reasons and "credential" in reasons["securitytrails"].lower()
    plan_unsup, _, _, _ = svc.plan_query("example.com", query_type=QueryType.SUBDOMAIN_ENUM, explicit_overrides={"selected_providers": "certspotter"})
    assert plan_unsup.items[0].selected is False and "unsupported" in plan_unsup.items[0].skip_reason.lower()

    # Disabled & paused provider skip reasons
    svc.toggle_provider("hackertarget", False)
    svc.pause_provider_quota("threatminer", True)
    plan2, _, _, _ = svc.plan_query("example.com", query_type=QueryType.SUBDOMAIN_ENUM)
    by_id = {it.provider_id: it for it in plan2.items}
    assert by_id["hackertarget"].selected is False and "disabled" in by_id["hackertarget"].skip_reason.lower()
    assert by_id["threatminer"].selected is False and "paused" in by_id["threatminer"].skip_reason.lower()


def test_stage40_privacy_scope_and_public_submission_gating(tmp_path):
    svc = _make_isolated_service(tmp_path, "privacy.db")
    calls = []

    def mock_ok(pid, req, _t, _m):
        calls.append((pid, req.url))
        return 200, {}, '{"result": "ok", "uuid": "abc"}'

    # Private RFC1918, loopback, metadata IP & .internal / authenticated URLs blocked prior to transmission
    for bad_target in (
        "127.0.0.1",
        "10.0.0.5",
        "192.168.10.20",
        "169.254.169.254",
        "db.corp.internal",
        "staging.local",
        "https://user:secret@example.com/admin?token=123",
    ):
        sess = svc.enrich_target(bad_target, query_type=QueryType.DOMAIN_INFO, http_fetcher=mock_ok)
        assert sess.status == "blocked_by_scope"
        assert len(calls) == 0

    # Custom sensitive domain pattern exclusion
    sess_pat = svc.enrich_target(
        "secret-payroll.example.com",
        query_type=QueryType.DOMAIN_INFO,
        explicit_overrides={"sensitive_domain_patterns": "payroll,hr-internal"},
        http_fetcher=mock_ok,
    )
    assert sess_pat.status == "blocked_by_scope"
    assert len(calls) == 0

    # Public scan submission blocked unless BOTH enable_public_submissions AND public_submission_confirmed AND disclosure are True
    svc.set_credential("urlscan", {"api_key": "URLSCAN-KEY-12345"})
    sess_unconfirmed = svc.enrich_target(
        "example.com",
        query_type=QueryType.URL_SCAN_SUBMIT,
        explicit_overrides={"selected_providers": "urlscan", "enable_public_submissions": True, "public_submission_confirmed": False},
        http_fetcher=mock_ok,
    )
    assert sess_unconfirmed.config.enable_public_submissions is False
    assert len(calls) == 0

    sess_confirmed = svc.enrich_target(
        "example.com",
        query_type=QueryType.URL_SCAN_SUBMIT,
        explicit_overrides={
            "selected_providers": "urlscan",
            "enable_external_disclosure": True,
            "enable_public_submissions": True,
            "public_submission_confirmed": True,
        },
        http_fetcher=mock_ok,
    )
    assert sess_confirmed.status == "completed"
    assert len(calls) == 1


def test_stage40_cache_ttl_stale_fallback_invalidation_and_retention_purge(tmp_path):
    svc = _make_isolated_service(tmp_path, "cache.db")
    call_count = {"n": 0}
    should_fail = {"flag": False}

    def fetcher(pid, req, _t, _m):
        call_count["n"] += 1
        if should_fail["flag"]:
            return 503, {}, "Service Unavailable"
        return 200, {}, json.dumps(_MOCK_ADAPTER_RESPONSES["google_dns"])

    # 1. Populate cache (miss -> live)
    s1 = svc.enrich_target(
        "example.com",
        query_type=QueryType.DNS_LIVE,
        explicit_overrides={"selected_providers": "google_dns", "cache_duration_seconds": 300, "enable_graph_integration": False},
        http_fetcher=fetcher,
    )
    assert call_count["n"] == 1
    assert s1.results[0].cache_status == "miss"

    # 2. Immediate repeat hits cache -> ZERO network calls
    s2 = svc.enrich_target(
        "example.com",
        query_type=QueryType.DNS_LIVE,
        explicit_overrides={"selected_providers": "google_dns", "enable_graph_integration": False},
        http_fetcher=fetcher,
    )
    assert call_count["n"] == 1
    assert s2.executions[0].cache_hit is True
    assert s2.results[0].cache_status == "hit"

    # 3. Expire TTL (not past purge_after) and simulate provider outage -> stale-on-failure retained cleanly with conflict
    from datetime import datetime, timedelta, timezone

    past = datetime.now(timezone.utc) - timedelta(seconds=10)
    for entry in svc.cache._entries.values():
        entry.expires_at = past
        entry.purge_after = datetime.now(timezone.utc) + timedelta(hours=1)
    should_fail["flag"] = True

    s3 = svc.enrich_target(
        "example.com",
        query_type=QueryType.DNS_LIVE,
        explicit_overrides={"selected_providers": "google_dns", "retain_stale_on_failure": True, "enable_retries": False, "enable_graph_integration": False},
        http_fetcher=fetcher,
    )
    assert s3.results[0].cache_status == "stale"
    assert any(cf.conflict_kind == ConflictKind.STALE_PROVIDER_DATA for cf in s3.conflicts)

    # 4. Purge expired retention removes transient cache entry while preserving durable session history in DB!
    for entry in svc.cache._entries.values():
        entry.purge_after = past
    purged = svc.purge_cache()
    assert purged >= 1
    assert svc.list_cache() == []
    assert svc.get_session(s1.session_id) is not None  # Native history untouched!


def test_stage40_quota_429_401_no_retry_and_circuit_breaker(tmp_path):
    svc = _make_isolated_service(tmp_path, "quota.db")
    svc.set_credential("shodan", {"api_key": "SHODAN-BAD-KEY"})
    attempt_counts = {"shodan": 0, "google_dns": 0, "cloudflare_doh": 0}

    def mixed_fetcher(pid, req, _t, _m):
        attempt_counts[pid] = attempt_counts.get(pid, 0) + 1
        if pid == "shodan":
            return 401, {}, '{"error": "Unauthorized SHODAN-BAD-KEY"}'
        if pid == "cloudflare_doh":
            return 429, {"Retry-After": "120", "X-RateLimit-Remaining": "0"}, '{"error": "Too Many Requests"}'
        return 200, {"X-RateLimit-Remaining": "42"}, json.dumps(_MOCK_ADAPTER_RESPONSES["google_dns"])

    # Auth 401 MUST NOT retry
    s_auth = svc.enrich_target(
        "93.184.216.34",
        query_type=QueryType.HOST_ASSETS,
        explicit_overrides={"selected_providers": "shodan", "enable_retries": True, "max_retries": 3, "no_cost_retries_only": False, "enable_graph_integration": False},
        http_fetcher=mixed_fetcher,
    )
    assert attempt_counts["shodan"] == 1
    assert s_auth.executions[0].status == "auth_failed"
    assert svc.get_provider("shodan").health_status == ProviderHealthState.AUTHENTICATION_FAILED
    assert "SHODAN-BAD-KEY" not in (s_auth.executions[0].error_message or "")

    # Partial failure across google_dns (200) vs cloudflare_doh (429) isolates failure & retains healthy data
    s_partial = svc.enrich_target(
        "example.com",
        query_type=QueryType.DNS_LIVE,
        explicit_overrides={"selected_providers": "google_dns,cloudflare_doh", "enable_retries": False, "enable_graph_integration": False},
        http_fetcher=mixed_fetcher,
    )
    assert s_partial.status == "partial"
    assert len(s_partial.results) >= 1 and all(r.provider_id == "google_dns" for r in s_partial.results)
    cf_q = svc.quota_mgr.get_status("cloudflare_doh")
    assert cf_q.exhausted is True and cf_q.cooldown_until is not None

    # Repeated 5xx opens circuit breaker
    def always_500(pid, req, _t, _m):
        return 503, {}, "Gateway down"

    for _ in range(3):
        svc.enrich_target(
            "example.com",
            query_type=QueryType.DNS_LIVE,
            explicit_overrides={"selected_providers": "google_dns", "force_refresh": True, "enable_retries": False, "enable_circuit_breaker": True, "enable_graph_integration": False},
            http_fetcher=always_500,
        )
    assert svc.quota_mgr.get_status("google_dns").circuit_state == CircuitState.OPEN


def test_stage40_cross_stage_correlation_conflicts_history_and_stage22_graph(tmp_path):
    svc = _make_isolated_service(tmp_path, "correlate.db")
    svc.set_credential("virustotal", {"api_key": "VT-CORR-KEY-123"})
    svc.set_credential("ipinfo", {"api_key": "IPINFO-KEY-123"})
    svc.set_credential("censys", {"api_id": "C-ID-1", "api_secret": "C-SEC-1"})

    def corr_fetcher(pid, req, _t, _m):
        if pid == "crtsh":
            return 200, {}, json.dumps([{"name_value": "sub.example.com\nnew-ext.example.com", "issuer_name": "DigiCert"}])
        if pid == "ipinfo":
            return 200, {}, json.dumps({"ip": "93.184.216.34", "org": "AS15133 Edgecast", "country": "US"})
        if pid == "ripestat":
            return 200, {}, json.dumps({"status": "ok", "data": {"asns": [99999], "holder": "Other-AS", "prefix": "93.184.216.0/24"}})
        if pid == "virustotal":
            return 200, {}, json.dumps({"data": {"attributes": {"last_analysis_stats": {"malicious": 3, "harmless": 50}, "reputation": -10}}})
        if pid == "alienvault_otx":
            return 200, {}, json.dumps({"pulse_info": {"count": 0}, "passive_dns": []})
        return 200, {}, json.dumps(_MOCK_ADAPTER_RESPONSES.get(pid, {}))

    native_ctx = {
        "native_subdomains": ["sub.example.com"],
        "native_ips": ["93.184.216.34"],
        "native_asns": ["AS13335"],
        "native_techs": {"nginx": "1.24.0"},
        "native_infra_providers": ["Cloudflare"],
    }

    s1 = svc.enrich_target(
        "example.com",
        query_type=QueryType.CT_LOGS,
        explicit_overrides={"selected_providers": "crtsh", "enable_graph_integration": True},
        native_context=native_ctx,
        http_fetcher=corr_fetcher,
    )
    assert len(s1.correlations) >= 2
    states = {c.agreement_state for c in s1.correlations}
    assert "corroborated" in states and "enriched_new" in states

    # IP/ASN disagreement (AS15133 vs AS99999 vs local AS13335) + reputation disagreement
    s_ip = svc.enrich_target(
        "93.184.216.34",
        query_type=QueryType.ASN_LOOKUP,
        explicit_overrides={"selected_providers": "ipinfo,ripestat", "enable_graph_integration": False},
        native_context=native_ctx,
        http_fetcher=corr_fetcher,
    )
    assert any(cf.conflict_kind == ConflictKind.OWNERSHIP_DISAGREEMENT for cf in s_ip.conflicts)
    assert any(cf.conflict_kind == ConflictKind.LOCAL_VS_PROVIDER_DISAGREEMENT for cf in s_ip.conflicts)

    s_rep = svc.enrich_target(
        "example.com",
        query_type=QueryType.REPUTATION,
        explicit_overrides={"selected_providers": "virustotal,alienvault_otx", "enable_reputation_providers": True, "enable_reputation_queries": True, "enable_graph_integration": False},
        http_fetcher=corr_fetcher,
    )
    assert any(cf.conflict_kind in (ConflictKind.PROVIDER_DISAGREEMENT, ConflictKind.CONFIDENCE_DISAGREEMENT) for cf in s_rep.conflicts)

    # Historical diff between s1 and an evolved s2
    def evolved_crtsh(pid, req, _t, _m):
        return 200, {}, json.dumps([{"name_value": "sub.example.com\nevolved-api.example.com", "issuer_name": "DigiCert"}])

    s2 = svc.enrich_target(
        "example.com",
        query_type=QueryType.CT_LOGS,
        explicit_overrides={"selected_providers": "crtsh", "force_refresh": True, "enable_graph_integration": False},
        native_context=native_ctx,
        http_fetcher=evolved_crtsh,
    )
    diff = svc.diff_sessions(s1.session_id, s2.session_id)
    assert diff.total_changes >= 2
    assert diff.newly_observed_count >= 1 and diff.no_longer_observed_count >= 1


def test_stage40_complete_75_parameter_parity_and_mandatory_guards():
    schema = get_stage40_parameter_schema()
    assert schema is not None
    assert "external_intel" in parameter_registry.list_subsystem_schemas()
    assert schema.total_parameters == 75
    assert schema.boolean_count == 53
    assert schema.non_boolean_count == 22

    # Every boolean preserves NOT_PROVIDED / INHERITED_DEFAULT, EXPLICITLY_ON, EXPLICITLY_OFF
    for pid, pdef in schema.parameters.items():
        if pdef.param_type != ParameterType.BOOLEAN:
            continue
        _, fl_on, _ = resolve_stage40_config(explicit_overrides={pid: True})
        assert fl_on[pid].value is True
        assert fl_on[pid].source == ConfigValueSource.EXPLICITLY_ON

        _, fl_off, warns = resolve_stage40_config(explicit_overrides={pid: False})
        if pid in MANDATORY_PRIVACY_AND_SAFETY_GUARDS:
            assert fl_off[pid].value is True
            assert len(warns) >= 1
        else:
            assert fl_off[pid].value is False
            assert fl_off[pid].source == ConfigValueSource.EXPLICITLY_OFF

    # Every schema flag must exist in Dashboard V2 TOOL_PARAMETER_CATALOG['external_intel']
    dash_html = (Path(__file__).resolve().parents[2] / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html").read_text(encoding="utf-8")
    m = re.search(r"const TOOL_PARAMETER_CATALOG = (\{.*?\});\s*$", dash_html, flags=re.MULTILINE)
    assert m is not None
    cat = json.loads(m.group(1))
    assert "external_intel" in cat
    dash_ids = {p["id"] for p in cat["external_intel"]["parameters"]}
    assert dash_ids == {f"external_intel.{k}" for k in schema.parameters}


def test_stage40_cli_all_commands_and_json_cleanliness(tmp_path):
    svc = _make_isolated_service(tmp_path, "cli.db")
    runner = CliRunner()
    mock_file = tmp_path / "mock.json"
    mock_file.write_text(json.dumps({"google_dns": {"status": 200, "body": _MOCK_ADAPTER_RESPONSES["google_dns"]}}))

    with patch("reconx.cli.external_intel.external_intel_service", svc):
        r_prof = runner.invoke(cli_app, ["external-intel", "profiles", "--json-out"])
        assert r_prof.exit_code == 0 and "passive_keyless_public" in r_prof.output
        assert len(json.loads(r_prof.output)["profiles"]) == len(STAGE40_PROFILES)

        r_prov = runner.invoke(cli_app, ["ext", "providers", "--json-out"])
        assert r_prov.exit_code == 0 and len(json.loads(r_prov.output)) == 28

        r_cred = runner.invoke(cli_app, ["external-intel", "cred-set", "virustotal", "--value", "CLI-SECRET-ABC-9999", "--json-out"])
        assert r_cred.exit_code == 0
        assert "CLI-SECRET-ABC-9999" not in r_cred.output
        assert json.loads(r_cred.output)["configured"] is True

        r_plan = runner.invoke(cli_app, ["external-intel", "plan", "-t", "example.com", "-q", "dns_live", "--json-out"])
        assert r_plan.exit_code == 0
        assert json.loads(r_plan.output)["plan"]["dry_run"] is True

        r_enr = runner.invoke(
            cli_app,
            ["external-intel", "enrich", "-t", "example.com", "-q", "dns_live", "--providers", "google_dns", "--http-mock-json", str(mock_file), "--json-out"],
        )
        assert r_enr.exit_code == 0
        sess_json = json.loads(r_enr.output)
        sid = sess_json["session_id"]
        assert sess_json["summary_counts"]["total_results"] >= 1

        exp_out = tmp_path / "report.json"
        r_exp = runner.invoke(cli_app, ["external-intel", "export", sid, "--fmt", "json", "--out", str(exp_out)])
        assert r_exp.exit_code == 0 and exp_out.exists()
        assert "CLI-SECRET-ABC-9999" not in exp_out.read_text(encoding="utf-8")


def test_stage40_rest_api_auth_routes_and_dashboard_v2(tmp_path, monkeypatch):
    monkeypatch.setenv("RECONX_DEV_AUTO_LOGIN", "false")
    svc = _make_isolated_service(tmp_path, "api.db")
    mock_user = SimpleNamespace(id=1, username="operator_test", role="admin", is_active=True)
    client = TestClient(fastapi_app)

    # Unauthenticated calls fail cleanly with 401
    assert client.get("/api/v1/external-intel/providers").status_code == 401
    assert client.get("/api/v1/external-intel/credentials").status_code == 401
    assert client.post("/api/v1/external-intel/credentials/virustotal", json={"fields": {"api_key": "abc"}}).status_code == 401

    fastapi_app.dependency_overrides[get_current_user] = lambda: mock_user
    fastapi_app.dependency_overrides[require_operator] = lambda: mock_user
    try:
        with patch("reconx.api.routes.external_intel.external_intel_service", svc):
            assert client.get("/api/v1/external-intel/profiles").json()["schema_summary"]["total_parameters"] == 75
            assert client.get("/api/v1/external-intel/providers").json()["total"] == 28

            # Setting credential NEVER returns raw secret or ciphertext
            secret_token = "API-VT-TOKEN-DO-NOT-ECHO-4321"
            r_set = client.post("/api/v1/external-intel/credentials/virustotal", json={"fields": {"api_key": secret_token}})
            assert r_set.status_code == 200
            assert secret_token not in r_set.text
            assert "ciphertext_b64" not in r_set.text
            assert r_set.json()["secret_returned"] is False

            r_list = client.get("/api/v1/external-intel/credentials")
            assert r_list.status_code == 200 and secret_token not in r_list.text

            # Reject secret fields in configure endpoint
            r_bad_cfg = client.post("/api/v1/external-intel/providers/virustotal/configure", json={"overrides": {"api_key": "bad"}})
            assert r_bad_cfg.status_code == 400

            # Dry-run plan works cleanly without outbound calls
            r_plan = client.post("/api/v1/external-intel/plan", json={"target": "example.com", "query_type": "dns_live"})
            assert r_plan.status_code == 200 and r_plan.json()["plan"]["dry_run"] is True

            # Export returns X-Content-Type-Options: nosniff
            sess = svc.enrich_target(
                "example.com",
                query_type=QueryType.DNS_LIVE,
                explicit_overrides={"selected_providers": "google_dns", "enable_graph_integration": False},
                http_fetcher=lambda pid, req, t, m: (200, {}, json.dumps(_MOCK_ADAPTER_RESPONSES["google_dns"])),
            )
            r_exp = client.get(f"/api/v1/external-intel/sessions/{sess.session_id}/export?fmt=html")
            assert r_exp.status_code == 200
            assert r_exp.headers.get("X-Content-Type-Options") == "nosniff"
            assert secret_token not in r_exp.text
    finally:
        fastapi_app.dependency_overrides.clear()

    # Dashboard V2 verification + JS syntax check
    dash_path = Path(__file__).resolve().parents[2] / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html"
    dash_html = dash_path.read_text(encoding="utf-8")
    for marker in (
        "stage40ExtIntelSection",
        "External Intel Hub (Stage 40)",
        "external_intel.block_credential_leakage",
        "stage40ConfirmPublicSubmit",
        "previewStage40Plan",
        "runStage40Enrichment",
        "stage40SaveCredential",
        "/api/v1/external-intel/credentials/",
    ):
        assert marker in dash_html

    scripts = "\n".join(re.findall(r"<script[^>]*>(.*?)</script>", dash_html, flags=re.DOTALL | re.IGNORECASE))
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as tf:
        tf.write(scripts)
        js_tmp = tf.name
    try:
        proc = subprocess.run(["node", "--check", js_tmp], capture_output=True, text=True)
        assert proc.returncode == 0, proc.stderr
    finally:
        Path(js_tmp).unlink(missing_ok=True)
