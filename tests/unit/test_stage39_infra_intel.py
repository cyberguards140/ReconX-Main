"""
ReconX Stage 39 — Comprehensive Functional, Multi-Stage Correlation, WAF/CDN/Proxy/Hosting,
Parameter Parity, CLI, Authenticated API & Dashboard V2 Tests.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from typer.testing import CliRunner

from reconx.api.dependencies import get_current_user, require_operator
from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.certificates.models import (
    CertificateDossier,
    CertificateRecord,
    SANEntry,
    SANType,
)
from reconx.core.dns.models import (
    CNAMEChain,
    CNAMELink,
    DNSDossier,
    DNSRecordType,
    NormalizedDNSRecord,
)
from reconx.core.http.models import (
    CookieMetadata,
    HttpHeaderObservation,
    HttpMethod,
    HttpResponseObservation,
    HttpStatusClass,
    RedirectChain,
    ResponseCategory,
)
from reconx.core.infra_intel.catalogue import (
    MANDATORY_SAFETY_GUARDS,
    STAGE39_PROFILES,
    get_stage39_parameter_schema,
    resolve_stage39_config,
)
from reconx.core.infra_intel.models import (
    ConfigValueSource,
    InfraCategory,
    InfraChangeType,
    InfraConfidenceBand,
    InfraEvidenceSource,
    OriginEdgeState,
    OverrideAction,
    WafDetectionState,
)
from reconx.core.infra_intel.persistence import InfraIntelRepository
from reconx.core.infra_intel.service import InfraIntelService, infra_intel_service
from reconx.core.network.models import (
    ASNInfo,
    CIDRInfo,
    IPGeolocationInfo,
    IPNetworkDossier,
    IPScopeCategory,
    IPVersion,
    NetworkProviderInfo,
    NetworkProviderType,
    NormalizedIPAddress,
    RDAPNetworkInfo,
)
from reconx.core.parameters.registry import parameter_registry
from reconx.core.services.models import (
    RecognitionMethod,
    ServiceConfidence,
    ServiceObservation,
    ServiceState,
)
from reconx.core.tech_intel.service import tech_intel_service
from reconx.core.tls.models import ALPNResult, TLSObservation
from reconx.core.topology.models import TopologyRelationshipType
from reconx.core.versions.models import (
    NormalizedVersion,
    ServiceVersionObservation,
    VersionDisclosureState,
)


def _sqlite_svc(tmp_path: Path, db_name: str = "stage39_test.db") -> InfraIntelService:
    eng = create_engine(f"sqlite:///{tmp_path / db_name}")

    @event.listens_for(eng, "connect")
    def _fk(dbapi_conn, _rec):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    svc = InfraIntelService()
    svc._repo = InfraIntelRepository(engine=eng)
    return svc


def test_stage39_parameter_schema_profiles_tristate_and_mandatory_guards():
    schema = parameter_registry.get_schema("infra_intel")
    assert schema is not None
    assert schema.total_parameters == 63
    assert schema.boolean_count == 38
    assert schema.non_boolean_count == 25
    assert schema.supported_count == 63
    assert set(STAGE39_PROFILES.keys()) == {
        "passive_standard",
        "cdn_and_edge_audit",
        "waf_posture_passive",
        "hosting_and_origin_boundary",
        "strict_multi_source_only",
        "bounded_active_optin",
    }

    # Verify every configurable boolean toggles cleanly between ON and OFF
    bool_keys = [k for k, p in schema.parameters.items() if p.param_type.value == "boolean"]
    configurable_bools = [k for k in bool_keys if k not in MANDATORY_SAFETY_GUARDS]
    assert len(bool_keys) == 38
    assert len(MANDATORY_SAFETY_GUARDS) == 6
    assert len(configurable_bools) == 32

    for key in configurable_bools:
        if key == "enable_optional_validation":
            cfg_on, flags_on, _ = resolve_stage39_config(
                explicit_overrides={"enable_optional_validation": True, "validation_scope_approved": True}
            )
            assert cfg_on.enable_optional_validation is True
            assert flags_on[key].source == ConfigValueSource.EXPLICITLY_ON
        else:
            cfg_on, flags_on, _ = resolve_stage39_config(explicit_overrides={key: True})
            assert getattr(cfg_on, key) is True
            assert flags_on[key].source == ConfigValueSource.EXPLICITLY_ON

        cfg_off, flags_off, _ = resolve_stage39_config(explicit_overrides={key: False})
        assert getattr(cfg_off, key) is False
        assert flags_off[key].source == ConfigValueSource.EXPLICITLY_OFF

    # Opt-in validation MUST stay OFF unless scope approval is ALSO True
    cfg_no_scope, _, warns = resolve_stage39_config(
        explicit_overrides={"enable_optional_validation": True, "validation_scope_approved": False}
    )
    assert cfg_no_scope.enable_optional_validation is False
    assert any("validation_scope_approved" in w for w in warns)

    # Mandatory safety/privacy guards CANNOT be disabled
    for guard in MANDATORY_SAFETY_GUARDS:
        cfg_g, flags_g, warns_g = resolve_stage39_config(explicit_overrides={guard: False})
        assert getattr(cfg_g, guard) is True
        assert flags_g[guard].source == ConfigValueSource.EXPLICITLY_ON
        assert len(warns_g) >= 1


def test_stage39_master_toggle_off_and_bounded_cancellation(tmp_path):
    svc = _sqlite_svc(tmp_path, "toggle_cancel.db")
    disabled = svc.analyze_infrastructure(
        "disabled.example.com",
        explicit_overrides={"enable_infra_intelligence": False},
        raw_http_responses=[{"url": "https://disabled.example.com/", "headers": {"Server": "cloudflare"}}],
    )
    assert disabled.status == "disabled"
    assert disabled.classifications == []

    # Pre-cancelled session honored cleanly
    pre_id = "infra-precancelled"
    svc._cancelled.add(pre_id)
    cancelled = svc.analyze_infrastructure("cancel.example.com", session_id=pre_id)
    assert cancelled.cancelled is True
    assert cancelled.status == "cancelled"


def test_stage39_dns_cname_loop_and_multi_cdn_waf_separation(tmp_path):
    svc = _sqlite_svc(tmp_path, "cdn_waf.db")
    sess = svc.analyze_infrastructure(
        "edge.example.com",
        raw_dns_records=[
            {
                "domain": "cdn-nowaf.edge.example.com",
                "cnames": [
                    {"source": "cdn-nowaf.edge.example.com", "target": "d111111abcdef8.cloudfront.net", "ttl": 60}
                ],
                "ns": ["ns-101.awsdns-12.com"],
                "a": ["13.32.10.5", "13.32.10.6"],
            },
            {
                "domain": "waf-prod.edge.example.com",
                "cnames": [
                    {"source": "waf-prod.edge.example.com", "target": "waf-prod.edge.example.com.cdn.cloudflare.net", "ttl": 300}
                ],
                "a": ["104.16.132.229"],
            },
            {
                "domain": "loop.edge.example.com",
                "cnames": [
                    {"source": "loop.edge.example.com", "target": "hop1.edge.example.com", "ttl": 60},
                    {"source": "hop1.edge.example.com", "target": "loop.edge.example.com", "ttl": 60},
                ],
            },
        ],
        raw_http_responses=[
            {
                "url": "https://cdn-nowaf.edge.example.com/",
                "headers": {"Via": "1.1 abcdef.cloudfront.net (CloudFront)", "X-Cache": "Hit from cloudfront"},
                "cookies": [],
            },
            {
                "url": "https://waf-prod.edge.example.com/",
                "status_code": 403,
                "headers": {"Server": "cloudflare", "CF-Ray": "8a1b2c-IAD", "CF-Cache-Status": "HIT"},
                "cookies": ["__cf_bm=secretCookieValShouldNotAppear"],
                "body": "Attention Required! Cloudflare blocked this request.",
            },
            {
                "url": "https://fastly.edge.example.com/",
                "headers": {"X-Served-By": "cache-iad-kjyo7100021-IAD", "X-Cache": "HIT", "Fastly-Debug-Digest": "abc123"},
            },
            {
                "url": "https://imperva.edge.example.com/",
                "headers": {"X-CDN": "Imperva", "X-Iinfo": "8-123456-123457"},
                "cookies": ["incap_ses_123=secretVal", "visid_incap_123=secretVal2"],
            },
        ],
    )

    # Loop detection warning + bounded chain
    assert any("CNAME loop detected" in w for w in sess.warnings)
    loop_chain = next(d for d in sess.dns_chains if d.domain == "loop.edge.example.com")
    assert loop_chain.has_loop is True

    # CloudFront CDN-without-WAF explicitly represented as cdn_detected_waf_unknown
    cf_cdn = [c for c in sess.classifications if c.domain == "cdn-nowaf.edge.example.com" and c.infra_role == InfraCategory.CDN]
    assert cf_cdn
    assert cf_cdn[0].provider_id == "amazon_cloudfront"
    assert cf_cdn[0].waf_state == WafDetectionState.CDN_DETECTED_WAF_UNKNOWN
    assert cf_cdn[0].origin_edge_state == OriginEdgeState.EDGE_STRONGLY_INDICATED

    # Load balancer multi-IP signal emitted cleanly
    lbs = [c for c in sess.classifications if c.domain == "cdn-nowaf.edge.example.com" and c.infra_role == InfraCategory.LOAD_BALANCER]
    assert lbs

    # Cloudflare WAF product & Imperva WAF separated cleanly, plus cookie value redacted!
    waf_roles = [c for c in sess.classifications if c.infra_role == InfraCategory.WAF]
    assert any(w.provider_id == "cloudflare_waf" for w in waf_roles)
    assert any(w.provider_id == "imperva_waf" for w in waf_roles)
    exported_json = svc.export_session(sess.session_id, fmt="json")
    assert "secretCookieValShouldNotAppear" not in exported_json
    assert "secretVal2" not in exported_json


def test_stage39_multi_stage_reuse_and_conservative_origin_edge(tmp_path):
    svc = _sqlite_svc(tmp_path, "multi_stage.db")
    now = datetime.now(timezone.utc)

    # Stage 12-13 DNS Dossier
    dns_dos = DNSDossier(
        target="app.corp.example",
        root_domain="corp.example",
        records_by_type={
            "A": [NormalizedDNSRecord(record_id="r1", query_name="app.corp.example", normalized_domain="app.corp.example", record_type=DNSRecordType.A, record_value="104.16.132.229", ttl=300)],
            "CNAME": [NormalizedDNSRecord(record_id="r2", query_name="app.corp.example", normalized_domain="app.corp.example", record_type=DNSRecordType.CNAME, record_value="app.corp.example.cdn.cloudflare.net", ttl=300)],
            "NS": [NormalizedDNSRecord(record_id="r3", query_name="app.corp.example", normalized_domain="app.corp.example", record_type=DNSRecordType.NS, record_value="ns1.cloudflare.com", ttl=3600)],
        },
        cname_chain=CNAMEChain(
            initial_hostname="app.corp.example",
            final_target="app.corp.example.cdn.cloudflare.net",
            chain=[CNAMELink(source="app.corp.example", target="app.corp.example.cdn.cloudflare.net", ttl=300)],
            depth=1,
        ),
    )

    # Stage 14 IPNetworkDossier for both Cloudflare edge & Hetzner known origin
    edge_net = IPNetworkDossier(
        ip_info=NormalizedIPAddress(raw_input="104.16.132.229", canonical_ip="104.16.132.229", version=IPVersion.IPV4),
        asn_info=ASNInfo(asn=13335, org_name="Cloudflare, Inc.", as_name="CLOUDFLARENET"),
        cidr_info=CIDRInfo(cidr="104.16.0.0/13", version=IPVersion.IPV4, network_address="104.16.0.0", netmask="255.248.0.0", prefix_length=13, total_addresses=524288),
        rdap_info=RDAPNetworkInfo(handle="CLOUD14", name="CLOUDFLARENET", start_address="104.16.0.0", end_address="104.31.255.255", org_name="Cloudflare, Inc."),
        provider_info=NetworkProviderInfo(provider_type=NetworkProviderType.CDN_PROVIDER, provider_name="Cloudflare"),
        geo_info=IPGeolocationInfo(ip="104.16.132.229", country_code="US"),
        associated_domains=["app.corp.example"],
    )
    origin_net = IPNetworkDossier(
        ip_info=NormalizedIPAddress(raw_input="203.0.113.50", canonical_ip="203.0.113.50", version=IPVersion.IPV4),
        asn_info=ASNInfo(asn=24940, org_name="Hetzner Online GmbH", as_name="HETZNER-AS"),
        cidr_info=CIDRInfo(cidr="203.0.113.0/24", version=IPVersion.IPV4, network_address="203.0.113.0", netmask="255.255.255.0", prefix_length=24, total_addresses=256),
        provider_info=NetworkProviderInfo(provider_type=NetworkProviderType.HOSTING_PROVIDER, provider_name="Hetzner Online"),
        associated_domains=["origin.corp.example"],
    )

    # Stages 17 & 21 TLS Observation
    cert = CertificateRecord(
        fingerprint_sha256="ab" * 32,
        serial_number="012345",
        subject_dn="CN=sni.cloudflaressl.com",
        subject_cn="sni.cloudflaressl.com",
        issuer_dn="CN=Google Trust Services WE1, O=Cloudflare, Inc.",
        issuer_cn="Google Trust Services WE1",
        issuer_org="Cloudflare, Inc.",
        not_before=now,
        not_after=now,
        san_entries=[
            SANEntry(value=f"tenant{i}.shared.example", normalized_value=f"tenant{i}.shared.example", san_type=SANType.DNS)
            for i in range(15)
        ],
    )
    tls_obs = TLSObservation(
        observation_id="tls-obs-1",
        target_host="app.corp.example",
        target_ip="104.16.132.229",
        port=443,
        negotiated_protocol="TLSv1.3",
        negotiated_cipher="TLS_AES_128_GCM_SHA256",
        alpn_result=ALPNResult(negotiated="h2"),
        leaf_certificate=cert,
    )

    # Stage 19-20 Service & Version + Stage 24 HttpObservation
    svc_obs = ServiceObservation(
        asset_id="service:203.0.113.50:443/tcp",
        target="origin.corp.example",
        hostname="origin.corp.example",
        canonical_ip="203.0.113.50",
        port=443,
        product="Envoy",
        detection_method=RecognitionMethod.BANNER_PARSED,
        state=ServiceState.IDENTIFIED,
        confidence=ServiceConfidence.HIGH,
        execution_id="exec-s19",
    )
    ver_obs = ServiceVersionObservation(
        asset_id="version:203.0.113.50:443/tcp",
        target="origin.corp.example",
        canonical_ip="203.0.113.50",
        port=443,
        product="nginx",
        original_version="1.24.0",
        normalized_version=NormalizedVersion(raw_version="1.24.0", major=1, minor=24, patch=0, is_semantic=True, formatted="1.24.0"),
        disclosure_state=VersionDisclosureState.EXPLICIT,
        execution_id="exec-s20",
    )
    http_obs = HttpResponseObservation(
        observation_id="http-obs-1",
        target="app.corp.example",
        requested_url="https://app.corp.example/",
        final_url="https://app.corp.example/",
        method=HttpMethod.GET,
        status_code=200,
        status_class=HttpStatusClass.SUCCESS,
        response_category=ResponseCategory.SUCCESSFUL_RESPONSE,
        redirect_chain=RedirectChain(initial_url="https://app.corp.example/", final_url="https://app.corp.example/"),
        headers={"Server": "cloudflare", "CF-Ray": "888-FRA", "Via": "1.1 envoy"},
        header_observations=[HttpHeaderObservation(name="x-envoy-upstream-service-time", original_name="X-Envoy-Upstream-Service-Time", value="12")],
        cookies=[CookieMetadata(name="__cflb", raw_value_masked="[REDACTED]", is_redacted=True)],
    )

    # Pre-seed Stage 38 session to verify reuse WITHOUT duplicating Stage 38 tech detections
    s38 = tech_intel_service.build_technology_inventory(
        "app.corp.example",
        raw_http_responses=[{"url": "https://app.corp.example/", "headers": {"Server": "cloudflare", "Via": "1.1 envoy"}}],
    )

    sess = svc.analyze_infrastructure(
        "corp.example",
        dns_dossiers=[dns_dos],
        network_dossiers=[edge_net, origin_net],
        http_observations=[http_obs],
        certificate_dossiers=[CertificateDossier(target="app.corp.example", active_certificate=cert)],
        tls_observations=[tls_obs],
        service_observations=[svc_obs],
        version_observations=[ver_obs],
        stage38_session_id=s38.session_id,
        known_origin_ips=["203.0.113.50"],
    )

    roles = {(c.domain, c.provider_id, c.infra_role) for c in sess.classifications}
    assert ("app.corp.example", "cloudflare_cdn", InfraCategory.CDN) in roles
    assert ("app.corp.example", "envoy", InfraCategory.REVERSE_PROXY) in roles
    assert ("origin.corp.example", "hetzner", InfraCategory.HOSTING_PROVIDER) in roles
    assert ("origin.corp.example", "nginx_proxy", InfraCategory.REVERSE_PROXY) in roles

    # Multi-source Cloudflare CDN receives CONFIRMED_MULTI_SOURCE
    cf_rec = next(c for c in sess.classifications if c.provider_id == "cloudflare_cdn")
    assert cf_rec.confidence_band == InfraConfidenceBand.CONFIRMED_MULTI_SOURCE
    assert cf_rec.origin_edge_state == OriginEdgeState.EDGE_STRONGLY_INDICATED
    assert len(cf_rec.evidence_sources) >= 3

    # Explicitly known origin stays ORIGIN_EXPLICITLY_KNOWN
    hetzner_rec = next(c for c in sess.classifications if c.provider_id == "hetzner")
    assert hetzner_rec.origin_edge_state == OriginEdgeState.ORIGIN_EXPLICITLY_KNOWN

    # TLS shared edge flag captured cleanly
    assert any(t.shared_edge_cert and t.matched_provider_id == "cloudflare_cdn" for t in sess.tls_correlations)

    # Stage 22 Graph projection & bounded neighborhood query
    g = svc.get_graph_view(sess.session_id)
    assert len(g["nodes"]) >= 3
    assert len(g["edges"]) >= 2
    assert len(list(TopologyRelationshipType)) == 37


def test_stage39_conflicts_overrides_optin_validation_and_history_diff(tmp_path):
    svc = _sqlite_svc(tmp_path, "conflicts_history.db")

    # Conflicting CDN headers (Cloudflare vs Fastly) + spoofable header signal
    s1 = svc.analyze_infrastructure(
        "drift.example.com",
        raw_dns_records=[
            {
                "domain": "api.drift.example.com",
                "cnames": [{"source": "api.drift.example.com", "target": "d99.cloudfront.net", "ttl": 60}],
                "a": ["13.32.0.10"],
            }
        ],
        raw_http_responses=[
            {
                "url": "https://api.drift.example.com/",
                "headers": {
                    "CF-Ray": "8a1-IAD",
                    "X-Served-By": "cache-iad-kjyo7100021-IAD",
                    "X-Cache": "HIT",
                    "Server": "nginx/1.24.0",
                },
            }
        ],
    )
    assert any(cf.conflict_kind.value == "provider_contradiction" for cf in s1.conflicts)

    # Overrides preserve evidence while reflecting analyst decision
    cf_target = next(c for c in s1.classifications if c.domain == "api.drift.example.com")
    ov = svc.add_override(
        session_id=s1.session_id,
        classification_id=cf_target.classification_id,
        action=OverrideAction.REJECT_CLASSIFICATION,
        reason="Origin spoofed edge header during migration",
    )
    assert ov.action == OverrideAction.REJECT_CLASSIFICATION
    visible = svc.query_classifications(s1.session_id, include_false_positives=False)
    assert all(c.classification_id != cf_target.classification_id for c in visible)
    with_fp = svc.query_classifications(s1.session_id, include_false_positives=True)
    assert any(c.classification_id == cf_target.classification_id and c.is_false_positive for c in with_fp)

    # Opt-in validation ONLY fires when both enable_optional_validation=True AND validation_scope_approved=True
    called_methods = []

    def fake_fetcher(url: str, method: str, timeout: float, max_bytes: int):
        called_methods.append((url, method))
        return {"url": url, "status_code": 200, "headers": {"Server": "cloudflare", "CF-Ray": "999-SJC"}, "cookies": []}

    s_passive = svc.analyze_infrastructure("public.example.org", validation_fetcher=fake_fetcher)
    assert called_methods == []

    s2 = svc.analyze_infrastructure(
        "drift.example.com",
        profile="bounded_active_optin",
        validation_fetcher=fake_fetcher,
        raw_dns_records=[
            {
                "domain": "api.drift.example.com",
                "cnames": [{"source": "api.drift.example.com", "target": "dual.sni.global.fastly.net", "ttl": 60}],
                "a": ["151.101.1.69"],
            }
        ],
        raw_ip_asn_records=[
            {"domain": "api.drift.example.com", "ip": "151.101.1.69", "asn": 54113, "as_org": "Fastly, Inc."}
        ],
    )
    assert called_methods == [("https://drift.example.com/", "HEAD")]

    # Temporal snapshot diff tracks provider, IP, ASN & CNAME chain changes
    diff = svc.compare_snapshots(s1.snapshots[0].snapshot_id, s2.snapshots[0].snapshot_id)
    assert diff.total_changes >= 2
    change_types = {ch.change_type for ch in diff.changes}
    assert InfraChangeType.IP_CHANGED in change_types or InfraChangeType.PROVIDER_CHANGED in change_types


def test_stage39_cli_authenticated_api_and_dashboard_v2(tmp_path):
    runner = CliRunner()
    dns_file = tmp_path / "dns.json"
    asn_file = tmp_path / "asn.json"
    http_file = tmp_path / "http.json"
    out_csv = tmp_path / "stage39_report.csv"

    dns_file.write_text(json.dumps([{"domain": "cli39.example.com", "cnames": ["cli39.example.com.cdn.cloudflare.net"], "a": ["104.16.132.229"]}]), encoding="utf-8")
    asn_file.write_text(json.dumps([{"domain": "cli39.example.com", "ip": "104.16.132.229", "asn": 13335, "as_org": "Cloudflare, Inc."}]), encoding="utf-8")
    http_file.write_text(json.dumps([{"url": "https://cli39.example.com/", "headers": {"Server": "cloudflare", "CF-Ray": "cli1-ORD", "Authorization": "Bearer secretTokenCLI999"}, "cookies": ["__cf_bm=secretCookieCLI"]}]), encoding="utf-8")

    r_prof = runner.invoke(cli_app, ["infra-intel", "profiles", "--json-out"])
    assert r_prof.exit_code == 0, r_prof.stdout
    assert json.loads(r_prof.stdout)["schema_summary"]["total_parameters"] == 63

    # Also verify hidden alias `infra` works & mandatory `--no-redact-secrets` is enforced ON
    r_run = runner.invoke(
        cli_app,
        [
            "infra",
            "analyze",
            "-t",
            "cli39.example.com",
            "--dns-json",
            str(dns_file),
            "--asn-json",
            str(asn_file),
            "--http-json",
            str(http_file),
            "--no-redact-secrets",
            "-o",
            str(out_csv),
            "--json-out",
        ],
    )
    assert r_run.exit_code == 0, r_run.stdout
    assert out_csv.exists()
    csv_txt = out_csv.read_text(encoding="utf-8")
    assert "secretTokenCLI999" not in csv_txt
    assert "secretCookieCLI" not in csv_txt
    cli_sid = json.loads(r_run.stdout)["session_id"]

    # Force cache eviction and confirm SQLite reload works across all read subcommands
    infra_intel_service._sessions.pop(cli_sid, None)
    for sub in ["list", "cdns", "wafs", "dns-chains", "asn-ips", "subdomains", "evidence", "conflicts", "graph"]:
        r_sub = runner.invoke(cli_app, ["infra-intel", sub, cli_sid, "--json-out"])
        assert r_sub.exit_code == 0, f"CLI subcommand {sub} failed: {r_sub.stdout}"

    # Authenticated FastAPI routes + preservation of Stages 12-38 endpoints
    client = TestClient(fastapi_app)
    with patch.dict("os.environ", {"RECONX_DEV_AUTO_LOGIN": "false"}):
        assert client.get("/api/v1/infra-intel/profiles").status_code == 401
        assert client.post("/api/v1/infra-intel/analyze", json={"target": "x.com"}).status_code == 401

    mock_user = SimpleNamespace(id="usr-39", username="tester39", role="admin", is_active=True)
    fastapi_app.dependency_overrides[get_current_user] = lambda: mock_user
    fastapi_app.dependency_overrides[require_operator] = lambda: mock_user
    try:
        # Existing endpoints preserved cleanly without collisions
        assert client.get("/api/v1/intelligence/technologies").status_code == 200
        assert client.get("/api/v1/tech-intel/profiles").status_code == 200

        r_an = client.post(
            "/api/v1/infra-intel/analyze",
            json={
                "target": "api39.example.com",
                "raw_dns_records": [{"domain": "api39.example.com", "cnames": ["d11.cloudfront.net"], "a": ["13.32.1.5"]}],
                "raw_http_responses": [
                    {
                        "url": "https://api39.example.com/",
                        "headers": {"Via": "1.1 d11.cloudfront.net (CloudFront)", "Authorization": "Bearer apiSecret999"},
                        "cookies": ["JSESSIONID=apiCookie999"],
                    }
                ],
                "explicit_options": {"redact_secrets": False, "prevent_waf_bypass_probes": False},
            },
        )
        assert r_an.status_code == 200
        api_sid = r_an.json()["session_id"]
        assert client.get(f"/api/v1/infra-intel/sessions/{api_sid}").status_code == 200
        cls_rows = client.get(f"/api/v1/infra-intel/sessions/{api_sid}/classifications").json()["classifications"]
        assert len(cls_rows) >= 1
        cid = cls_rows[0]["classification_id"]
        for ep in ("cdns", "wafs", "hosting", "proxies", "load-balancers", "dns-chains", "asn-ips", "tls", "origin-edge", "subdomains", "evidence", "conflicts", "graph"):
            assert client.get(f"/api/v1/infra-intel/sessions/{api_sid}/{ep}").status_code == 200, f"Endpoint /{ep} failed"

        assert client.post(
            f"/api/v1/infra-intel/sessions/{api_sid}/overrides",
            json={"classification_id": cid, "action": "mark_origin_confirmed", "reason": "Verified origin IP"},
        ).status_code == 200

        r_exp = client.get(f"/api/v1/infra-intel/sessions/{api_sid}/export?fmt=csv")
        assert r_exp.status_code == 200
        assert r_exp.headers.get("x-content-type-options") == "nosniff"
        assert "apiSecret999" not in r_exp.text
        assert "apiCookie999" not in r_exp.text
        assert client.post(f"/api/v1/infra-intel/sessions/{api_sid}/cancel").status_code == 200
    finally:
        fastapi_app.dependency_overrides.pop(get_current_user, None)
        fastapi_app.dependency_overrides.pop(require_operator, None)

    # Dashboard V2 UI invariance + Stage 39 catalog/UI markers
    dash = (Path(__file__).resolve().parents[2] / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html").read_text(encoding="utf-8")
    for marker in (
        "stage39InfraSection",
        "id: 'infra_intel'",
        '"infra_intel":',
        "infra_intel.prevent_waf_bypass_probes",
        "infra_intel.read_only_validation_only",
        "runStage39Analysis",
        "openStage39InGraphTab",
        "tab-email",
    ):
        assert marker in dash, f"Dashboard marker missing: {marker}"
