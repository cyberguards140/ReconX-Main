"""
ReconX Stage 49 — Optional Local AI Provider Detection, Prompt-Injection Shield,
Bounded Evidence-Aware Assessment Validation & Natural-Language Local Query Assistant.

Core principle: AI proposes explanations; ReconX evidence determines what can be asserted.
AI must NEVER execute commands, alter scope, mutate history, or fabricate references.
"""

from __future__ import annotations

import json
import re
import shutil
from typing import Any, Callable, Dict, List, Optional, Tuple

import httpx

from reconx.core.unified_workflow.models import (
    AiAssessmentContract,
    AiProviderStatusContract,
    AiTaskType,
    SynthesisBundleContract,
    UnifiedWorkflowConfig,
)
from reconx.core.unified_workflow.persistence import UnifiedWorkflowRepository
from reconx.core.unified_workflow.security import (
    sanitize_untrusted_ai_text,
    sanitize_workspace_id,
    validate_local_ai_endpoint,
)


class LocalAiProviderManager:
    """Detects local Ollama / Stage 7 AI providers & installed models without downloading anything."""

    def __init__(self, repo: UnifiedWorkflowRepository) -> None:
        self.repo = repo

    def detect_status(self, config: UnifiedWorkflowConfig) -> AiProviderStatusContract:
        validate_local_ai_endpoint(
            config.local_ai_endpoint,
            allow_cloud_upload=not config.forbid_cloud_ai_upload_by_default,
        )
        ollama_bin = shutil.which("ollama")
        detected_models: List[str] = []
        available = False
        err_state: Optional[str] = None
        cap = 0

        # 1. Include registered local DB models (Stage 7 AIProviderRecord/AIModelRecord) if present
        if self.repo.table_exists("ai_models"):
            rows = self.repo.safe_rows("SELECT model_id, context_window FROM ai_models LIMIT 25")
            for r in rows:
                mid = str(r.get("model_id") or "").strip()
                if mid and mid not in detected_models:
                    detected_models.append(mid)
                    cap = max(cap, int(r.get("context_window") or 0))

        # 2. Safe loopback Ollama HTTP probe when enabled or checking health (timeout <= 1.5s)
        ep = config.local_ai_endpoint.rstrip("/")
        if ep and ep != "none":
            try:
                with httpx.Client(timeout=1.5, trust_env=False) as client:
                    resp = client.get(f"{ep}/api/tags")
                    if resp.status_code == 200:
                        data = resp.json()
                        for m in data.get("models") or []:
                            name = str(m.get("name") or "").strip()
                            if name and name not in detected_models:
                                detected_models.append(name)
                        available = len(detected_models) > 0
            except Exception as exc:
                err_state = f"Loopback provider offline ({type(exc).__name__})"

        if ollama_bin and not available:
            err_state = err_state or "ollama binary present cleanly but daemon inactive."
        elif not ollama_bin and not available:
            err_state = "Local AI runtime unavailable (no ollama binary or active daemon)."

        chosen = None
        if config.local_ai_model not in ("", "auto", "none"):
            chosen = config.local_ai_model
        elif detected_models:
            chosen = detected_models[0]

        return AiProviderStatusContract(
            provider_id="local_ollama",
            provider_type="ollama_local" if ollama_bin else "deterministic_only",
            endpoint=config.local_ai_endpoint,
            available=available,
            local_only=True,
            models=detected_models,
            selected_model=chosen,
            model_version="ollama_local" if available else "unavailable",
            context_capacity=cap or config.ai_context_max_tokens,
            error_state=err_state,
        )


