"""
ReconX Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Tests.

Covers:
1. Snapshot completeness states (complete, partial, incomplete_source_failure, failed, interrupted, cancelled, not_comparable, reconstructed)
2. Presence, disappearance vs source failure vs incomplete collection vs confirmed absence vs reappearance
3. Multi-domain diffing: Domain/DNS semantic A/MX/NS/TTL, Network ports/banners, Web/HTTP headers/hash separation,
   JS/source-map/API schema changes, Technology & Stage 41 lifecycle transitions (without vuln claims), Infra/CDN/WAF/TLS
4. Stage 44 relationship graph evolution (added/changed/unobserved/restored edges) & bounded intervals
5. Entity timeline timestamp separation (observed_at vs collected_at vs assessed_at) & reversible assessments
6. Idempotent comparisons & Stage 7 / Stage 40 / Stage 42 / Stage 43 / Stage 44 integrations
7. 64-parameter Registry parity, omitted vs OFF vs ON toggles, locked guards, CLI & Dashboard V2 DOM/catalog parity
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import subprocess
import tempfile
import uuid

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from typer.testing import CliRunner

from reconx.cli.main import app as cli_app
from reconx.core.evolution import (
    ChangeFamily,
    ChangePrioritizer,
    ChangeType,
    EVOLUTION_PROFILES,
    EvolutionRepository,
    HistoricalEvolutionService,
    MANDATORY_EVOLUTION_GUARDS,
    PresenceState,
    PriorityClass,
    SnapshotAssembler,
    SnapshotCompleteness,
    evaluate_completeness,
    get_stage45_parameter_schema,
    resolve_stage45_config,
)
from reconx.core.parameters.registry import parameter_registry

ROOT = Path(__file__).resolve().parent.parent.parent


def _build_isolated_service(tmp_path: Path) -> HistoricalEvolutionService:
    db_file = tmp_path / f"hist_{uuid.uuid4().hex[:8]}.db"
    engine = create_engine(f"sqlite:///{db_file}")
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from migrations.versions.p400_36_stage45_historical_comparison_evolution import upgrade as up45

    with engine.begin() as conn:
        mc = MigrationContext.configure(conn)
        with Operations.context(mc):
            up45()
    return HistoricalEvolutionService(repository=EvolutionRepository(engine=engine))


def test_snapshot_completeness_and_compatibility_guards(tmp_path: Path):
    svc = _build_isolated_service(tmp_path)
    assert evaluate_completeness(
        collection_status="completed",
        unavailable_tools=[],
        rate_limited_providers=[],
        timed_out_sources=[],
        disabled_stages=[],
        errors=[],
    ) == SnapshotCompleteness.COMPLETE

    assert evaluate_completeness(
        collection_status="completed",
        unavailable_tools=["nmap"],
        rate_limited_providers=[],
        timed_out_sources=[],
        disabled_stages=[],
        errors=[],
    ) == SnapshotCompleteness.INCOMPLETE_SOURCE_FAILURE

    assert evaluate_completeness(
        collection_status="completed",
        unavailable_tools=[],
        rate_limited_providers=[],
        timed_out_sources=[],
        disabled_stages=["stage39"],
        errors=[],
    ) == SnapshotCompleteness.PARTIAL

    assert evaluate_completeness(
        collection_status="completed",
        unavailable_tools=[],
        rate_limited_providers=[],
        timed_out_sources=[],
        disabled_stages=[],
        errors=[],
        is_reconstructed=True,
    ) == SnapshotCompleteness.PARTIAL

    for st_name, exp_enum in (
        ("failed", SnapshotCompleteness.FAILED),
        ("interrupted", SnapshotCompleteness.INTERRUPTED),
        ("cancelled", SnapshotCompleteness.CANCELLED),
        ("not_comparable", SnapshotCompleteness.NOT_COMPARABLE),
    ):
        assert evaluate_completeness(
            collection_status=st_name,
            unavailable_tools=[],
            rate_limited_providers=[],
            timed_out_sources=[],
            disabled_stages=[],
            errors=[],
        ) == exp_enum

    # Cross-workspace, cross-target, and scope mismatch comparisons must fail cleanly
    s1 = svc.create_snapshot(
        workspace_id="ws1", target_scope="alpha.example.com", scope_definition_ref="scope_v1",
        entities=[{"canonical_id": "c_a", "entity_type": "hostname", "canonical_value": "a.alpha.example.com"}],
    )
    s2 = svc.create_snapshot(
        workspace_id="ws1", target_scope="beta.example.com", scope_definition_ref="scope_v1",
        entities=[{"canonical_id": "c_b", "entity_type": "hostname", "canonical_value": "b.beta.example.com"}],
    )
    s3 = svc.create_snapshot(
        workspace_id="ws1", target_scope="alpha.example.com", scope_definition_ref="scope_v2_expanded",
        entities=[{"canonical_id": "c_a", "entity_type": "hostname", "canonical_value": "a.alpha.example.com"}],
    )
    with pytest.raises(ValueError, match="unrelated-target"):
        svc.compare_snapshots(workspace_id="ws1", baseline_snapshot_id=s1.snapshot_id, current_snapshot_id=s2.snapshot_id)
    with pytest.raises(ValueError, match="Incompatible scope"):
        svc.compare_snapshots(workspace_id="ws1", baseline_snapshot_id=s1.snapshot_id, current_snapshot_id=s3.snapshot_id)


def test_disappearance_source_failure_incomplete_vs_confirmed_absent_and_reappearance(tmp_path: Path):
    svc = _build_isolated_service(tmp_path)
    t0 = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)

    base_ents = [
        {"canonical_id": "c_port8443", "entity_type": "port", "canonical_value": "api.ex.com:8443", "source_tools": ["nmap"], "observed_at": t0},
        {"canonical_id": "c_sub_dev", "entity_type": "subdomain", "canonical_value": "dev.ex.com", "source_tools": ["subfinder"], "observed_at": t0},
    ]
    s_base = svc.create_snapshot(
        workspace_id="ws_pres", target_scope="ex.com", entities=base_ents,
        source_tools=["nmap", "subfinder"], collection_started_at=t0, collection_ended_at=t0 + timedelta(minutes=2),
    )

    # 1. Incomplete snapshot because nmap was unavailable -> must classify port as source_unavailable, never absent/deleted
    t1 = t0 + timedelta(days=1)
    s_fail_tool = svc.create_snapshot(
        workspace_id="ws_pres", target_scope="ex.com",
        entities=[base_ents[1]],
        unavailable_tools=["nmap"],
        collection_started_at=t1, collection_ended_at=t1 + timedelta(minutes=2),
    )
    res_fail = svc.compare_snapshots(
        workspace_id="ws_pres", baseline_snapshot_id=s_base.snapshot_id, current_snapshot_id=s_fail_tool.snapshot_id,
    )
    assert res_fail["comparison"]["compatibility_status"] == "partial_warning"
    assert res_fail["comparison"]["potentially_absent_count"] == 0
    assert res_fail["comparison"]["confirmed_absent_count"] == 0
    port_ch = next(c for c in res_fail["changes"] if c["canonical_id"] == "c_port8443")
    assert port_ch["change_type"] == ChangeType.SOURCE_UNAVAILABLE_UNCERTAIN.value
    assert "source_unavailable" in port_ch["presence_transition"]

    # 2. Strict complete-only profile rejects partial/failed snapshots
    with pytest.raises(ValueError, match="Strict complete-only"):
        svc.compare_snapshots(
            workspace_id="ws_pres", baseline_snapshot_id=s_base.snapshot_id, current_snapshot_id=s_fail_tool.snapshot_id,
            profile="strict_complete_only",
        )

    # 3. Multi-run complete absence policy: 1st complete miss -> potentially_absent; 2nd complete miss -> confirmed_absent
    t2 = t0 + timedelta(days=2)
    s_c1 = svc.create_snapshot(
        workspace_id="ws_pres", target_scope="ex.com",
        entities=[base_ents[1]],
        source_tools=["nmap", "subfinder"],
        collection_started_at=t2, collection_ended_at=t2 + timedelta(minutes=2),
    )
    res_miss1 = svc.compare_snapshots(
        workspace_id="ws_pres", baseline_snapshot_id=s_base.snapshot_id, current_snapshot_id=s_c1.snapshot_id,
        explicit_overrides={"absence_policy": "conservative_multi_run", "min_complete_misses_for_potential_absent": 1, "min_complete_misses_for_confirmed_absent": 2},
    )
    assert res_miss1["comparison"]["potentially_absent_count"] == 1
    assert any(c["change_type"] == ChangeType.POTENTIALLY_ABSENT_ASSET.value for c in res_miss1["changes"])

    t3 = t0 + timedelta(days=3)
    s_c2 = svc.create_snapshot(
        workspace_id="ws_pres", target_scope="ex.com",
        entities=[base_ents[1]],
        source_tools=["nmap", "subfinder"],
        collection_started_at=t3, collection_ended_at=t3 + timedelta(minutes=2),
    )
    res_miss2 = svc.compare_snapshots(
        workspace_id="ws_pres", baseline_snapshot_id=s_base.snapshot_id, current_snapshot_id=s_c2.snapshot_id,
        explicit_overrides={"absence_policy": "conservative_multi_run", "min_complete_misses_for_potential_absent": 1, "min_complete_misses_for_confirmed_absent": 2},
    )
    assert res_miss2["comparison"]["confirmed_absent_count"] == 1
    assert any(c["change_type"] == ChangeType.CONFIRMED_ABSENT_ASSET.value for c in res_miss2["changes"])

    # 4. Reappearance in t4 re-links exact same canonical_id while keeping earlier absence history intact
    t4 = t0 + timedelta(days=4)
    s_reapp = svc.create_snapshot(
        workspace_id="ws_pres", target_scope="ex.com",
        entities=base_ents,
        source_tools=["nmap", "subfinder"],
        collection_started_at=t4, collection_ended_at=t4 + timedelta(minutes=2),
    )
    res_reapp = svc.compare_snapshots(
        workspace_id="ws_pres", baseline_snapshot_id=s_c2.snapshot_id, current_snapshot_id=s_reapp.snapshot_id,
    )
    assert res_reapp["comparison"]["reappeared_count"] == 1
    re_ch = next(c for c in res_reapp["changes"] if c["canonical_id"] == "c_port8443")
    assert re_ch["change_type"] == ChangeType.NETWORK_SERVICE_REAPPEARED.value

    tl = svc.get_entity_timeline("c_port8443", workspace_id="ws_pres")
    assert tl["reappearance_count"] == 1
    assert len(tl["presence_history"]) >= 4
    # Observation time vs collection time vs assessment time preserved cleanly
    assert all("observed_at" in ev and "collected_at" in ev and "assessed_at" in ev for ev in tl["timeline"])


def test_multidomain_semantic_diff_noise_suppression_relationships_and_non_vuln_priority(tmp_path: Path):
    svc = _build_isolated_service(tmp_path)
    t0 = datetime(2026, 2, 1, 10, 0, tzinfo=timezone.utc)
    t1 = datetime(2026, 2, 2, 10, 0, tzinfo=timezone.utc)

    b_ents = [
        {
            "canonical_id": "dns:api.target.test",
            "entity_type": "dns_record",
            "canonical_value": "api.target.test",
            # Order permutation + minor TTL jitter <= 60s above 300s should be suppressed cleanly
            "attributes": {"record_value": ["198.51.100.2", "198.51.100.1"], "ttl": 3600},
        },
        {
            "canonical_id": "web:app.target.test/bundle.js",
            "entity_type": "js_asset",
            "canonical_value": "https://app.target.test/bundle.js",
            "content_hash": "hash_v1_aaa",
            "attributes": {
                "response_headers": {"Date": "Mon, 01 Feb 2026", "ETag": "v1", "X-Frame-Options": "SAMEORIGIN"},
                "source_map_url": "https://app.target.test/bundle.js.map",
            },
        },
        {
            "canonical_id": "api:/v1/orders",
            "entity_type": "api_endpoint",
            "canonical_value": "GET /v1/orders",
            "attributes": {"parameter_names": ["limit", "status"], "schema_hash": "sh_v1", "http_status": 200},
        },
        {
            "canonical_id": "tech:nginx:1.22",
            "entity_type": "technology",
            "canonical_value": "nginx",
            "confidence": 0.65,
            "attributes": {"version": "1.22.0", "lifecycle_status": "security_only"},
        },
        {
            "canonical_id": "infra:cdn:edge",
            "entity_type": "cdn_provider",
            "canonical_value": "app.target.test",
            "attributes": {"cdn_provider": "Fastly", "cert_fingerprint": "fp_old_111"},
        },
    ]
    b_rels = [
        {"source_canonical_id": "dns:api.target.test", "target_canonical_id": "api:/v1/orders", "relationship_type": "origin_exposes_api_endpoint", "confidence": 0.65},
    ]

    c_ents = [
        {
            "canonical_id": "dns:api.target.test",
            "entity_type": "dns_record",
            "canonical_value": "api.target.test",
            "attributes": {"record_value": ["198.51.100.1", "198.51.100.2"], "ttl": 3560},
        },
        {
            "canonical_id": "web:app.target.test/bundle.js",
            "entity_type": "js_asset",
            "canonical_value": "https://app.target.test/bundle.js",
            "content_hash": "hash_v2_bbb",
            "attributes": {
                "response_headers": {"Date": "Tue, 02 Feb 2026", "ETag": "v2", "X-Frame-Options": "SAMEORIGIN"},
                "source_map_url": "",
            },
        },
        {
            "canonical_id": "api:/v1/orders",
            "entity_type": "api_endpoint",
            "canonical_value": "GET /v1/orders",
            "attributes": {"parameter_names": ["cursor", "limit", "status"], "schema_hash": "sh_v2", "http_status": 200},
        },
        {
            "canonical_id": "tech:nginx:1.22",
            "entity_type": "technology",
            "canonical_value": "nginx",
            "confidence": 0.90,
            "attributes": {"version": "1.24.0", "lifecycle_status": "eol"},
        },
        {
            "canonical_id": "infra:cdn:edge",
            "entity_type": "cdn_provider",
            "canonical_value": "app.target.test",
            "attributes": {"cdn_provider": "Cloudflare", "cert_fingerprint": "fp_new_222"},
        },
        {
            "canonical_id": "net:port:9200",
            "entity_type": "port",
            "canonical_value": "198.51.100.10:9200",
            "confidence": 0.92,
            "source_tools": ["nmap"],
        },
    ]
    c_rels = [
        {"source_canonical_id": "dns:api.target.test", "target_canonical_id": "api:/v1/orders", "relationship_type": "origin_exposes_api_endpoint", "confidence": 0.90},
        {"source_canonical_id": "net:port:9200", "target_canonical_id": "dns:api.target.test", "relationship_type": "service_runs_on_ip", "confidence": 0.85},
    ]

    sb = svc.create_snapshot(workspace_id="ws_diff", target_scope="target.test", entities=b_ents, relationships=b_rels, collection_started_at=t0, collection_ended_at=t0)
    sc = svc.create_snapshot(workspace_id="ws_diff", target_scope="target.test", entities=c_ents, relationships=c_rels, collection_started_at=t1, collection_ended_at=t1)

    res = svc.compare_snapshots(
        workspace_id="ws_diff", baseline_snapshot_id=sb.snapshot_id, current_snapshot_id=sc.snapshot_id,
    )
    types_seen = {c["change_type"] for c in res["changes"]}
    # DNS order permutation + minor TTL jitter + volatile Date/ETag header changes must be suppressed
    assert "changed_a_record" not in types_seen
    assert "changed_ttl" not in types_seen
    assert "changed_response_headers" not in types_seen

    # Real semantic diffs must be emitted accurately
    assert ChangeType.MODIFIED_JS_CONTENT.value in types_seen
    assert ChangeType.REMOVED_SOURCE_MAP_REF.value in types_seen
    assert ChangeType.CHANGED_PARAMETER_NAMES.value in types_seen
    assert ChangeType.CHANGED_API_SCHEMA.value in types_seen
    assert ChangeType.TECH_VERSION_CHANGED.value in types_seen
    assert ChangeType.LIFECYCLE_STATUS_CHANGED.value in types_seen
    assert ChangeType.TECH_VERSION_CONFIDENCE_CHANGED.value in types_seen
    assert ChangeType.CDN_PROVIDER_CHANGED.value in types_seen
    assert ChangeType.CERTIFICATE_CHANGED.value in types_seen
    assert ChangeType.NEW_PORT_OBSERVATION.value in types_seen
    assert ChangeType.NEW_RELATIONSHIP.value in types_seen
    assert ChangeType.RELATIONSHIP_CONFIDENCE_INCREASED.value in types_seen

    # Non-vulnerability guarantee on lifecycle & tech changes
    eol_ch = next(c for c in res["changes"] if c["change_type"] == ChangeType.LIFECYCLE_STATUS_CHANGED.value)
    assert "does NOT assert vulnerability" in eol_ch["assessment_explanation"] or "zero automatic exploitability" in eol_ch["priority_reason"]

    # Bounded change intervals present on all events
    assert all(c["change_interval_start"] is not None and c["change_interval_end"] is not None for c in res["changes"])

    # Graph delta populated accurately
    gd = res["graph_delta"]
    assert len(gd["added_nodes"]) == 1
    assert len(gd["added_edges"]) == 1
    assert len(gd["changed_edges"]) == 1

    # Idempotency: re-comparing identical snapshots produces identical comparison_id and zero duplicate rows
    res2 = svc.compare_snapshots(workspace_id="ws_diff", baseline_snapshot_id=sb.snapshot_id, current_snapshot_id=sc.snapshot_id)
    assert res2["comparison"]["comparison_id"] == res["comparison"]["comparison_id"]
    with svc.repository._engine.begin() as conn:
        cnt = conn.execute(text("SELECT COUNT(*) FROM hist_change_events WHERE workspace_id='ws_diff'")).scalar()
        assert cnt == len(res["changes"])

    # Reversible assessment preserves history without deleting change/snapshot rows
    target_chid = res["changes"][0]["change_id"]
    rev = svc.reverse_assessment(target_chid, workspace_id="ws_diff", new_status="reversed", actor="tester", rationale="Expected maintenance")
    assert rev["previous_status"] == "active"
    assert rev["new_status"] == "reversed"
    detail = svc.get_change_detail(target_chid, workspace_id="ws_diff")
    assert detail["change"]["assessment_status"] == "reversed"
    assert len(detail["reversals"]) == 1


@pytest.mark.asyncio
async def test_stage7_bridge_and_host_db_reconstruction(tmp_path: Path, monkeypatch):
    iso_svc = _build_isolated_service(tmp_path)
    monkeypatch.setattr("reconx.core.evolution.service.evolution_service", iso_svc)
    # Stage 7 AttackSurfaceSnapshot bridge -> Stage 45 comparison
    db_file = tmp_path / f"st7_{uuid.uuid4().hex[:8]}.db"
    a_engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}")
    from reconx.core.database.models import BaseModel
    from reconx.core.intelligence.models import AttackSurfaceSnapshot
    from reconx.core.intelligence.historical import HistoricalIntelligenceEngine

    async with a_engine.begin() as conn:
        await conn.run_sync(BaseModel.metadata.create_all)

    Session = async_sessionmaker(a_engine, expire_on_commit=False, class_=AsyncSession)
    async with Session() as sess:
        s1 = AttackSurfaceSnapshot(
            id="st7_b1", project_id="proj_st7", label="t1",
            nodes_count=1, edges_count=0,
            snapshot_json=json.dumps({"nodes": [{"canonical_id": "n1", "entity_type": "SUBDOMAIN", "canonical_value": "a.st7.test"}], "edges": []}),
        )
        s2 = AttackSurfaceSnapshot(
            id="st7_c2", project_id="proj_st7", label="t2",
            nodes_count=2, edges_count=1,
            snapshot_json=json.dumps({"nodes": [
                {"canonical_id": "n1", "entity_type": "SUBDOMAIN", "canonical_value": "a.st7.test"},
                {"canonical_id": "n2", "entity_type": "ENDPOINT", "canonical_value": "/api/health"},
            ], "edges": [{"source_id": "n1", "target_id": "n2", "relationship_type": "HOSTS_ENDPOINT"}]}),
        )
        sess.add_all([s1, s2])
        await sess.commit()

        eng = HistoricalIntelligenceEngine(sess)
        diff = await eng.bridge_to_stage45_comparison("proj_st7", "st7_b1", "st7_c2", workspace_id=f"iso_{uuid.uuid4().hex[:6]}", dry_run=True)
        assert diff["dry_run"] is True
        assert diff["comparison"]["total_changes"] >= 1
        assert diff["comparison"]["compatibility_status"] == "partial_warning"

    await a_engine.dispose()

    # Cross-stage reconstruction from host SQLite tables (Stage 7 + Stage 38 + Stage 42 + Stage 43 + Stage 44)
    recon_db = tmp_path / f"cross_{uuid.uuid4().hex[:8]}.db"
    syn = create_engine(f"sqlite:///{recon_db}")
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from migrations.versions.p400_34_stage43_universal_dedup_identity import upgrade as up43
    from migrations.versions.p400_35_stage44_cross_source_correlation import upgrade as up44
    from migrations.versions.p400_36_stage45_historical_comparison_evolution import upgrade as up45

    with syn.begin() as conn:
        mc = MigrationContext.configure(conn)
        with Operations.context(mc):
            up43()
            up44()
            up45()
        conn.execute(text("CREATE TABLE IF NOT EXISTS th_tool_records (tool_id TEXT, overall_health TEXT, execution_readiness TEXT, detected_version TEXT)"))
        conn.execute(text("INSERT INTO th_tool_records VALUES ('nmap', 'unavailable', 'unavailable', NULL)"))
        conn.execute(text("INSERT INTO dedup_canonical_entities (canonical_id, workspace_id, entity_type, canonical_key, canonical_value, display_value, normalized_attributes_json, identity_confidence, first_observed_at, last_observed_at, updated_at) VALUES ('c_s43_1', 'default', 'hostname', 'api.cross.test', 'api.cross.test', 'api.cross.test', '{}', 0.9, '2026-01-01T00:00:00Z', '2026-01-02T00:00:00Z', '2026-01-02T00:00:00Z')"))

    snap, ents, rels, srcs = SnapshotAssembler.reconstruct_from_host_db(engine=syn, workspace_id="default", target_scope="cross.test")
    assert snap.is_reconstructed is True
    assert "nmap" in snap.unavailable_tools
    assert snap.completeness_state == SnapshotCompleteness.INCOMPLETE_SOURCE_FAILURE
    assert any(e.canonical_id == "c_s43_1" for e in ents)

    # Cloning snapshot entities via model_dump (which includes prior se_id) into a new snapshot must not drop rows on PK collision
    iso_svc.repository.save_snapshot_bundle(snap, ents, rels, srcs)
    s_next = iso_svc.create_snapshot(
        workspace_id="default",
        target_scope="cross.test",
        entities=[*[e.model_dump() for e in ents], {"canonical_id": "c_added", "entity_type": "hostname", "canonical_value": "new.cross.test"}],
    )
    clone_cmp = iso_svc.compare_snapshots(workspace_id="default", baseline_snapshot_id=snap.snapshot_id, current_snapshot_id=s_next.snapshot_id)
    assert clone_cmp["comparison"]["new_assets_count"] == 1
    assert clone_cmp["comparison"]["no_longer_observed_count"] == 0


def test_parameter_registry_parity_precedence_cli_and_dashboard_v2(tmp_path: Path, monkeypatch):
    schema = parameter_registry.get_schema("evolution")
    assert schema is not None
    assert schema.total_parameters == 64
    assert schema.boolean_count == 43
    assert schema.non_boolean_count == 21
    assert schema.unsupported_count == 0
    assert len(EVOLUTION_PROFILES) == 5
    assert len(MANDATORY_EVOLUTION_GUARDS) == 5

    # Omitted vs explicit OFF vs ON precedence
    cfg_def, flags_def, _ = resolve_stage45_config()
    assert cfg_def.emit_change_intervals_only is True
    assert flags_def["emit_change_intervals_only"].source == "system_default"

    cfg_off, flags_off, _ = resolve_stage45_config(explicit_overrides={"enable_attribute_diff": False})
    assert cfg_off.enable_attribute_diff is False
    assert flags_off["enable_attribute_diff"].source == "explicit_override"

    with pytest.raises(ValueError, match="Mandatory safety guard"):
        resolve_stage45_config(explicit_overrides={"forbid_missing_equals_deleted": False})

    # CLI parity on isolated temp service
    svc = _build_isolated_service(tmp_path)
    monkeypatch.setattr("reconx.cli.evolution.evolution_service", svc)
    runner = CliRunner()

    r_prof = runner.invoke(cli_app, ["evolution", "profiles", "--json-out"])
    assert r_prof.exit_code == 0
    assert json.loads(r_prof.stdout)["schema_summary"]["total_parameters"] == 64

    svc.create_snapshot(workspace_id="cli_ws", target_scope="cli.test", entities=[{"canonical_id": "c1", "entity_type": "hostname", "canonical_value": "a.cli.test"}])
    svc.create_snapshot(workspace_id="cli_ws", target_scope="cli.test", entities=[{"canonical_id": "c1", "entity_type": "hostname", "canonical_value": "a.cli.test"}, {"canonical_id": "c2", "entity_type": "url", "canonical_value": "https://a.cli.test/v2"}])

    r_cmp = runner.invoke(cli_app, ["evolution", "compare", "-w", "cli_ws", "--set", "compare_complete_only=true", "--json-out"])
    assert r_cmp.exit_code == 0
    cmp_out = json.loads(r_cmp.stdout)
    assert cmp_out["comparison"]["new_assets_count"] == 1

    r_tl = runner.invoke(cli_app, ["evolution", "timeline", "c2", "-w", "cli_ws", "--json-out"])
    assert r_tl.exit_code == 0
    tl_out = json.loads(r_tl.stdout)
    assert tl_out["observation_events_count"] >= 2
    assert any(ev["event_kind"] == "new_url" for ev in tl_out["timeline"])

    cid_cmp = cmp_out["comparison"]["comparison_id"]
    chid = cmp_out["changes"][0]["change_id"]
    assert runner.invoke(cli_app, ["evolution", "overview", "-w", "cli_ws", "--json-out"]).exit_code == 0
    assert runner.invoke(cli_app, ["evolution", "snapshots", "-w", "cli_ws", "--json-out"]).exit_code == 0
    assert runner.invoke(cli_app, ["evolution", "completeness", "-w", "cli_ws", "--json-out"]).exit_code == 0
    assert runner.invoke(cli_app, ["evolution", "changes", "-w", "cli_ws", "--json-out"]).exit_code == 0
    assert runner.invoke(cli_app, ["evolution", "inspect", chid, "-w", "cli_ws", "--json-out"]).exit_code == 0
    assert runner.invoke(cli_app, ["evolution", "graph-delta", cid_cmp, "-w", "cli_ws", "--json-out"]).exit_code == 0
    r_rev = runner.invoke(cli_app, ["evolution", "reverse", chid, "-w", "cli_ws", "--status", "reversed", "--json-out"])
    assert r_rev.exit_code == 0
    assert json.loads(r_rev.stdout)["new_status"] == "reversed"
    r_bf = runner.invoke(cli_app, ["evolution", "backfill", "-w", "cli_ws", "--dry-run", "--json-out"])
    assert r_bf.exit_code == 0
    assert json.loads(r_bf.stdout)["dry_run"] is True
    assert runner.invoke(cli_app, ["evolution", "jobs", "-w", "cli_ws", "--json-out"]).exit_code == 0
    assert runner.invoke(cli_app, ["evolution", "export", "-w", "cli_ws", "--fmt", "markdown"]).exit_code == 0

    # Dashboard V2 HTML/Catalog/JS syntax parity
    dash = (ROOT / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html").read_text(encoding="utf-8")
    assert "id=\"stage45HistorySection\"" in dash
    assert "refreshStage45All" in dash
    m = re.search(r"const TOOL_PARAMETER_CATALOG = (\{.*?\});\s*$", dash, flags=re.MULTILINE)
    assert m is not None
    cat = json.loads(m.group(1))
    assert "evolution" in cat
    evo_cat = cat["evolution"]
    assert evo_cat["total_parameters"] == schema.total_parameters
    assert evo_cat["boolean_count"] == schema.boolean_count
    assert evo_cat["non_boolean_count"] == schema.non_boolean_count
    cat_ids = {p["id"].split(".", 1)[1] for p in evo_cat["parameters"]}
    assert cat_ids == set(schema.parameters.keys())
    for g in MANDATORY_EVOLUTION_GUARDS:
        assert f"'evolution.{g}'" in dash

    scripts = re.findall(r"<script(?:\s+[^>]*)?>(.*?)</script>", dash, flags=re.DOTALL | re.IGNORECASE)
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as tf:
        tf.write("\n".join(scripts))
        fname = tf.name
    try:
        node_res = subprocess.run(["node", "--check", fname], capture_output=True, text=True)
        assert node_res.returncode == 0, node_res.stderr
    finally:
        Path(fname).unlink(missing_ok=True)
