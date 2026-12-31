"""
ReconX Stage 50 — Complete Platform Integration, End-to-End Scenarios A–J,
CLI/API/Dashboard V2 Parity, Tool Boolean Toggle Persistence, Security & Benchmark Certification.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import tracemalloc
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, inspect, text
from typer.testing import CliRunner

from reconx.api.dependencies import get_current_user, require_operator
from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.config.settings import BASE_DIR
from reconx.core.api_parameters.service import ApiParameterService
from reconx.core.api_schema.models import SourceKind
from reconx.core.api_schema.service import ApiSchemaService
from reconx.core.correlation import (
    CorrelationFactInput,
    CorrelationRelationshipType as RT,
    CorrelationRepository,
    CorrelationService,
)
from reconx.core.database.models import User
from reconx.core.deduplication import (
    DedupRepository,
    DeduplicationService,
)
from reconx.core.evolution import (
    EvolutionRepository,
    HistoricalEvolutionService,
    SnapshotEntityEntry,
)
from reconx.core.graph_explorer import (
    GraphExplorerService,
    GraphProjectionType,
    GraphVisualizationRepository,
)
from reconx.core.parameters.registry import parameter_registry
from reconx.core.repo_intel import RepoIntelService
from reconx.core.tech_intel.service import TechIntelService
from reconx.core.tech_lifecycle import TechLifecycleRepository
from reconx.core.tech_lifecycle.service import TechLifecycleService
from reconx.core.tool_health import ToolHealthRepository, ToolHealthService
from reconx.core.tools.registry import tool_registry
from reconx.core.unified_workflow import (
    AiTaskType,
    EvidenceCategory,
    IntegrityState,
    ReportCustomizationContract,
    ReportFormat,
    ReportType,
    Stage49SecurityError,
    UnifiedWorkflowConfig,
    UnifiedWorkflowOrchestrator,
    UnifiedWorkflowStatus,
)
from reconx.core.visual_intel import VisualIntelService
from tests.unit.test_stage48_visual_intel import _png_bytes


def _create_full_migrated_db(tmp_path: Path):
    """Run Alembic upgrade head against an isolated temporary SQLite file."""
    db_file = tmp_path / f"stage50_full_{uuid.uuid4().hex[:8]}.db"
    db_url = f"sqlite:///{db_file}"
    env = os.environ.copy()
    env["DATABASE_URL"] = db_url
    res = subprocess.run(
        [sys.executable, "-m", "alembic", "-x", f"sqlalchemy.url={db_url}", "upgrade", "head"],
        cwd=str(BASE_DIR),
        env=env,
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"Alembic upgrade head failed: {res.stderr}\n{res.stdout}"
    engine = create_engine(db_url)
    return db_file, db_url, engine


def test_scenario_a_through_d_cross_stage_e2e_pipeline(tmp_path: Path):
    """Scenarios A, B, C, D: full multi-stage intelligence chain on a unified Alembic DB."""
    db_file, db_url, engine = _create_full_migrated_db(tmp_path)
    ws = "ws_stage50_e2e"
    target = "acme-corp.example"

    # Seed lightweight Stage 7 observations for downstream Stage 44–49 readers
    with engine.begin() as conn:
        cols = {row[1] for row in conn.execute(text("PRAGMA table_info(assets)")).fetchall()}
        if {"id", "asset_type", "value"}.issubset(cols):
            # Ensure project exists if FK constrained
            proj_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(projects)")).fetchall()}
            if "id" in proj_cols and "name" in proj_cols:
                conn.execute(
                    text("INSERT OR IGNORE INTO projects (id, name, scope) VALUES (:id, :name, :scope)")
                    if "scope" in proj_cols
                    else text("INSERT OR IGNORE INTO projects (id, name) VALUES (:id, :name)"),
                    {"id": "proj_50", "name": "Stage 50 E2E", "scope": target},
                )

    # ── Scenario B: API Schema -> API Parameters -> Tech Fingerprinting -> Lifecycle ──
    openapi_spec = json.dumps({
        "openapi": "3.0.3",
        "info": {"title": "Acme Portal API", "version": "1.2.0"},
        "servers": [{"url": "https://api.acme-corp.example"}],
        "paths": {
            "/v1/orders": {
                "get": {
                    "parameters": [
                        {"name": "status_filter", "in": "query", "schema": {"type": "string"}},
                        {"name": "limit", "in": "query", "schema": {"type": "integer"}},
                    ],
                    "responses": {"200": {"description": "OK"}},
                }
            }
        },
    })
    s35 = ApiSchemaService(db_url=db_url)
    sch_sess = s35.import_raw_specs(
        target=f"https://api.{target}/openapi.json",
        raw_specs=[(f"https://api.{target}/openapi.json", openapi_spec, SourceKind.INLINE)],
        profile="passive_local",
    )
    assert sch_sess.status in ("completed", "partially_completed")

    s36 = ApiParameterService(db_url=db_url)
    p_sess = s36.build_inventory(
        target=target,
        profile="passive_standard",
        raw_urls=[f"https://api.{target}/v1/orders?status_filter=open&limit=25"],
        raw_js_sources=[(f"https://app.{target}/app.js", "fetch('/v1/orders?status_filter=open&api_token=secret123');")],
    )
    assert p_sess.status in ("completed", "partially_completed")

    # ── Scenario C: Tech Intel + Lifecycle + Repo Metadata + Visual Intel ──
    s38 = TechIntelService(db_url=db_url)
    tech_sess = s38.build_technology_inventory(
        target=target,
        profile="passive_standard",
        raw_http_responses=[
            {
                "url": f"https://app.{target}/",
                "status_code": 200,
                "headers": {"Server": "nginx/1.18.0", "X-Powered-By": "Express"},
                "body": "<html><head><title>Acme Sign In</title></head><body><script src='https://app.acme-corp.example/app.js'></script></body></html>",
            }
        ],
    )
    assert tech_sess.status == "completed"

    s41 = TechLifecycleService(repository=TechLifecycleRepository(engine=engine))
    tl_sess = s41.evaluate_target(
        target=target,
        profile="passive_local_only",
        raw_detections=[{"product": "nginx", "version": "1.18.0", "asset": f"https://app.{target}/"}],
        persist=True,
    )
    assert tl_sess.status == "completed"

    s47 = RepoIntelService(engine)
    fake_tok = "ghp_" + "A1B2C3D4E5F6G7H8I9J0K1L2"
    r47 = s47.run_analysis(
        workspace_id=ws,
        target_scope=target,
        texts=[{
            "source_url": f"https://app.{target}/.env.sample",
            "content": f"SOURCE_REPO=https://github.com/acme-corp/portal\nDEMO_TOKEN={fake_tok}\n",
            "discovery_method": "config_artifact",
        }],
        manifests=[{
            "source_url": f"https://app.{target}/package.json",
            "filename": "package.json",
            "content": json.dumps({"name": "acme-portal", "version": "2.1.0", "dependencies": {"react": "18.2.0"}}),
        }],
        include_db_passive=False,
    )
    assert fake_tok not in json.dumps(r47)
    assert r47["counts"]["repositories"] >= 1

    s48 = VisualIntelService(engine, artifact_dir=tmp_path / "vis_arts")
    r48 = s48.run_visual_analysis(
        workspace_id=ws,
        target_scope=target,
        offline_fixtures=[{
            "url": f"https://app.{target}/login",
            "final_url": f"https://app.{target}/login",
            "page_title": "Acme Portal Sign In",
            "status_code": 200,
            "html_text": "<h1>Sign In to Acme Portal</h1><form><input type='password'/></form>",
            "png_bytes": _png_bytes((15, 23, 42)),
            "viewport": "desktop",
        }],
    )
    assert len(r48["captures"]) == 1

    # ── Scenario D: Dedup -> Correlation -> Historical Snapshot Evolution -> Graph Explorer ──
    dedup = DeduplicationService(repository=DedupRepository(engine=engine))
    d1 = dedup.ingest_observation({
        "workspace_id": ws,
        "target_scope": target,
        "source_stage": "stage2",
        "source_tool": "subfinder",
        "entity_type": "subdomain",
        "raw_value": f"API.{target}.",
        "confidence": 0.88,
    })
    d2 = dedup.ingest_observation({
        "workspace_id": ws,
        "target_scope": target,
        "source_stage": "stage14",
        "source_tool": "dnsx",
        "entity_type": "subdomain",
        "raw_value": f"api.{target}",
        "confidence": 0.94,
    })
    assert d1["canonical_entity"]["canonical_id"] == d2["canonical_entity"]["canonical_id"]
    bundle = dedup.get_entity(d1["canonical_entity"]["canonical_id"], workspace_id=ws)
    assert bundle is not None and len(bundle.observations) == 2

    corr = CorrelationService(repository=CorrelationRepository(engine=engine))
    c_job = corr.run_correlation(
        workspace_id=ws,
        target_scope=target,
        facts=[
            CorrelationFactInput(
                workspace_id=ws,
                target_scope=target,
                source_stage="stage14",
                source_tool="dnsx",
                source_entity_type="hostname",
                source_value=f"api.{target}",
                target_entity_type="ipv4",
                target_value="93.184.216.34",
                fact_kind=RT.HOSTNAME_RESOLVES_TO_IP.value,
                attributes={"relationship_type": RT.HOSTNAME_RESOLVES_TO_IP.value},
                evidence_ref="dnsx_a_1",
            ),
            CorrelationFactInput(
                workspace_id=ws,
                target_scope=target,
                source_stage="stage33",
                source_tool="js_endpoints",
                source_entity_type="js_asset",
                source_value=f"https://app.{target}/app.js",
                target_entity_type="api_endpoint",
                target_value=f"https://api.{target}/v1/orders",
                fact_kind=RT.ASSET_REFERENCES_API_ENDPOINT.value,
                attributes={"relationship_type": RT.ASSET_REFERENCES_API_ENDPOINT.value},
                evidence_ref="js_ast_1",
            ),
        ],
    )
    assert c_job.status == "completed"
    corr_ov = corr.get_overview(ws)
    assert corr_ov["total_relationships"] >= 1

    evo = HistoricalEvolutionService(repository=EvolutionRepository(engine=engine))
    snap1 = evo.create_snapshot(
        workspace_id=ws,
        target_scope=target,
        entities=[
            SnapshotEntityEntry(
                canonical_id="ent_api",
                entity_type="subdomain",
                canonical_value=f"api.{target}",
                attributes={"ip": "93.184.216.34"},
            )
        ],
    )
    snap2 = evo.create_snapshot(
        workspace_id=ws,
        target_scope=target,
        entities=[
            SnapshotEntityEntry(
                canonical_id="ent_api",
                entity_type="subdomain",
                canonical_value=f"api.{target}",
                attributes={"ip": "93.184.216.99"},
            ),
            SnapshotEntityEntry(
                canonical_id="ent_admin",
                entity_type="subdomain",
                canonical_value=f"admin.{target}",
                attributes={"ip": "93.184.216.100"},
            ),
        ],
    )
    cmp_res = evo.compare_snapshots(
        workspace_id=ws,
        baseline_snapshot_id=snap1.snapshot_id,
        current_snapshot_id=snap2.snapshot_id,
    )
    assert len(cmp_res["changes"]) >= 2

    graph = GraphExplorerService(repository=GraphVisualizationRepository(engine=engine))
    g_ov = graph.get_overview(ws, target_scope=target)
    assert g_ov["graph_nodes"] >= 2
    g_q = graph.query_graph(
        workspace_id=ws,
        explicit_overrides={"target_scope": target, "projection": GraphProjectionType.FULL.value},
    )
    assert len(g_q["nodes"]) >= 2 and len(g_q["edges"]) >= 1
    assert '"nodes"' in graph.export_graph(workspace_id=ws, target_scope=target, fmt="json")


def test_scenario_e_tool_health_and_boolean_toggle_persistence_lifecycle(tmp_path: Path, monkeypatch):
    """Scenario E: Verify 23 tools health, 38 schemas, and ON -> Save -> Reload -> OFF -> Reset parity."""
    _, _, engine = _create_full_migrated_db(tmp_path)
    monkeypatch.setenv("RECONX_CONFIG_DIR", str(tmp_path / "param_cfg"))
    # Redirect singleton persistence dir to isolated tmp_path
    orig_dir = parameter_registry.persistence.storage_dir
    parameter_registry.persistence.storage_dir = tmp_path / "param_cfg"
    parameter_registry.persistence.storage_dir.mkdir(parents=True, exist_ok=True)

    admin = User(
        id="u50_admin",
        username="stage50_admin",
        email="stage50@reconx.local",
        password_hash="h",
        role="admin",
        is_active=True,
    )
    fastapi_app.dependency_overrides[get_current_user] = lambda: admin
    fastapi_app.dependency_overrides[require_operator] = lambda: admin

    try:
        # 1. Stage 42 tool health audit (evaluates full 72-entry platform + external tool/provider catalog)
        th_svc = ToolHealthService(repository=ToolHealthRepository(engine=engine))
        sess = th_svc.run_health_audit(profile="quick_local_health")
        assert len(tool_registry.list_tools()) == 23
        assert len(sess.tools) >= 72
        assert {t["id"] for t in tool_registry.list_tools()}.issubset({t.tool_id for t in sess.tools})

        client = TestClient(fastapi_app)

        # 2. Coverage audit across all 23 tools + 15 subsystems = 38
        cov = client.get("/api/v1/parameters/audit/coverage")
        assert cov.status_code == 200
        cov_data = cov.json()
        assert cov_data["total_registered_tools"] == 23
        assert cov_data["total_subsystem_engines"] == 15
        assert cov_data["total_all_registered_schemas"] == 38
        assert len(cov_data["tools"]) == 23
        assert len(cov_data["subsystems"]) == 15
        assert cov_data["total_all_parameters"] == 1172
        assert cov_data["total_all_boolean_switches"] == 743

        # 3. Boolean switch ON -> Persist -> Build -> Reload -> OFF -> Persist -> Build -> Reset
        put_on = client.put(
            "/api/v1/parameters/subfinder/config",
            json={"preset": "default", "options": {"subfinder.recursive": True, "subfinder.all": False}},
        )
        assert put_on.status_code == 200
        assert put_on.json()["options"]["recursive"] is True
        assert put_on.json()["options"]["all"] is False

        # Reload saved config & build arguments using persisted values
        get_on = client.get("/api/v1/parameters/subfinder/config?preset=default")
        assert get_on.status_code == 200
        assert get_on.json()["options"]["recursive"] is True
        assert get_on.json()["options"]["all"] is False

        build_on = client.post(
            "/api/v1/parameters/subfinder/build",
            json={"target": "example.com", "options": {}},
        )
        assert build_on.status_code == 200
        cmd_on = build_on.json()["command_args"]
        assert "-recursive" in cmd_on
        assert "-all" not in cmd_on

        # Switch OFF -> Persist -> Build -> Verify removal
        put_off = client.put(
            "/api/v1/parameters/subfinder/config",
            json={"preset": "default", "options": {"subfinder.recursive": False, "subfinder.all": True}},
        )
        assert put_off.status_code == 200
        build_off = client.post(
            "/api/v1/parameters/subfinder/build",
            json={"target": "example.com", "options": {}},
        )
        assert build_off.status_code == 200
        cmd_off = build_off.json()["command_args"]
        assert "-recursive" not in cmd_off
        assert "-all" in cmd_off

        # Unknown parameter MUST be rejected explicitly (EXT-003), never silently discarded
        build_unk = client.post(
            "/api/v1/parameters/subfinder/build",
            json={"target": "example.com", "options": {"shodan_key": "SHODAN_SECRET_VALUE_999"}},
        )
        assert build_unk.status_code == 422

        # Real secret masking in redacted_preview using a registered secret parameter
        build_sec = client.post(
            "/api/v1/parameters/gobuster/build",
            json={"target": "example.com", "options": {"username": "testuser", "password": "GOBUSTER_SECRET_VALUE_999"}},
        )
        assert build_sec.status_code == 200
        assert "GOBUSTER_SECRET_VALUE_999" not in build_sec.json()["redacted_preview"]
        assert "***REDACTED***" in build_sec.json()["redacted_preview"]

        # Reset defaults
        rst = client.post("/api/v1/parameters/subfinder/config/reset?preset=default")
        assert rst.status_code == 200
        assert rst.json()["status"] == "reset"
        assert client.get("/api/v1/parameters/subfinder/config?preset=default").json()["options"] == {}

        # Retired tool enforcement
        nuclei_schema = parameter_registry.get_schema("nuclei")
        assert nuclei_schema is not None and nuclei_schema.is_retired is True
        assert nuclei_schema.total_parameters == 0
    finally:
        fastapi_app.dependency_overrides.clear()
        parameter_registry.persistence.storage_dir = orig_dir


def test_scenario_f_unified_workflow_evidence_ai_and_reports(tmp_path: Path):
    """Scenario F: Stage 49 orchestrator execution, evidence integrity, offline AI & 5 export formats."""
    _, _, engine = _create_full_migrated_db(tmp_path)
    orch = UnifiedWorkflowOrchestrator(engine, evidence_dir=tmp_path / "ev", report_dir=tmp_path / "rep")
    ws = "ws_stage50_wf"

    run = orch.execute_workflow(
        template_id="comprehensive_intelligence_workflow",
        target_scope="acme-corp.example",
        workspace_id=ws,
        profile="balanced_passive_orchestration",
    )
    assert run.status in (
        UnifiedWorkflowStatus.COMPLETED,
        UnifiedWorkflowStatus.COMPLETED_WITH_WARNINGS,
        UnifiedWorkflowStatus.PARTIALLY_COMPLETED,
    )
    assert len(run.steps) >= 8

    # Store evidence -> verify SHA-256 chain
    ev = orch.evidence.store_and_index_evidence(
        workspace_id=ws,
        target_scope="acme-corp.example",
        evidence_type=EvidenceCategory.TECH_FINGERPRINT_EVIDENCE,
        source_tool="tech_intel",
        payload={"product": "nginx", "version": "1.18.0", "token": "ghp_1234567890abcdefghijklmnop"},
    )
    assert "ghp_1234567890" not in orch.evidence.read_artifact_safe(ev.evidence_id, workspace_id=ws)
    assert orch.evidence.verify_integrity(ev.evidence_id, workspace_id=ws)["status"] == IntegrityState.VERIFIED.value
    assert orch.evidence.verify_workspace(workspace_id=ws)["counts"]["verified"] >= 1

    # Local AI grounded offline fallback + NL assistant
    syn = orch.synthesizer.synthesize(workspace_id=ws, target_scope="acme-corp.example")
    aia = orch.ai_engine.assess(
        workspace_id=ws,
        target_scope="acme-corp.example",
        task_type=AiTaskType.INTELLIGENCE_SUMMARIZATION,
        synthesis=syn,
        config=UnifiedWorkflowConfig(enable_local_ai=False),
    )
    assert aia.ai_generated is False and len(aia.summary) > 10

    nl = orch.nl_assistant.query(
        question="What technologies and evidence were collected?",
        workspace_id=ws,
        target_scope="acme-corp.example",
    )
    assert "observed_facts" in nl and len(nl["observed_facts"]) >= 1

    # Report generation across all 5 formats
    for fmt in (ReportFormat.JSON, ReportFormat.MARKDOWN, ReportFormat.HTML, ReportFormat.CSV, ReportFormat.BURP_XML):
        rec, rendered = orch.reporting.generate_and_persist(
            ReportCustomizationContract(
                workspace_id=ws,
                target_scope="acme-corp.example",
                report_type=ReportType.EXECUTIVE_INTELLIGENCE,
                output_format=fmt,
                redaction_profile="strict",
            )
        )
        assert rec.file_rel_path and (tmp_path / "rep" / rec.file_rel_path).exists()
        assert orch.reporting.verify_report_integrity(rec.report_id, workspace_id=ws)["status"] == IntegrityState.VERIFIED.value
        assert len(rendered) > 20


def test_scenario_g_security_rbac_ssrf_traversal_and_auth_enforcement(tmp_path: Path, monkeypatch):
    """Scenario G: Opt-in token enforcement 401, viewer 403, SSRF blocking & path traversal blocking."""
    monkeypatch.setenv("RECONX_DEV_AUTO_LOGIN", "false")
    fastapi_app.dependency_overrides.clear()
    client = TestClient(fastapi_app)

    # Unauthenticated requests fail cleanly when RECONX_DEV_AUTO_LOGIN is explicitly disabled
    assert client.get("/api/v1/tools").status_code == 401
    assert client.get("/api/v1/parameters/subfinder/config").status_code == 401
    assert client.get("/api/v1/stage49/overview").status_code == 401

    # Viewer role rejected on operator-only mutations (403)
    viewer = User(id="u_view", username="viewer", email="v@reconx.local", password_hash="h", role="viewer", is_active=True)
    fastapi_app.dependency_overrides[get_current_user] = lambda: viewer
    try:
        assert client.put("/api/v1/parameters/subfinder/config", json={"options": {"all": True}}).status_code == 403
        assert client.post("/api/v1/tools/subfinder/run", json={"target": "example.com"}).status_code == 403
        assert client.post(
            "/api/v1/stage49/workflows/run",
            json={"template_id": "comprehensive_intelligence_workflow", "target_scope": "example.com"},
        ).status_code == 403
    finally:
        fastapi_app.dependency_overrides.clear()

    # SSRF target blocking on tool execution
    op = User(id="u_op", username="operator", email="o@reconx.local", password_hash="h", role="operator", is_active=True)
    fastapi_app.dependency_overrides[get_current_user] = lambda: op
    fastapi_app.dependency_overrides[require_operator] = lambda: op
    try:
        for ssrf_target in ("127.0.0.1", "http://169.254.169.254/latest/meta-data/"):
            res = client.post("/api/v1/tools/httpx/run", json={"target": ssrf_target})
            assert res.status_code in (400, 403, 422), f"SSRF not blocked for {ssrf_target}: {res.status_code}"
    finally:
        fastapi_app.dependency_overrides.clear()

    # Path traversal & cloud AI SSRF guard on Stage 49
    _, _, engine = _create_full_migrated_db(tmp_path)
    orch = UnifiedWorkflowOrchestrator(engine, evidence_dir=tmp_path / "ev", report_dir=tmp_path / "rep")
    with pytest.raises(Stage49SecurityError):
        orch.ai_providers.detect_status(UnifiedWorkflowConfig(local_ai_endpoint="https://169.254.169.254/"))
    with pytest.raises(Stage49SecurityError):
        orch.ai_providers.detect_status(UnifiedWorkflowConfig(local_ai_endpoint="https://api.anthropic.com/"))
    from reconx.core.unified_workflow import resolve_safe_storage_file
    with pytest.raises(Stage49SecurityError):
        resolve_safe_storage_file(tmp_path / "ev", "../../etc/passwd")


def test_scenario_h_i_j_cli_dashboard_v2_parity_and_scale_benchmark(tmp_path: Path):
    """Scenarios H/I/J: CLI help parity, Dashboard V2 clean state & wiring, DB table count, benchmark."""
    runner = CliRunner()
    for cmd_group in (
        ["parameter", "--help"],
        ["tool-health", "--help"],
        ["dedup", "--help"],
        ["correlation", "--help"],
        ["evolution", "--help"],
        ["graph", "--help"],
        ["repo", "--help"],
        ["visual", "--help"],
        ["workflow", "--help"],
        ["ai", "--help"],
    ):
        res = runner.invoke(cli_app, cmd_group)
        assert res.exit_code == 0, f"CLI {cmd_group} failed: {res.output}"

    dash_html = (BASE_DIR / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html").read_text(encoding="utf-8")
    # 1. Verify no stale hardcoded fake operational numbers/logs remain
    for stale in ("scanme.nmap.com", "Q3 / 2625", "45.33.32.156", "pentdash@kali", "Completed at 11:54:33", 'id="subdomainsCount">7<', 'id="fuzzingCount">12<', 'id="findingsCount">4<'):
        assert stale not in dash_html, f"Stale hardcoded operational artifact found in Dashboard V2: {stale}"

    # 2. Verify backend config persistence, auth headers & all stage panels intact
    assert "/api/v1/parameters/${encodeURIComponent(toolId)}/config" in dash_html
    assert "/api/v1/parameters/${encodeURIComponent(tid)}/config" in dash_html
    assert "syncToolConfigToBackend" in dash_html
    assert "hydrateToolConfigsFromBackend" in dash_html
    assert "fetch('/api/v1/stage49/workflows/run', { method: 'POST', headers: getAuthHeaders()" in dash_html
    assert "const TOOL_PARAMETER_CATALOG =" in dash_html

    # 3. Verify fresh migrated DB contains >= 220 tables cleanly and benchmark dedup/graph latency
    _, _, engine = _create_full_migrated_db(tmp_path)
    insp = inspect(engine)
    tables = insp.get_table_names()
    assert len(tables) >= 220

    tracemalloc.start()
    t0 = time.perf_counter()
    dedup = DeduplicationService(repository=DedupRepository(engine=engine))
    for i in range(60):
        dedup.ingest_observation({
            "workspace_id": "ws_bench",
            "target_scope": "bench.example",
            "source_stage": "stage2",
            "source_tool": "subfinder",
            "entity_type": "subdomain",
            "raw_value": f"svc-{i % 20}.bench.example",
            "confidence": 0.9,
        })
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert len(dedup.list_entities(workspace_id="ws_bench")) == 20
    assert elapsed_ms < 10000.0
    assert peak_bytes < 128 * 1024 * 1024