class EvidenceAwareAiEngine:
    """
    Runs bounded, redacted, injection-neutralized AI analysis and validates every cited
    entity/evidence reference against real ReconX DB IDs so hallucinated citations are rejected.
    """

    def __init__(
        self,
        repo: UnifiedWorkflowRepository,
        *,
        local_runner: Optional[Callable[[Dict[str, Any], int], Dict[str, Any]]] = None,
    ) -> None:
        self.repo = repo
        self.local_runner = local_runner
        self.provider_mgr = LocalAiProviderManager(repo)

    def prepare_bounded_context(
        self,
        *,
        workspace_id: str,
        target_scope: str,
        synthesis: SynthesisBundleContract,
        config: UnifiedWorkflowConfig,
        extra_untrusted_snippets: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        ev_rows = self.repo.list_table("wf49_evidence_index", workspace_id=ws, limit=30)
        entity_ids = sorted({str(e["canonical_entity_ref"]) for e in ev_rows if e.get("canonical_entity_ref")})[:50]
        obs_ids = sorted({str(e["observation_ref"]) for e in ev_rows if e.get("observation_ref")})[:50]
        ev_ids = [str(e["evidence_id"]) for e in ev_rows[:50]]

        injection_detected = False
        sanitized_summaries: List[Dict[str, str]] = []
        for e in ev_rows[:15]:
            s_txt, inj, _ = sanitize_untrusted_ai_text(str(e.get("summary_text") or ""))
            if inj:
                injection_detected = True
            sanitized_summaries.append({"evidence_id": e["evidence_id"], "source_tool": e["source_tool"], "summary": s_txt[:220]})

        for raw in (extra_untrusted_snippets or [])[:10]:
            s_txt, inj, _ = sanitize_untrusted_ai_text(raw)
            if inj:
                injection_detected = True
            sanitized_summaries.append({"evidence_id": "untrusted_snippet", "source_tool": "external_input", "summary": s_txt[:220]})

        return {
            "workspace_id": ws,
            "target_scope": target_scope,
            "max_context_tokens": config.ai_context_max_tokens,
            "entity_ids": entity_ids,
            "observation_ids": obs_ids,
            "evidence_ids": ev_ids,
            "synthesis_overview": {
                "domains": synthesis.domains_summary,
                "infrastructure": synthesis.infrastructure_summary,
                "web": synthesis.web_apps_summary,
                "api": synthesis.api_summary,
                "tech": synthesis.technology_summary,
                "repo": synthesis.repository_summary,
                "visual": synthesis.visual_summary,
                "conflicts": synthesis.conflicts[:5],
                "limitations": synthesis.limitations,
            },
            "evidence_snippets": sanitized_summaries,
            "prompt_injection_detected": injection_detected,
        }

    def assess(
        self,
        *,
        workspace_id: str,
        target_scope: str,
        task_type: AiTaskType,
        synthesis: SynthesisBundleContract,
        config: UnifiedWorkflowConfig,
        extra_untrusted_snippets: Optional[List[str]] = None,
    ) -> AiAssessmentContract:
        validate_local_ai_endpoint(
            config.local_ai_endpoint,
            allow_cloud_upload=not config.forbid_cloud_ai_upload_by_default,
        )
        ctx = self.prepare_bounded_context(
            workspace_id=workspace_id,
            target_scope=target_scope,
            synthesis=synthesis,
            config=config,
            extra_untrusted_snippets=extra_untrusted_snippets,
        )
        allowed_ev_ids = set(ctx["evidence_ids"])

        # Execute local runner if enabled; otherwise deterministic safe fallback
        raw_out: Optional[Dict[str, Any]] = None
        model_used = "deterministic_synthesis_fallback"
        model_ver = "49.1.0"
        ai_gen = False

        if config.enable_local_ai and self.local_runner is not None:
            try:
                raw_out = self.local_runner(ctx, config.ai_output_max_tokens)
                model_used = str(raw_out.get("model_name") or config.local_ai_model or "local_model")
                model_ver = str(raw_out.get("model_version") or "local")
                ai_gen = True
            except Exception:
                raw_out = None

        if raw_out is None:
            summary_txt = (
                f"Deterministic intelligence assessment for target '{target_scope}': "
                f"{synthesis.domains_summary.get('canonical_domains_and_subdomains', 0)} domains/subdomains, "
                f"{synthesis.web_apps_summary.get('unique_web_endpoints', 0)} web endpoints, "
                f"{synthesis.repository_summary.get('repo_records', 0)} repository records, "
                f"{synthesis.visual_summary.get('captured_screenshots', 0)} visual captures, "
                f"{synthesis.evidence_coverage.get('indexed_evidence_total', 0)} indexed evidence items."
            )
            aia = AiAssessmentContract(
                workspace_id=sanitize_workspace_id(workspace_id),
                target_scope=target_scope,
                task_type=task_type,
                input_entity_ids=ctx["entity_ids"],
                input_observation_ids=ctx["observation_ids"],
                input_evidence_ids=ctx["evidence_ids"],
                model_name=model_used,
                model_version=model_ver,
                summary=summary_txt,
                suggested_next_steps=["Review unreviewed AI/classification assessments", "Verify incomplete provenance items"],
                confidence=0.80,
                limitations="; ".join(synthesis.limitations) or "Deterministic summary only.",
                supporting_evidence_ids=list(allowed_ev_ids)[:20],
                prompt_injection_detected=ctx["prompt_injection_detected"],
                ai_generated=False,
                reviewed_state="not_required",
            )
            self.repo.insert_ai_assessment(aia)
            return aia

        # Validate & sanitize LLM/local-model structured output strictly against real evidence IDs
        summary_clean, inj_out, _ = sanitize_untrusted_ai_text(str(raw_out.get("summary") or ""))
        cited = [str(c) for c in (raw_out.get("supporting_evidence_ids") or [])]
        valid_cited = [c for c in cited if c in allowed_ev_ids]
        rejected_hallucinated = [c for c in cited if c not in allowed_ev_ids]

        next_steps_clean: List[str] = []
        for s in (raw_out.get("suggested_next_steps") or [])[:5]:
            st_c, inj_s, _ = sanitize_untrusted_ai_text(str(s))
            if inj_s or st_c:
                next_steps_clean.append(st_c)

        aia = AiAssessmentContract(
            workspace_id=sanitize_workspace_id(workspace_id),
            target_scope=target_scope,
            task_type=task_type,
            input_entity_ids=ctx["entity_ids"],
            input_observation_ids=ctx["observation_ids"],
            input_evidence_ids=ctx["evidence_ids"],
            model_name=model_used,
            model_version=model_ver,
            summary=summary_clean,
            suggested_relationships=list(raw_out.get("suggested_relationships") or [])[:10],
            suggested_classifications=list(raw_out.get("suggested_classifications") or [])[:10],
            suggested_next_steps=next_steps_clean,
            confidence=min(0.85, max(0.0, float(raw_out.get("confidence", 0.60)))),
            limitations=(
                f"Rejected {len(rejected_hallucinated)} hallucinated citation(s). " if rejected_hallucinated else ""
            ) + str(raw_out.get("limitations") or "AI-assisted assessment requires operator review."),
            supporting_evidence_ids=valid_cited,
            rejected_hallucinated_refs=rejected_hallucinated,
            prompt_injection_detected=ctx["prompt_injection_detected"] or inj_out,
            ai_generated=ai_gen,
            reviewed_state="unreviewed",
        )
        self.repo.insert_ai_assessment(aia)
        return aia


class NaturalLanguageIntelligenceAssistant:
    """Scoped natural-language search and explanation assistant over local ReconX SQLite records."""

    def __init__(self, repo: UnifiedWorkflowRepository, synthesizer: Any) -> None:
        self.repo = repo
        self.synthesizer = synthesizer

    def query(
        self,
        *,
        question: str,
        workspace_id: str = "default",
        target_scope: str = "*",
        limit: int = 20,
    ) -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        q_clean, inj_detected, _ = sanitize_untrusted_ai_text(question)
        q_low = q_clean.lower()

        synthesis = self.synthesizer.synthesize(workspace_id=ws, target_scope=target_scope)
        ev_rows = self.repo.list_table("wf49_evidence_index", workspace_id=ws, limit=limit)
        cited_ids = [r["evidence_id"] for r in ev_rows[:10]]
        plan_proposal: Optional[Dict[str, Any]] = None

        facts: List[str] = []
        missing: List[str] = list(synthesis.limitations)

        if any(k in q_low for k in ("new domain", "snapshot", "historical", "changed")):
            snaps = synthesis.historical_changes_summary.get("hist_snapshots", 0)
            vdiffs = synthesis.historical_changes_summary.get("visual_diffs", 0)
            facts.append(f"Observed {snaps} historical snapshots and {vdiffs} visual comparisons in local storage.")
        if any(k in q_low for k in ("api", "endpoint")):
            facts.append(f"API inventory holds {synthesis.api_summary.get('api_endpoints', 0)} endpoints and {synthesis.api_summary.get('parameters_indexed', 0)} parameters across {synthesis.web_apps_summary.get('unique_web_endpoints', 0)} web URLs.")
        if any(k in q_low for k in ("tech", "lifecycle", "eol", "stack")):
            facts.append(f"Technology snapshots: {synthesis.technology_summary.get('tech_intel_snapshots', 0)}; EOL/unsupported observations: {synthesis.technology_summary.get('lifecycle_eol_observed', 0)}.")
        if any(k in q_low for k in ("visual", "screenshot")):
            facts.append(f"Captured screenshots: {synthesis.visual_summary.get('captured_screenshots', 0)}; visual comparisons: {synthesis.visual_summary.get('visual_comparisons', 0)}.")
        if any(k in q_low for k in ("repo", "manifest", "metadata")):
            facts.append(f"Public repository records: {synthesis.repository_summary.get('repo_records', 0)}; exposure assessments: {synthesis.repository_summary.get('repo_exposure_assessments', 0)}.")
        if any(k in q_low for k in ("fail", "workflow", "error", "step")):
            failed_steps = self.repo.safe_rows(
                "SELECT execution_id, step_id, status, error_message FROM wf49_steps WHERE workspace_id=:ws AND status IN ('failed','timed_out','blocked_dependency') LIMIT :l",
                {"ws": ws, "l": limit},
            )
            facts.append(f"Recorded failed/blocked workflow steps in workspace '{ws}': {len(failed_steps)}.")
        if any(k in q_low for k in ("run ", "start ", "plan ", "scan ", "execute ")):
            plan_proposal = {
                "proposed_template": "comprehensive_intelligence_workflow",
                "target_scope": target_scope,
                "requires_user_confirmation": True,
                "auto_executed": False,
                "note": "AI never executes workflows autonomously; explicit user confirmation required.",
            }

        if not facts:
            facts.append(
                f"Workspace '{ws}' target '{target_scope}' summary: "
                f"{synthesis.domains_summary.get('canonical_domains_and_subdomains', 0)} domain/subdomain assets, "
                f"{synthesis.web_apps_summary.get('unique_web_endpoints', 0)} web endpoints, "
                f"{synthesis.evidence_coverage.get('indexed_evidence_total', 0)} indexed evidence records."
            )

        return {
            "question": q_clean,
            "workspace_id": ws,
            "target_scope": target_scope,
            "observed_facts": facts,
            "cited_evidence_ids": cited_ids,
            "missing_information": missing,
            "prompt_injection_detected": inj_detected,
            "workflow_plan_proposal": plan_proposal,
            "distinction_notice": "Observed facts derive directly from SQLite tables; interpretations require human review.",
        }
