"""
Stage 49 Functional & End-to-End Tests (Section 25 Tests 1–7, 10–11):
Templates A–H, DAG Cycles, Freshness Reuse, Precedence, Checkpointing & Restart Resume,
Partial Failures, Mandatory Failures & Cancellation.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
import pytest
from sqlalchemy import create_engine, text

from reconx.core.unified_workflow import (
    ConfigOrigin,
    DependencyAwarePlanner,
    EvidenceCategory,
    EvidenceFreshnessState,
    MANDATORY_STAGE49_GUARDS,
    Stage49SecurityError,
    UnifiedStepStatus,
    UnifiedWorkflowConfig,
    UnifiedWorkflowOrchestrator,
    UnifiedWorkflowStatus,
    WorkflowStepContract,
    resolve_workflow_config,
)


def _create_isolated_stage49_db(tmp_path: Path):
    db_file = tmp_path / "stage49_isolated.db"
    engine = create_engine(f"sqlite:///{db_file}")
    migs_dir = Path(__file__).resolve().parents[2] / "migrations" / "versions"
    for fname in (
        "p400_38_stage47_repository_metadata_intelligence.py",
        "p400_39_stage48_visual_content_intelligence.py",
        "p400_40_stage49_unified_workflow_ai_evidence_reporting.py",
    ):
        spec = importlib.util.spec_from_file_location(fname.replace(".py", ""), migs_dir / fname)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with engine.begin() as conn:
            ctx = MigrationContext.configure(conn)
            op = Operations(ctx)
            orig = mod.op
            mod.op = op
            try:
                mod.upgrade()
            finally:
                mod.op = orig
    # Create lightweight Stage 7 legacy web_endpoints table for synthesis/Burp XML tests
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE IF NOT EXISTS assets (id TEXT PRIMARY KEY, asset_type TEXT, value TEXT)"))
        conn.execute(text("CREATE TABLE IF NOT EXISTS web_endpoints (id TEXT PRIMARY KEY, normalized_url TEXT)"))
        conn.execute(text("INSERT INTO assets VALUES ('a1', 'subdomain', 'api.example.com')"))
        conn.execute(text("INSERT INTO web_endpoints VALUES ('w1', 'https://api.example.com/v1/health')"))
    return engine


def test_all_8_templates_e2e_dag_cycles_and_config_precedence(tmp_path: Path):
    engine = _create_isolated_stage49_db(tmp_path)
    orch = UnifiedWorkflowOrchestrator(
        engine,
        evidence_dir=tmp_path / "ev",
        report_dir=tmp_path / "rep",
    )

    # 1. Execute all 8 builtin templates A–H cleanly (E2E Tests 1–7 + Comprehensive)
    tmpls = orch.templates.list_templates()
    assert len(tmpls) == 8
    for tmpl in tmpls:
        res = orch.execute_workflow(
            template_id=tmpl.template_id,
            target_scope="example.com",
            workspace_id="ws_e2e",
            config_overrides={"allow_step_reuse": False},
        )
        assert res.status in (UnifiedWorkflowStatus.COMPLETED, UnifiedWorkflowStatus.COMPLETED_WITH_WARNINGS), (
            f"Template {tmpl.template_id} failed: {res.errors}"
        )
        assert res.progress_pct == 100.0
        assert len(res.evidence_ids) >= 1

    # 2. Template cloning & safe YAML import/export preserving immutable builtins
    cloned = orch.templates.clone_template(
        "domain_intelligence_workflow",
        new_template_id="domain_custom_v1",
        new_name="Custom Domain Pipeline",
        disabled_steps=["permutation_discovery"],
    )
    yaml_blob = orch.templates.export_template(cloned, fmt="yaml")
    reimported = orch.templates.import_template(yaml_blob, fmt="yaml")
    assert reimported.is_builtin is False
    assert reimported.cloned_from == "domain_intelligence_workflow"
    assert any(s.step_id == "permutation_discovery" and not s.enabled for s in reimported.steps)

    # 3. DAG cycle & missing dependency detection
    cyclic_steps = [
        WorkflowStepContract(step_id="s1", name="S1", capability_id="dns_intel", tool_id="dnsx", depends_on=["s2"]),
        WorkflowStepContract(step_id="s2", name="S2", capability_id="ip_asn_intel", tool_id="asn_intel", depends_on=["s1"]),
    ]
    bad_plan = DependencyAwarePlanner.build_plan(
        workflow_id="bad_wf",
        template_id=None,
        target_scope="example.com",
        steps=cyclic_steps,
        config=UnifiedWorkflowConfig(),
    )
    assert bad_plan.valid is False
    assert any("cycle" in e.lower() for e in bad_plan.validation_errors)

    # 4. Config Precedence: explicit_off NEVER overridden by inherited ON; omitted uses default; guards locked
    cfg, entries, _ = resolve_workflow_config(
        template_defaults={"enable_crawling": True},
        workflow_config={"enable_crawling": False},
    )
    assert cfg.enable_crawling is False
    assert entries["enable_crawling"].origin == ConfigOrigin.EXPLICIT_OFF
    assert entries["enable_local_ai"].origin == ConfigOrigin.INHERITED
    assert entries["enable_dns_intel"].origin == ConfigOrigin.OMITTED
    assert cfg.enable_local_ai is False

    for guard in MANDATORY_STAGE49_GUARDS:
        with pytest.raises(ValueError):
            resolve_workflow_config(runtime_overrides={guard: False})

    # 5. Unauthorized scope rejected cleanly
    with pytest.raises(Stage49SecurityError):
        orch.execute_workflow(template_id="domain_intelligence_workflow", target_scope="127.0.0.1")


def test_freshness_reuse_checkpoint_restart_resume_partial_failure_and_cancel(tmp_path: Path):
    engine = _create_isolated_stage49_db(tmp_path)
    calls: dict[str, int] = {}

    def counting_handler(st, target, cfg, acc):
        calls[st.step_id] = calls.get(st.step_id, 0) + 1
        return {"step": st.step_id, "target": target, "run_no": calls[st.step_id]}

    orch1 = UnifiedWorkflowOrchestrator(
        engine,
        evidence_dir=tmp_path / "ev",
        report_dir=tmp_path / "rep",
        step_handlers={
            "target_http": counting_handler,
            "visual_analysis": counting_handler,
            "graph_link": counting_handler,
        },
    )

    # Test 10: Interrupt after wave 0 -> simulate process restart with fresh orchestrator -> resume cleanly
    paused_run = orch1.execute_workflow(
        template_id="visual_content_workflow",
        target_scope="app.example.org",
        workspace_id="ws_resume",
        interrupt_after_wave=1,
        config_overrides={"allow_step_reuse": False},
    )
    assert paused_run.status == UnifiedWorkflowStatus.PAUSED
    assert calls["target_http"] == 1
    assert calls.get("visual_analysis", 0) == 0

    # Brand new instance reading persisted SQLite checkpoints & steps
    orch2 = UnifiedWorkflowOrchestrator(
        engine,
        evidence_dir=tmp_path / "ev",
        report_dir=tmp_path / "rep",
        step_handlers={
            "target_http": counting_handler,
            "visual_analysis": counting_handler,
            "graph_link": counting_handler,
        },
    )
    resumed = orch2.resume_execution(paused_run.execution_id, workspace_id="ws_resume")
    assert resumed.status == UnifiedWorkflowStatus.COMPLETED
    # target_http MUST NOT have re-executed on resume!
    assert calls["target_http"] == 1
    assert calls["visual_analysis"] == 1
    assert calls["graph_link"] == 1

    # Freshness reuse check on subsequent run within TTL
    reused_run = orch2.execute_workflow(
        template_id="visual_content_workflow",
        target_scope="app.example.org",
        workspace_id="ws_resume",
        config_overrides={"allow_step_reuse": True, "freshness_ttl_seconds": 3600},
    )
    assert reused_run.steps["target_http"].freshness_state == EvidenceFreshnessState.REUSED_EXISTING
    assert reused_run.steps["target_http"].status == UnifiedStepStatus.REUSED
    assert calls["target_http"] == 1  # Still 1!

    # Test 11: Non-mandatory partial failure preserves valid upstream/sibling steps and blocks dependents
    def partial_fail_handler(st, target, cfg, acc):
        if st.step_id == "subdomain_discovery":
            raise RuntimeError("Simulated upstream DNS timeout")
        return {"ok": True}

    orch_pf = UnifiedWorkflowOrchestrator(
        engine,
        evidence_dir=tmp_path / "ev",
        report_dir=tmp_path / "rep",
        step_handlers={"subdomain_discovery": partial_fail_handler},
    )
    pf_run = orch_pf.execute_workflow(
        template_id="domain_intelligence_workflow",
        target_scope="partial.example.org",
        workspace_id="ws_pf",
        config_overrides={"allow_step_reuse": False, "max_retries": 0},
    )
    assert pf_run.steps["domain_validate"].status == UnifiedStepStatus.COMPLETED
    assert pf_run.steps["subdomain_discovery"].status == UnifiedStepStatus.FAILED
    assert pf_run.steps["dns_resolution"].status == UnifiedStepStatus.BLOCKED_DEPENDENCY
    assert pf_run.status == UnifiedWorkflowStatus.PARTIALLY_COMPLETED

    # Mandatory step failure NEVER reports COMPLETED
    def mandatory_fail_handler(st, target, cfg, acc):
        raise RuntimeError("Mandatory scope failure")

    orch_mf = UnifiedWorkflowOrchestrator(
        engine,
        evidence_dir=tmp_path / "ev",
        report_dir=tmp_path / "rep",
        step_handlers={"domain_validate": mandatory_fail_handler},
    )
    mf_run = orch_mf.execute_workflow(
        template_id="domain_intelligence_workflow",
        target_scope="fail.example.org",
        workspace_id="ws_mf",
        config_overrides={"allow_step_reuse": False},
    )
    assert mf_run.status == UnifiedWorkflowStatus.FAILED

    # Cancellation confirmation check
    cancelled = orch2.execute_workflow(
        template_id="visual_content_workflow",
        target_scope="cancel.example.org",
        workspace_id="ws_cancel",
        cancel_after_wave=1,
        config_overrides={"allow_step_reuse": False},
    )
    assert cancelled.status == UnifiedWorkflowStatus.CANCELLED
    assert cancelled.cancellation_confirmed is True
