"""
ReconX Stage 43 — Universal Deduplication, Normalization, Matching, Integrity, Parity & Interface Tests.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import re
import subprocess
import tempfile
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from typer.testing import CliRunner

from reconx.api.dependencies import get_current_user, require_operator
from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.database.base import BaseModel as Base
from reconx.core.database.models import Project, User
from reconx.core.intelligence.deduplicator import Deduplicator
from reconx.core.intelligence.pipeline import IngestionRequest, UnifiedIngestionPipeline
from reconx.core.intelligence.query import IntelligenceQueryService
from reconx.core.parameters.registry import parameter_registry
from reconx.core.topology.models import (
    RelationshipDirection,
    TopologyEdge,
    TopologyNode,
    TopologyRelationshipType,
)
from reconx.core.topology.service import TopologyIntelligenceService
from reconx.core.deduplication import (
    DEDUP_PROFILES,
    MANDATORY_DEDUP_GUARDS,
    DedupEntityType,
    DedupExporter,
    DedupRepository,
    DeduplicationService,
    NormalizationStatus,
    resolve_stage43_config,
)


def _make_svc(tmp_path: Path, name: str = "s43.db") -> DeduplicationService:
    eng = create_engine(f"sqlite:///{tmp_path / name}")
    return DeduplicationService(repository=DedupRepository(engine=eng))


def test_stage43_domain_dns_and_network_normalization(tmp_path):
    svc = _make_svc(tmp_path, "dom_net.db")
    # Equivalent domain/hostname normalize identically, while subdomain stays distinct from root domain
    h1 = svc.inspect_normalization("hostname", "API.EXAMPLE.COM.")
    h2 = svc.inspect_normalization("hostname", "https://api.example.com:8443/path")
    r_root = svc.inspect_normalization("root_domain", "api.example.com")
    assert h1.norm_status == NormalizationStatus.VALID
    assert h1.canonical_key == h2.canonical_key == "hostname:api.example.com"
    assert r_root.canonical_key == "root_domain:example.com"

    # IDN Punycode equivalence
    idn_u = svc.inspect_normalization("hostname", "bücher.example")
    idn_p = svc.inspect_normalization("hostname", "xn--bcher-kva.example")
    assert idn_u.canonical_key == idn_p.canonical_key

    # DNS records stay distinct across RRTYPE and RDATA
    mx = svc.inspect_normalization("mx_record", "example.com", {"fqdn": "example.com.", "rrtype": "MX", "priority": 10, "rdata": "MAIL.EXAMPLE.COM."})
    txt = svc.inspect_normalization("txt_record", 'example.com TXT "v=spf1 include:_spf.example.com ~all"', {"fqdn": "example.com"})
    caa = svc.inspect_normalization("caa_record", "example.com", {"fqdn": "example.com", "rdata": '0 issue "letsencrypt.org"'})
    assert len({mx.canonical_key, txt.canonical_key, caa.canonical_key}) == 3

    # IPv4 / IPv4-mapped IPv6 / IPv6 compression equivalence
    ip6_exp = svc.inspect_normalization("ipv6", "2001:0db8:0000:0000:0000:0000:0000:0001")
    ip6_cmp = svc.inspect_normalization("ipv6", "[2001:db8::1]")
    assert ip6_exp.canonical_key == ip6_cmp.canonical_key == "ipv6:2001:db8::1"
    v4_mapped = svc.inspect_normalization("ipv6", "::ffff:192.0.2.1")
    assert v4_mapped.canonical_key == "ipv4:192.0.2.1"

    # Invalid IP/CIDR rejected cleanly without fabrication
    bad_ip = svc.inspect_normalization("ipv4", "999.999.999.999")
    assert bad_ip.norm_status == NormalizationStatus.FAILED

    # Network services keep different ports and protocols strictly separate
    s80 = svc.inspect_normalization("network_service", "example.com:80/tcp")
    s443 = svc.inspect_normalization("network_service", "example.com:443/tcp")
    s53u = svc.inspect_normalization("network_service", "example.com:53/udp")
    assert len({s80.canonical_key, s443.canonical_key, s53u.canonical_key}) == 3


def test_stage43_web_url_api_js_tech_tool_provider_normalizers(tmp_path):
    svc = _make_svc(tmp_path, "web_api.db")
    # Default ports stripped safely; custom ports & schemes & fragments & param names preserved; secret tokens scrubbed!
    u1 = svc.inspect_normalization("url", "HTTPS://API.EXAMPLE.COM:443/users/?page=2&token=SUPERSECRET123#/profile")
    u2 = svc.inspect_normalization("url", "https://api.example.com/users?token=DIFFERENT999&page=2#/profile")
    assert u1.canonical_key == u2.canonical_key
    assert "SUPERSECRET123" not in u1.canonical_key and "token" in u1.canonical_key and "#/profile" in u1.normalized_value

    u_http = svc.inspect_normalization("url", "http://api.example.com/users?page=2&token=x#/profile")
    u_8443 = svc.inspect_normalization("url", "https://api.example.com:8443/users?page=2&token=x#/profile")
    assert len({u1.canonical_key, u_http.canonical_key, u_8443.canonical_key}) == 3

    # Scheme-less URL held as ambiguous cleanly rather than guessing http://
    u_ambig = svc.inspect_normalization("url", "api.example.com/users")
    assert u_ambig.norm_status == NormalizationStatus.AMBIGUOUS

    # API endpoint preserves GET vs POST and version differences cleanly while standardizing :id vs {id}
    ep_get = svc.inspect_normalization("api_endpoint", "GET https://api.example.com/v1/users/:id?role=admin")
    ep_get_same = svc.inspect_normalization("api_endpoint", "GET https://api.example.com/v1/users/{id}?role=user")
    ep_post = svc.inspect_normalization("api_endpoint", "POST https://api.example.com/v1/users/{id}?role=admin")
    assert ep_get.canonical_key == ep_get_same.canonical_key
    assert ep_get.canonical_key != ep_post.canonical_key

    # Technology versions never merge different versions; partial 5.4 never fabricates 5.4.0
    v_partial = svc.inspect_normalization("software_version", "5.4", {"product": "nginx"})
    v_patch = svc.inspect_normalization("software_version", "5.4.0", {"product": "nginx"})
    assert v_partial.canonical_key != v_patch.canonical_key

    # Provider observations namespace by provider_id so independent sources don't collide
    p1 = svc.inspect_normalization("provider_observation", "1.2.3.4", {"provider_id": "shodan", "source_record_id": "rec-1"})
    p2 = svc.inspect_normalization("provider_observation", "1.2.3.4", {"provider_id": "censys", "source_record_id": "rec-1"})
    assert p1.canonical_key != p2.canonical_key


def test_stage43_immutable_observations_cross_source_corroboration_and_conflicts(tmp_path):
    svc = _make_svc(tmp_path, "corr.db")
    r1 = svc.ingest_observation({"source_stage": "stage10", "source_tool": "subfinder", "entity_type": "hostname", "raw_value": "API.TARGET.COM.", "evidence_ref": "sf_out.txt", "confidence": 0.85})
    r1_dup = svc.ingest_observation({"source_stage": "stage10", "source_tool": "subfinder", "entity_type": "hostname", "raw_value": "api.target.com", "evidence_ref": "sf_out2.txt", "confidence": 0.85})
    b1 = svc.get_entity(r1["canonical_id"])
    assert b1.entity.distinct_source_count == 1 and b1.entity.observation_count == 2
    assert b1.entity.agreement_state.value == "same_source_repeated"

    # Second independent tool corroborates!
    r2 = svc.ingest_observation({"source_stage": "stage10", "source_tool": "amass", "entity_type": "hostname", "raw_value": "api.target.com", "evidence_ref": "am_out.txt", "confidence": 0.95})
    b2 = svc.get_entity(r2["canonical_id"])
    assert r1["canonical_id"] == r2["canonical_id"]
    assert b2.entity.distinct_source_count == 2 and b2.entity.observation_count == 3
    assert b2.entity.agreement_state.value == "multi_source_corroborated"
    # Raw observations remain individually intact
    assert [o.raw_value for o in b2.observations][0] == "API.TARGET.COM."

    # JS content hash correlation: two different URLs sharing same SHA-256 relate via candidate WITHOUT merging URLs!
    j1 = svc.ingest_observation({"source_tool": "js_discovery", "entity_type": "js_asset", "raw_value": "https://cdn.target.com/v1/app.js", "attributes": {"content_hash": "abc123def456"}})
    j2 = svc.ingest_observation({"source_tool": "crawler", "entity_type": "js_asset", "raw_value": "https://cdn.target.com/v2/app.js", "attributes": {"content_hash": "abc123def456"}})
    assert j1["canonical_id"] != j2["canonical_id"]
    assert any(c.match_category.value in ("probable_match", "weak_similarity") and "content_hash" in c.matching_fields for c in svc.list_candidates())


def test_stage43_similarity_candidate_never_automerge_manual_merge_and_rollback(tmp_path):
    svc = _make_svc(tmp_path, "merge_rb.db")
    e1 = svc.ingest_observation({"source_tool": "katana", "entity_type": "url", "raw_value": "https://app.example.com/v1/user-profile-details"})
    e2 = svc.ingest_observation({"source_tool": "katana", "entity_type": "url", "raw_value": "https://app.example.com/v1/user-profiles-detail"})
    assert e1["canonical_id"] != e2["canonical_id"]
    cands = svc.list_candidates(status="pending")
    assert len(cands) >= 1

    # Unconfirmed merge MUST be blocked!
    with pytest.raises(PermissionError):
        svc.confirm_manual_merge(e1["canonical_id"], e2["canonical_id"], confirm=False, actor="tester")

    # Preview merge works cleanly
    prev = svc.preview_manual_merge(e1["canonical_id"], e2["canonical_id"])
    assert prev["reversible"] is True and prev["combined_observations"] == 2

    # Confirmed manual merge consolidates deterministically while preserving all observations & rollback payload
    mres = svc.confirm_manual_merge(
        e1["canonical_id"], e2["canonical_id"], confirm=True, actor="sec_analyst",
        reason="Verified synonymous route aliases", candidate_id=cands[0].cand_id,
    )
    sv_bundle = svc.get_entity(mres["survivor_id"])
    assert sv_bundle.entity.observation_count == 2
    assert len(sv_bundle.observations) == 2
    assert len(sv_bundle.aliases) >= 1

    # Rollback cleanly restores original state & observations!
    rb = svc.rollback_decision(mres["decision_id"], actor="sec_analyst", reason="False merge detected")
    assert rb["restored_observations_count"] >= 1
    restored_ab = svc.get_entity(mres["absorbed_id"])
    assert restored_ab.entity.status == "active" and len(restored_ab.observations) == 1


def test_stage43_historical_reconciliation_dry_run_checkpoint_resume_cancel_idempotency(tmp_path):
    svc = _make_svc(tmp_path, "reconcile.db")
    batch = [
        {"source_stage": "stage10", "source_tool": "subfinder", "source_record_id": "sr-1", "entity_type": "hostname", "raw_value": "sub1.demo.org."},
        {"source_stage": "stage10", "source_tool": "amass", "source_record_id": "sr-2", "entity_type": "hostname", "raw_value": "SUB1.DEMO.ORG"},
        {"source_stage": "stage13", "source_tool": "dnsx", "source_record_id": "sr-3", "entity_type": "ipv4", "raw_value": "bad-not-an-ip"},
        {"source_stage": "stage18", "source_tool": "naabu", "source_record_id": "sr-4", "entity_type": "network_service", "raw_value": "sub1.demo.org:443/tcp"},
    ]
    dry_job = svc.run_reconciliation(observations=batch, profile="dry_run_preview", dry_run=True, explicit_overrides={"batch_size": 2})
    assert dry_job.dry_run is True and svc.get_overview()["canonical_entities"] == 0

    real_job = svc.run_reconciliation(observations=batch, profile="full_ecosystem_reconcile", dry_run=False, explicit_overrides={"batch_size": 2})
    assert real_job.status == "completed"
    assert real_job.total_scanned == 4 and real_job.exact_merged == 1 and real_job.failed_normalizations == 1
    assert len(real_job.checkpoints) == 2
    # Failed observation preserved cleanly in unresolved list!
    assert len(svc.list_unresolved()) == 1

    # Idempotent repeat run produces 0 duplicate associations or extra entities!
    ov1 = svc.get_overview()
    repeat_job = svc.run_reconciliation(observations=batch, profile="full_ecosystem_reconcile", dry_run=False, explicit_overrides={"batch_size": 2})
    ov2 = svc.get_overview()
    assert ov1["canonical_entities"] == ov2["canonical_entities"] and ov1["raw_observations"] == ov2["raw_observations"]
    assert svc.cancel_job(repeat_job.job_id) is True


def test_stage43_stage7_pipeline_stage22_graph_and_unified_search_integration(tmp_path):
    svc = _make_svc(tmp_path, "cross_int.db")

    # 1. Deduplicator Stage 7 compatibility + normalization improvement
    ded = Deduplicator.deduplicate_assets([
        {"asset_type": "domain", "value": "APP.CORP.COM."},
        {"asset_type": "domain", "value": "app.corp.com"},
    ])
    assert len(ded) == 1

    # 2. Stage 7 async UnifiedIngestionPipeline bridged into Stage 43
    async def _run_s7():
        eng = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with eng.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        async_sess = sessionmaker(eng, class_=AsyncSession, expire_on_commit=False)
        async with async_sess() as sess:
            sess.add(User(id="u-s43", username="s43user", email="s43@reconx.local", password_hash="x", role="admin"))
            sess.add(Project(id="proj-s43", name="Stage43Proj", owner_id="u-s43"))
            await sess.commit()
            pipe = UnifiedIngestionPipeline(sess, dedup_service_override=svc)
            res1 = await pipe.ingest_single(IngestionRequest(project_id="proj-s43", source_tool_id="subfinder", asset_type="SUBDOMAIN", raw_value="API.CORP.IO.", evidence_ref="e1"))
            res2 = await pipe.ingest_single(IngestionRequest(project_id="proj-s43", source_tool_id="amass", asset_type="SUBDOMAIN", raw_value="api.corp.io", evidence_ref="e2"))
            await sess.commit()
            assert res1.dedup_canonical_id == res2.dedup_canonical_id and res1.dedup_canonical_id is not None

            qsvc = IntelligenceQueryService(sess)
            s_canon = await qsvc.search_unified_with_stage43("proj-s43", query="API.CORP.IO.", dedup_service_override=svc)
            assert s_canon["stage43_canonical"]["total"] == 1
        await eng.dispose()

    asyncio.run(_run_s7())

    # 3. Search by original raw value & source_record_id directly
    svc.ingest_observation({"workspace_id": "ws-q", "source_tool": "censys", "source_record_id": "CS-998877", "entity_type": "ipv6", "raw_value": "2001:0db8:0000:0000::000a"})
    assert svc.search(workspace_id="ws-q", query="CS-998877")["total"] == 1
    assert svc.search(workspace_id="ws-q", query="2001:db8::a")["total"] == 1

    # 4. Stage 22 graph reconciliation keeps HOSTS vs RESOLVES_TO strictly distinct while consolidating duplicate edges!
    topo = TopologyIntelligenceService()
    topo.store_topology(
        "corp.io",
        [
            TopologyNode(id="domain:api.corp.io", canonical_id="domain:api.corp.io", entity_type="SUBDOMAIN", label="api.corp.io"),
            TopologyNode(id="ipv4:93.184.216.34", canonical_id="ipv4:93.184.216.34", entity_type="IPV4", label="93.184.216.34"),
        ],
        [
            TopologyEdge(id="ed1", source_id="domain:api.corp.io", target_id="ipv4:93.184.216.34", relationship_type=TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV4, directionality=RelationshipDirection.DIRECTED, source_tool="dnsx"),
            TopologyEdge(id="ed2", source_id="domain:api.corp.io", target_id="ipv4:93.184.216.34", relationship_type=TopologyRelationshipType.IP_HOSTED_BY, directionality=RelationshipDirection.DIRECTED, source_tool="bgpview"),
        ],
    )
    g_res = topo.reconcile_canonical_topology("corp.io", workspace_id="proj-s43", dedup_service_override=svc)
    assert g_res["reconciled_references"] == 2
    assert {r["relationship_type"] for r in g_res["references"]} == {"HOSTNAME_RESOLVES_TO_IPV4", "IP_HOSTED_BY"}


def test_stage43_parameter_registry_52_booleans_precedence_and_execution(tmp_path):
    assert len(parameter_registry.list_schemas()) == 23
    schema = parameter_registry.get_schema("deduplication")
    assert schema is not None
    assert schema.total_parameters == 52 and schema.boolean_count == 38 and schema.non_boolean_count == 14
    assert len(DEDUP_PROFILES) == 5

    # Mandatory guards cannot be disabled
    for g in MANDATORY_DEDUP_GUARDS:
        with pytest.raises(ValueError):
            resolve_stage43_config(explicit_overrides={g: False})

    # Precedence & real execution impact of ON vs OFF vs default on auto_associate_exact
    svc = _make_svc(tmp_path, "cfg.db")
    r_base = svc.ingest_observation({"source_tool": "subfinder", "entity_type": "hostname", "raw_value": "toggle.test.com"})
    r_off = svc.ingest_observation(
        {"source_tool": "amass", "entity_type": "hostname", "raw_value": "TOGGLE.TEST.COM"},
        explicit_overrides={"auto_associate_exact": False},
    )
    assert r_off["association_state"] == "provisional"
    assert r_off["decision_type"] == "held_provisional_candidate"


def test_stage43_cli_api_and_dashboard_v2_integration(tmp_path):
    svc = _make_svc(tmp_path, "iface_dedup.db")
    with patch("reconx.cli.dedup.dedup_service", svc), patch("reconx.api.routes.dedup.dedup_service", svc):
        runner = CliRunner()
        r_prof = runner.invoke(cli_app, ["dedup", "profiles", "--json-out"])
        assert r_prof.exit_code == 0 and "incremental_strict" in r_prof.stdout

        r_nrm = runner.invoke(cli_app, ["dedup", "normalize", "ipv6", "2001:0db8::0001", "--json-out"])
        assert r_nrm.exit_code == 0 and "2001:db8::1" in r_nrm.stdout

        r_ing = runner.invoke(cli_app, ["dedup", "ingest", "--type", "hostname", "--value", "CLI.TEST.IO.", "--json-out"])
        assert r_ing.exit_code == 0 and "created_canonical" in r_ing.stdout

        fake_user = type("U", (), {"id": "u1", "username": "op1", "role": "admin", "is_active": True})()
        fastapi_app.dependency_overrides[get_current_user] = lambda: fake_user
        fastapi_app.dependency_overrides[require_operator] = lambda: fake_user
        try:
            client = TestClient(fastapi_app)
            assert client.get("/api/v1/dedup/profiles").status_code == 200
            r_post = client.post("/api/v1/dedup/ingest", json={"entity_type": "hostname", "raw_value": "api.test.io", "source_tool": "api_test"})
            assert r_post.status_code == 200
            # Unconfirmed manual merge returns 403 via API
            cid1 = r_post.json()["canonical_id"]
            r_post2 = client.post("/api/v1/dedup/ingest", json={"entity_type": "hostname", "raw_value": "api2.test.io", "source_tool": "api_test"})
            cid2 = r_post2.json()["canonical_id"]
            r_block = client.post("/api/v1/dedup/merge/confirm", json={"left_canonical_id": cid1, "right_canonical_id": cid2, "confirm": False})
            assert r_block.status_code == 403
            r_exp = client.get("/api/v1/dedup/export?fmt=html")
            assert r_exp.status_code == 200 and r_exp.headers.get("x-content-type-options") == "nosniff"
        finally:
            fastapi_app.dependency_overrides.clear()

    html_txt = Path("src/reconx/dashboard/reconx-dashboard-v2.html").read_text(encoding="utf-8")
    assert 'id="tab-dedup"' in html_txt and 'id="view-dedup"' in html_txt and "stage43DedupSection" in html_txt
    assert '"deduplication":' in html_txt
    for g in MANDATORY_DEDUP_GUARDS:
        assert f"deduplication.{g}" in html_txt
    scripts = re.findall(r"<script[^>]*>([\s\S]*?)</script>", html_txt)
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as tf:
        tf.write("\n".join(scripts))
        tf_path = tf.name
    try:
        assert subprocess.run(["node", "--check", tf_path], check=False).returncode == 0
    finally:
        Path(tf_path).unlink(missing_ok=True)


def test_stage43_exports_security_redaction_xss_and_csv(tmp_path):
    from reconx.core.deduplication.models import CanonicalEntityRecord
    from reconx.core.external_intel.security import register_runtime_secret

    sec = "SECRET-S43-EXPORT-8877"
    register_runtime_secret(sec)
    ent = CanonicalEntityRecord(
        canonical_id="dedup_url_xss",
        entity_type=DedupEntityType.URL,
        canonical_key="url:https://evil.test/",
        canonical_value=f"https://evil.test/?tok={sec}",
        display_value="=CMD|'/C calc'!A0 <script>alert(1)</script>",
    )
    for fmt in ("json", "markdown", "html", "csv"):
        out = DedupExporter.export(entities=[ent], fmt=fmt)
        assert sec not in out
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in DedupExporter.export(entities=[ent], fmt="html")
    assert "'=CMD|'/C calc'!A0" in DedupExporter.export(entities=[ent], fmt="csv")
