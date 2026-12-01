"""
ReconX Stage 44 — Cross-Source Intelligence Correlation Comprehensive Unit & Integration Tests.
Covers Taxonomy, Rule Engine, Source Independence, Confidence Math, Conflicts, Temporal History,
Graph Integration, Stage 7/22/43 Bridges, CLI, API, Parameter Parity, and Dashboard V2.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from typer.testing import CliRunner

from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.correlation import (
    CORRELATION_PROFILES,
    CorrelationFactInput,
    CorrelationRelationshipType as RT,
    CorrelationRepository,
    CorrelationRuleDefinition,
    CorrelationRuleRegistry,
    CorrelationService,
    EpistemicClass as EC,
    GraphQueryParams,
    MANDATORY_CORRELATION_GUARDS,
    RELATIONSHIP_TAXONOMY,
    RuleCategory as RC,
    TemporalCorrelationTracker,
    get_stage44_parameter_schema,
    is_valid_relationship_type,
    resolve_stage44_config,
)
from reconx.core.correlation.security import compute_relationship_id
from reconx.core.database.models import BaseModel
from reconx.core.intelligence.query import IntelligenceQueryService
from reconx.core.parameters.registry import parameter_registry
from reconx.core.topology.service import TopologyIntelligenceService

ROOT = Path(__file__).resolve().parent.parent.parent


def _build_isolated_service(tmp_path: Path) -> CorrelationService:
    db_file = tmp_path / f"corr_{uuid.uuid4().hex[:8]}.db"
    engine = create_engine(f"sqlite:///{db_file}")
    # Load Stage 43 + Stage 44 DDL cleanly onto temp SQLite
    from migrations.versions.p400_34_stage43_universal_dedup_identity import upgrade as up43
    from migrations.versions.p400_35_stage44_cross_source_correlation import upgrade as up44
    from alembic.migration import MigrationContext
    from alembic.operations import Operations

    with engine.begin() as conn:
        mc = MigrationContext.configure(conn)
        with Operations.context(mc):
            up43()
            up44()
    repo = CorrelationRepository(engine=engine)
    return CorrelationService(repository=repo, rule_registry=CorrelationRuleRegistry())


def test_stage44_taxonomy_direction_and_edge_identity():
    assert len(RELATIONSHIP_TAXONOMY) >= 60
    assert is_valid_relationship_type("hostname_resolves_to_ip")
    assert not is_valid_relationship_type("fabricated_exploit_link")

    id_res = compute_relationship_id("ws1", "c_src", "c_tgt", RT.HOSTNAME_RESOLVES_TO_IP.value, "DIRECTED", "default")
    id_cdn = compute_relationship_id("ws1", "c_src", "c_tgt", RT.DOMAIN_USES_CDN.value, "DIRECTED", "default")
    id_res_repeat = compute_relationship_id("ws1", "c_src", "c_tgt", RT.HOSTNAME_RESOLVES_TO_IP.value, "DIRECTED", "default")
    assert id_res == id_res_repeat
    assert id_res != id_cdn


def test_source_independence_prevents_repeat_and_republish_inflation(tmp_path: Path):
    svc = _build_isolated_service(tmp_path)
    # 3 repeated results from same upstream origin (ct_public_logs via crtsh & certspotter + repeat)
    repeated_facts = [
        CorrelationFactInput(
            obs_id=f"obs_rep_{i}",
            workspace_id="ws_indep",
            source_stage="stage40",
            source_tool="crtsh" if i < 2 else "certspotter",
            source_provider="crtsh" if i < 2 else "certspotter",
            source_entity_type="root_domain",
            source_value="example.com",
            target_entity_type="cert_domain_ref",
            target_value="cert:*.example.com",
            fact_kind=RT.DOMAIN_ASSOCIATED_WITH_CERTIFICATE.value,
            directness=EC.SOURCE_REPORTED,
            attributes={"relationship_type": RT.DOMAIN_ASSOCIATED_WITH_CERTIFICATE.value},
        )
        for i in range(3)
    ]
    svc.run_correlation(facts=repeated_facts, workspace_id="ws_indep")
    rels = svc.search(workspace_id="ws_indep", relationship_type=RT.DOMAIN_ASSOCIATED_WITH_CERTIFICATE.value)["items"]
    assert len(rels) == 1
    assert rels[0].observation_count == 3
    assert rels[0].independent_source_count == 1  # Strictly 1 upstream ct_public_logs origin!
    single_origin_conf = rels[0].confidence_score

    # Now add genuinely independent live DNS/TLS tool observation (live_http_probe)
    indep_fact = [
        CorrelationFactInput(
            obs_id="obs_live_httpx",
            workspace_id="ws_indep",
            source_stage="stage24",
            source_tool="httpx",
            source_entity_type="root_domain",
            source_value="example.com",
            target_entity_type="cert_domain_ref",
            target_value="cert:*.example.com",
            fact_kind=RT.DOMAIN_ASSOCIATED_WITH_CERTIFICATE.value,
            directness=EC.DIRECTLY_OBSERVED,
            attributes={"relationship_type": RT.DOMAIN_ASSOCIATED_WITH_CERTIFICATE.value},
        )
    ]
    svc.run_correlation(facts=indep_fact, workspace_id="ws_indep")
    rel_after = svc.search(workspace_id="ws_indep", relationship_type=RT.DOMAIN_ASSOCIATED_WITH_CERTIFICATE.value)["items"][0]
    assert rel_after.independent_source_count == 2
    assert rel_after.confidence_score > single_origin_conf
    assert rel_after.historical_status.value in ("corroborated", "confidence_increased")


def test_shared_infrastructure_ownership_guard_and_cdn_origin_block(tmp_path: Path):
    svc = _build_isolated_service(tmp_path)
    facts = [
        CorrelationFactInput(
            obs_id="dns_a1", workspace_id="ws_safe", source_tool="dnsx",
            source_entity_type="hostname", source_value="app.alpha.example",
            target_entity_type="ipv4", target_value="203.0.113.10",
            fact_kind=RT.HOSTNAME_RESOLVES_TO_IP.value,
            attributes={"relationship_type": RT.HOSTNAME_RESOLVES_TO_IP.value},
        ),
        CorrelationFactInput(
            obs_id="dns_a2", workspace_id="ws_safe", source_tool="dnsx",
            source_entity_type="hostname", source_value="portal.beta.example",
            target_entity_type="ipv4", target_value="203.0.113.10",
            fact_kind=RT.HOSTNAME_RESOLVES_TO_IP.value,
            attributes={"relationship_type": RT.HOSTNAME_RESOLVES_TO_IP.value},
        ),
        # Unsafe CDN edge attribution must be blocked
        CorrelationFactInput(
            obs_id="unsafe_cdn_origin", workspace_id="ws_safe", source_tool="infra_intel",
            source_entity_type="frontend_app", source_value="https://app.alpha.example",
            target_entity_type="hosting_provider", target_value="cloudflare",
            fact_kind=RT.APPLICATION_DEPLOYED_ON_PLATFORM.value,
            attributes={"relationship_type": RT.APPLICATION_DEPLOYED_ON_PLATFORM.value, "from_cdn_ip_only": True},
        ),
        # Weak ambiguous single-header tech clue capped
        CorrelationFactInput(
            obs_id="weak_hdr", workspace_id="ws_safe", source_tool="httpx",
            source_entity_type="frontend_app", source_value="https://app.alpha.example",
            target_entity_type="technology", target_value="Apache",
            fact_kind=RT.APPLICATION_USES_TECHNOLOGY.value,
            attributes={"relationship_type": RT.APPLICATION_USES_TECHNOLOGY.value, "single_header_only": True},
        ),
    ]
    svc.run_correlation(facts=facts, workspace_id="ws_safe")
    rels = svc.search(workspace_id="ws_safe")["items"]
    by_rt = {r.relationship_type: r for r in rels}

    assert RT.HOSTNAME_SHARES_IP in by_rt
    assert by_rt[RT.HOSTNAME_SHARES_IP].ownership_implied is False
    assert by_rt[RT.HOSTNAME_SHARES_IP].epistemic_class == EC.INFERRED
    assert "not imply" in by_rt[RT.HOSTNAME_SHARES_IP].explanation.lower()

    assert RT.APPLICATION_DEPLOYED_ON_PLATFORM not in by_rt
    assert RT.APPLICATION_USES_TECHNOLOGY in by_rt
    assert by_rt[RT.APPLICATION_USES_TECHNOLOGY].confidence_score <= 0.48


def test_cross_source_conflicts_external_intel_and_reversible_resolution(tmp_path: Path):
    svc = _build_isolated_service(tmp_path)
    now = datetime.now(timezone.utc)
    stale_ts = now - timedelta(days=60)
    facts = [
        # Local direct DNS observation (fresh)
        CorrelationFactInput(
            obs_id="loc_dns_1", workspace_id="ws_conf", source_stage="stage13", source_tool="dnsx",
            source_entity_type="hostname", source_value="api.example.org",
            target_entity_type="ipv4", target_value="198.51.100.10",
            fact_kind=RT.HOSTNAME_RESOLVES_TO_IP.value, directness=EC.DIRECTLY_OBSERVED, observed_at=now,
            attributes={"relationship_type": RT.HOSTNAME_RESOLVES_TO_IP.value, "attribute_key": "ip"},
        ),
        # Stale external provider disagrees with fresh local scan
        CorrelationFactInput(
            obs_id="ext_dns_stale", workspace_id="ws_conf", source_stage="stage40",
            source_tool="shodan", source_provider="shodan",
            source_entity_type="hostname", source_value="api.example.org",
            target_entity_type="ipv4", target_value="198.51.100.99",
            fact_kind=RT.HOSTNAME_RESOLVES_TO_IP.value, directness=EC.SOURCE_REPORTED, observed_at=stale_ts,
            attributes={"relationship_type": RT.HOSTNAME_RESOLVES_TO_IP.value, "attribute_key": "ip"},
        ),
        # CDN multi-IP rotation recognized as variation cleanly
        CorrelationFactInput(
            obs_id="cdn_flag", workspace_id="ws_conf", source_stage="stage39", source_tool="infra_intel",
            source_entity_type="hostname", source_value="cdn.example.org",
            target_entity_type="cdn_provider", target_value="cloudflare",
            fact_kind=RT.DOMAIN_USES_CDN.value, attributes={"relationship_type": RT.DOMAIN_USES_CDN.value},
        ),
        CorrelationFactInput(
            obs_id="cdn_ip1", workspace_id="ws_conf", source_stage="stage13", source_tool="dnsx",
            source_entity_type="hostname", source_value="cdn.example.org",
            target_entity_type="ipv4", target_value="104.16.132.229",
            fact_kind=RT.HOSTNAME_RESOLVES_TO_IP.value, attributes={"relationship_type": RT.HOSTNAME_RESOLVES_TO_IP.value, "is_anycast": True},
        ),
        CorrelationFactInput(
            obs_id="cdn_ip2", workspace_id="ws_conf", source_stage="stage13", source_tool="dnsx",
            source_entity_type="hostname", source_value="cdn.example.org",
            target_entity_type="ipv4", target_value="104.16.133.229",
            fact_kind=RT.HOSTNAME_RESOLVES_TO_IP.value, attributes={"relationship_type": RT.HOSTNAME_RESOLVES_TO_IP.value, "is_anycast": True},
        ),
    ]
    svc.run_correlation(facts=facts, workspace_id="ws_conf")
    confs = svc.list_conflicts(workspace_id="ws_conf")
    assert len(confs) == 2

    api_conf = next(c for c in confs if "api.example.org" in c.affected_entities)
    cdn_conf = next(c for c in confs if "cdn.example.org" in c.affected_entities)
    assert api_conf.severity_class.value == "stale_vs_fresh"
    assert len(api_conf.observations) == 2  # Both observations preserved!
    assert cdn_conf.resolution_state.value == "accepted_legitimate_variation"

    # Resolve stale conflict and verify observations remain intact
    res = svc.resolve_conflict(api_conf.conflict_id, workspace_id="ws_conf", new_state="superseded_by_newer_evidence", rationale="Verified fresh DNS A record")
    assert res.reversible is True
    updated_confs = svc.list_conflicts(workspace_id="ws_conf")
    refreshed = next(c for c in updated_confs if c.conflict_id == api_conf.conflict_id)
    assert refreshed.resolution_state.value == "superseded_by_newer_evidence"
    assert len(refreshed.observations) == 2


def test_web_js_api_tech_lifecycle_and_views(tmp_path: Path):
    svc = _build_isolated_service(tmp_path)
    facts = [
        CorrelationFactInput(
            obs_id="f_org", workspace_id="ws_app", source_stage="stage25", source_tool="httpx",
            source_entity_type="web_origin", source_value="https://app.test.io",
            target_entity_type="frontend_app", target_value="app.test.io",
            fact_kind=RT.WEB_ORIGIN_HOSTS_APPLICATION.value,
            attributes={"relationship_type": RT.WEB_ORIGIN_HOSTS_APPLICATION.value},
        ),
        CorrelationFactInput(
            obs_id="f_js", workspace_id="ws_app", source_stage="stage32", source_tool="js_discovery",
            source_entity_type="frontend_app", source_value="app.test.io",
            target_entity_type="js_asset", target_value="https://app.test.io/static/main.js",
            fact_kind=RT.APPLICATION_USES_FRONTEND_ASSET.value,
            attributes={"relationship_type": RT.APPLICATION_USES_FRONTEND_ASSET.value},
        ),
        CorrelationFactInput(
            obs_id="f_js2", workspace_id="ws_app", source_stage="stage32", source_tool="js_discovery",
            source_entity_type="frontend_app", source_value="admin.test.io",
            target_entity_type="js_asset", target_value="https://app.test.io/static/main.js",
            fact_kind=RT.APPLICATION_USES_FRONTEND_ASSET.value,
            attributes={"relationship_type": RT.APPLICATION_USES_FRONTEND_ASSET.value},
        ),
        CorrelationFactInput(
            obs_id="f_ep", workspace_id="ws_app", source_stage="stage33", source_tool="js_endpoints",
            source_entity_type="js_asset", source_value="https://app.test.io/static/main.js",
            target_entity_type="api_endpoint", target_value="GET /api/v1/orders",
            fact_kind=RT.ASSET_REFERENCES_API_ENDPOINT.value,
            attributes={"relationship_type": RT.ASSET_REFERENCES_API_ENDPOINT.value},
        ),
        CorrelationFactInput(
            obs_id="f_sch", workspace_id="ws_app", source_stage="stage35", source_tool="api_schema",
            source_entity_type="api_endpoint", source_value="GET /api/v1/orders",
            target_entity_type="api_schema", target_value="openapi_orders_v1",
            fact_kind=RT.ENDPOINT_DOCUMENTED_BY_SCHEMA.value,
            attributes={"relationship_type": RT.ENDPOINT_DOCUMENTED_BY_SCHEMA.value},
        ),
        CorrelationFactInput(
            obs_id="f_comm", workspace_id="ws_app", source_stage="stage37", source_tool="app_communication",
            source_entity_type="frontend_app", source_value="app.test.io",
            target_entity_type="api_group", target_value="/api/v1/orders",
            fact_kind=RT.FRONTEND_APP_COMMUNICATES_WITH_BACKEND.value, directness=EC.INFERRED,
            attributes={"relationship_type": RT.FRONTEND_APP_COMMUNICATES_WITH_BACKEND.value},
        ),
        CorrelationFactInput(
            obs_id="f_tech", workspace_id="ws_app", source_stage="stage38", source_tool="tech_intel",
            source_entity_type="frontend_app", source_value="app.test.io",
            target_entity_type="technology", target_value="react",
            fact_kind=RT.APPLICATION_USES_TECHNOLOGY.value, directness=EC.INFERRED,
            attributes={"relationship_type": RT.APPLICATION_USES_TECHNOLOGY.value},
        ),
        CorrelationFactInput(
            obs_id="f_eol", workspace_id="ws_app", source_stage="stage41", source_tool="tech_lifecycle",
            source_entity_type="software_version", source_value="react@17.0.2",
            target_entity_type="lifecycle_record", target_value="maintenance",
            fact_kind=RT.VERSION_HAS_LIFECYCLE_STATUS.value, directness=EC.SOURCE_REPORTED,
            attributes={"relationship_type": RT.VERSION_HAS_LIFECYCLE_STATUS.value},
        ),
    ]
    svc.run_correlation(facts=facts, workspace_id="ws_app")

    app_view = svc.get_application_view("ws_app", "app.test.io")
    assert len(app_view["sections"]["frontend_js_assets"]) >= 1
    assert app_view["epistemic_breakdown"]

    xapp = svc.get_cross_application_view("ws_app")
    assert xapp["shared_footprint_count"] >= 1
    assert any(s["shared_entity_value"] == "https://app.test.io/static/main.js" and not s["ownership_implied"] for s in xapp["shared_items"])

    infra_view = svc.get_infrastructure_view("ws_app", "app.test.io")
    assert "do not establish common" in infra_view["ownership_notice"].lower()

    # Graph bounded expansion
    g = svc.query_graph(GraphQueryParams(workspace_id="ws_app", seed_canonical_id="app.test.io", max_depth=2, max_nodes=25))
    assert g["nodes_count"] >= 2
    assert g["edges_count"] >= 2


def test_temporal_history_and_per_rule_error_isolation(tmp_path: Path):
    svc = _build_isolated_service(tmp_path)

    def _boom(_facts, _cfg, _ws):
        raise RuntimeError("Simulated isolated custom rule bug")

    svc.register_custom_rule(
        CorrelationRuleDefinition(
            rule_id="rule:custom_broken",
            name="Broken Rule",
            description="Test isolation",
            category=RC.DNS_DERIVED,
            source_types=["hostname"],
            target_types=["ipv4"],
            relationship_type=RT.HOSTNAME_RESOLVES_TO_IP,
        ),
        evaluator=_boom,
    )
    f1 = [
        CorrelationFactInput(
            obs_id="t1", workspace_id="ws_hist", source_tool="dnsx",
            source_entity_type="hostname", source_value="h1.example.com",
            target_entity_type="ipv4", target_value="192.0.2.5",
            fact_kind=RT.HOSTNAME_RESOLVES_TO_IP.value,
            attributes={"relationship_type": RT.HOSTNAME_RESOLVES_TO_IP.value},
        )
    ]
    job = svc.run_correlation(facts=f1, workspace_id="ws_hist")
    assert job.status == "completed"
    assert job.errors_count == 1
    assert job.relationships_created >= 1

    # Second run omits h1 -> MUST keep relationship as not_observed_latest rather than deleting!
    svc.run_correlation(facts=[], workspace_id="ws_hist")
    rels = svc.search(workspace_id="ws_hist")["items"]
    assert len(rels) == 1
    assert rels[0].relationship_state.value == "not_observed_latest"
    assert rels[0].historical_status.value == "no_longer_observed"

    # Third run restores it
    svc.run_correlation(facts=f1, workspace_id="ws_hist")
    rels_restored = svc.search(workspace_id="ws_hist")["items"]
    assert rels_restored[0].relationship_state.value == "active"
    assert rels_restored[0].historical_status.value == "restored"

    diff = svc.compare_snapshots("ws_hist")
    assert "summary" in diff


@pytest.mark.asyncio
async def test_stage7_and_stage22_bridges(tmp_path: Path):
    svc = _build_isolated_service(tmp_path)
    facts = [
        CorrelationFactInput(
            obs_id="b1", workspace_id="proj_bridge", source_tool="dnsx",
            source_entity_type="hostname", source_value="edge.bridge.io",
            target_entity_type="ipv4", target_value="203.0.113.55",
            fact_kind=RT.HOSTNAME_RESOLVES_TO_IP.value,
            attributes={"relationship_type": RT.HOSTNAME_RESOLVES_TO_IP.value},
        )
    ]
    svc.run_correlation(facts=facts, workspace_id="proj_bridge")

    topo = TopologyIntelligenceService()
    topo_res = topo.correlate_stage22_topology("edge.bridge.io", workspace_id="proj_bridge", correlation_service_override=svc)
    assert topo_res["projected_edges"] == 1
    assert topo_res["projected_nodes"] == 2

    db_url = f"sqlite+aiosqlite:///{tmp_path / 'asg.db'}"
    eng = create_async_engine(db_url)
    async with eng.begin() as conn:
        await conn.run_sync(BaseModel.metadata.create_all)
    sm = async_sessionmaker(eng, class_=AsyncSession, expire_on_commit=False)
    async with sm() as sess:
        from reconx.core.correlation.graph_bridge import CorrelationGraphEngine
        rels = list(svc.repository.list_relationships_map("proj_bridge").values())
        synced = await CorrelationGraphEngine.sync_to_stage7_attack_surface(sess, "proj_bridge", rels)
        assert synced == 1
        qs = IntelligenceQueryService(sess)
        ures = await qs.search_unified_with_stage44("proj_bridge", query="edge.bridge.io", correlation_service_override=svc)
        assert ures["stage44_relationships"]["total"] == 1
    await eng.dispose()


def test_parameter_registry_dashboard_parity_and_cli():
    assert len(parameter_registry.list_schemas()) == 23
    subs = parameter_registry.list_subsystem_schemas()
    assert "correlation" in subs
    schema = parameter_registry.get_schema("correlation")
    assert schema is not None
    assert schema.total_parameters == 67
    assert schema.boolean_count == 46
    assert schema.non_boolean_count == 21
    assert len(schema.groups) == 7

    # Dashboard V2 JSON catalog parity + locked mandatory guards
    html = (ROOT / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html").read_text(encoding="utf-8")
    assert 'id="tab-correlation"' in html
    assert 'id="view-correlation"' in html
    assert 'id="stage44CorrelationSection"' in html
    m = re.search(r"const TOOL_PARAMETER_CATALOG = (\{.*?\});\s*$", html, flags=re.MULTILINE)
    assert m
    cat = json.loads(m.group(1))
    assert "correlation" in cat
    dash_params = {p["id"].split(".", 1)[1]: p for p in cat["correlation"]["parameters"]}
    assert set(dash_params.keys()) == set(schema.parameters.keys())
    for g in MANDATORY_CORRELATION_GUARDS:
        assert f"'correlation.{g}'" in html

    # Omitted vs Explicit OFF vs Explicit ON precedence + mandatory guard lock
    cfg_def, flags_def, _ = resolve_stage44_config(profile="incremental_strict")
    assert flags_def["detect_shared_infrastructure"].source == "system_default"
    assert cfg_def.detect_shared_infrastructure is True
    cfg_off, flags_off, _ = resolve_stage44_config(profile="incremental_strict", explicit_overrides={"detect_shared_infrastructure": False})
    assert cfg_off.detect_shared_infrastructure is False
    assert flags_off["detect_shared_infrastructure"].source == "explicit_override"
    with pytest.raises(ValueError):
        resolve_stage44_config(explicit_overrides={"forbid_auto_ownership_inference": False})

    # CLI commands execute cleanly
    runner = CliRunner()
    res = runner.invoke(cli_app, ["correlation", "profiles", "--json-out"])
    assert res.exit_code == 0
    parsed = json.loads(res.stdout)
    assert parsed["schema_summary"]["total_parameters"] == 67
    res_rules = runner.invoke(cli_app, ["correlation", "rules", "--json-out"])
    assert res_rules.exit_code == 0
    assert len(json.loads(res_rules.stdout)) == 13
