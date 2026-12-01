"""
ReconX Stage 49 — Optional Local AI & Natural-Language Query CLI (`reconx ai`).
"""

from __future__ import annotations

import json
from typing import Optional

from rich.console import Console
from rich.table import Table
import typer

from reconx.core.unified_workflow import (
    AiTaskType,
    UnifiedWorkflowConfig,
    UnifiedWorkflowOrchestrator,
)
from reconx.core.unified_workflow.security import scrub_sensitive_text

app = typer.Typer(help="Optional Local AI Assistance & Natural-Language Intelligence Queries (Stage 49)")
console = Console()


def _orch() -> UnifiedWorkflowOrchestrator:
    return UnifiedWorkflowOrchestrator()


def _emit(payload: object) -> None:
    print(scrub_sensitive_text(json.dumps(payload, indent=2, default=str), redact_pii=True)[0])


@app.command("status")
def ai_status(
    endpoint: str = typer.Option("http://127.0.0.1:11434", "--endpoint"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Detect local AI runtime & available models without auto-downloading or external calls."""
    cfg = UnifiedWorkflowConfig(local_ai_endpoint=endpoint)
    st = _orch().ai_providers.detect_status(cfg).model_dump(mode="json")
    if json_out:
        _emit(st)
        return
    console.print(f"Local AI Available: {st['available']} | Models: {st['models']} | State: {st['error_state'] or 'ready'}")


@app.command("models")
def ai_models(
    endpoint: str = typer.Option("http://127.0.0.1:11434", "--endpoint"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List detected local AI models cleanly."""
    cfg = UnifiedWorkflowConfig(local_ai_endpoint=endpoint)
    st = _orch().ai_providers.detect_status(cfg)
    payload = {"models": st.models, "selected_model": st.selected_model, "available": st.available, "endpoint": st.endpoint}
    if json_out:
        _emit(payload)
        return
    t = Table(title="Detected Local AI Models")
    t.add_column("Model")
    for m in st.models:
        t.add_row(m)
    console.print(t)


@app.command("summarize")
def ai_summarize(
    target: str = typer.Option("*", "--target"),
    workspace: str = typer.Option("default", "--workspace"),
    task: str = typer.Option("intelligence_summarization", "--task"),
    enable_ai: bool = typer.Option(False, "--enable-ai"),
    model: str = typer.Option("auto", "--model"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Generate evidence-bounded summary (uses deterministic synthesis when local AI is disabled/offline)."""
    orch = _orch()
    syn = orch.synthesizer.synthesize(workspace_id=workspace, target_scope=target)
    cfg = UnifiedWorkflowConfig(enable_local_ai=enable_ai, local_ai_model=model)
    aia = orch.ai_engine.assess(
        workspace_id=workspace,
        target_scope=target,
        task_type=AiTaskType(task),
        synthesis=syn,
        config=cfg,
    )
    payload = aia.model_dump(mode="json")
    if json_out:
        _emit(payload)
        return
    console.print(f"Assessment {aia.assessment_id} (ai_generated={aia.ai_generated}): {aia.summary}")


@app.command("query")
def ai_query(
    question: str = typer.Argument(..., help="Natural-language query over local ReconX intelligence"),
    target: str = typer.Option("*", "--target"),
    workspace: str = typer.Option("default", "--workspace"),
    limit: int = typer.Option(20, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Answer natural-language questions over local ReconX SQLite records safely (never auto-executes scans)."""
    res = _orch().nl_assistant.query(question=question, workspace_id=workspace, target_scope=target, limit=limit)
    if json_out:
        _emit(res)
        return
    for fact in res["observed_facts"]:
        console.print(f"- {fact}")


@app.command("assessments")
def list_assessments(
    workspace: str = typer.Option("default", "--workspace"),
    limit: int = typer.Option(25, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List persisted Stage 49 AI assessments cleanly separated from verified observations."""
    rows = _orch().repo.list_table("wf49_ai_assessments", workspace_id=workspace, limit=limit)
    if json_out:
        _emit({"assessments": rows, "total": len(rows)})
        return
    console.print(f"Total AI assessments in '{workspace}': {len(rows)}")
