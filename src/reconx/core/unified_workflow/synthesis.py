"""
ReconX Stage 49 — Deterministic Cross-Stage Intelligence Synthesis Engine.

Combines Stages 7–48 persisted intelligence strictly from actual database tables,
preserving conflicts, staleness, evidence coverage, and honest gaps without inventing severity scores.
"""

from __future__ import annotations

from typing import Any, Dict, List

from reconx.core.unified_workflow.models import SynthesisBundleContract
from reconx.core.unified_workflow.persistence import UnifiedWorkflowRepository
from reconx.core.unified_workflow.security import sanitize_workspace_id


class DeterministicIntelligenceSynthesizer:
    """Produces evidence-backed synthesis across Stages 7–48 without fabricating vulnerability findings."""

    def __init__(self, repo: UnifiedWorkflowRepository) -> None:
        self.repo = repo

    def synthesize(
        self,
        *,
        workspace_id: str = "default",
        target_scope: str = "*",
        workflow_outputs: Dict[str, Any] | None = None,
    ) -> SynthesisBundleContract:
        ws = sanitize_workspace_id(workspace_id)
        wf_out = workflow_outputs or {}
        limitations: List[str] = []
        conflicts: List[Dict[str, Any]] = []
        stale_items: List[str] = []

        # Domain / Subdomain / DNS / Network assets
        assets_rows = self.repo.safe_rows("SELECT DISTINCT asset_type, value FROM assets LIMIT 1000")
        subdomains_cnt = sum(1 for a in assets_rows if str(a.get("asset_type")).lower() in ("subdomain", "domain"))
        ips_cnt = sum(1 for a in assets_rows if str(a.get("asset_type")).lower() in ("ip", "ipv4", "ipv6"))
        ports_cnt = self.repo.safe_scalar("SELECT COUNT(DISTINCT port || ':' || protocol) FROM ports")
        services_cnt = self.repo.safe_scalar("SELECT COUNT(*) FROM services")
        tls_cnt = self.repo.safe_scalar("SELECT COUNT(*) FROM tls_observations")

        # Web / HTTP / JS / API
        web_endpoints_cnt = self.repo.safe_scalar("SELECT COUNT(DISTINCT normalized_url) FROM web_endpoints")
        js_cnt = self.repo.safe_scalar("SELECT COUNT(*) FROM js_inventory_assets")
        api_endpoints_cnt = self.repo.safe_scalar("SELECT COUNT(*) FROM api_endpoints") if self.repo.table_exists("api_endpoints") else 0
        param_cnt = self.repo.safe_scalar("SELECT COUNT(*) FROM api_parameters") if self.repo.table_exists("api_parameters") else self.repo.safe_scalar("SELECT COUNT(*) FROM parameter_intelligence")

        # Tech & Hosting/WAF/CDN & Lifecycle
        tech_cnt = self.repo.safe_scalar("SELECT COUNT(*) FROM tech_intel_snapshots")
        infra_cnt = self.repo.safe_scalar("SELECT COUNT(*) FROM infra_intel_snapshots")
        eol_cnt = self.repo.safe_scalar("SELECT COUNT(*) FROM tl_version_observations WHERE lifecycle_status IN ('eol','end_of_life','unsupported')")

        # Repo (Stage 47) & Visual (Stage 48)
        repo_cnt = self.repo.safe_scalar("SELECT COUNT(*) FROM repo_records")
        repo_exp_cnt = self.repo.safe_scalar("SELECT COUNT(*) FROM repo_exposure_assessments")
        vis_caps = self.repo.safe_scalar("SELECT COUNT(*) FROM vis_captures WHERE capture_status IN ('captured','dedup_reused')")
        vis_diffs = self.repo.safe_scalar("SELECT COUNT(*) FROM vis_comparisons")
        vis_cls = self.repo.safe_rows("SELECT primary_category, COUNT(*) AS cnt FROM vis_classifications GROUP BY primary_category")

        # Stage 44 Correlations & Conflicts + Stage 45 Historical Changes + Stage 49 Evidence Index
        corr_cnt = self.repo.safe_scalar("SELECT COUNT(*) FROM corr_relationship_evidence")
        conflict_rows = self.repo.safe_rows("SELECT * FROM corr_conflict_evidence LIMIT 20")
        for cr in conflict_rows:
            conflicts.append({"source": "corr_conflict_evidence", "detail": str(cr.get("conflict_reason") or cr.get("description") or cr)})

        hist_snaps = self.repo.safe_scalar("SELECT COUNT(*) FROM hist_snapshots")
        ev_rows = self.repo.list_table("wf49_evidence_index", workspace_id=ws, limit=500)
        stale_items = [e["evidence_id"] for e in ev_rows if e.get("freshness_state") == "expired_stale"]
        incomplete_prov = sum(1 for e in ev_rows if not e.get("provenance_complete"))

        # Merge runtime workflow outputs cleanly without double counting identical sources
        run_subdomains = sorted(set(wf_out.get("subdomains", [])))
        run_endpoints = sorted(set(wf_out.get("endpoints", [])))

        if not self.repo.table_exists("tl_version_observations") or eol_cnt == 0:
            limitations.append("No confirmed EOL lifecycle matches observed or Stage 41 snapshot incomplete.")
        if incomplete_prov > 0:
            limitations.append(f"{incomplete_prov} indexed evidence records have incomplete legacy provenance.")
        if vis_caps == 0:
            limitations.append("No verified screenshots collected in current workspace/global store yet.")

        return SynthesisBundleContract(
            workspace_id=ws,
            target_scope=target_scope,
            domains_summary={"canonical_domains_and_subdomains": subdomains_cnt, "workflow_discovered_subdomains": len(run_subdomains)},
            infrastructure_summary={"unique_ips": ips_cnt, "distinct_ports": ports_cnt, "services": services_cnt, "tls_observations": tls_cnt, "infra_snapshots": infra_cnt},
            web_apps_summary={"unique_web_endpoints": web_endpoints_cnt, "js_assets": js_cnt, "workflow_endpoints": len(run_endpoints)},
            api_summary={"api_endpoints": api_endpoints_cnt, "parameters_indexed": param_cnt},
            technology_summary={"tech_intel_snapshots": tech_cnt, "lifecycle_eol_observed": eol_cnt, "note": "Lifecycle status never implies automatic exploitability."},
            hosting_cdn_summary={"infra_provider_snapshots": infra_cnt},
            repository_summary={"repo_records": repo_cnt, "repo_exposure_assessments": repo_exp_cnt},
            visual_summary={"captured_screenshots": vis_caps, "visual_comparisons": vis_diffs, "categories": {r["primary_category"]: r["cnt"] for r in vis_cls}},
            historical_changes_summary={"hist_snapshots": hist_snaps, "visual_diffs": vis_diffs},
            relationship_summary={"cross_source_correlations": corr_cnt, "conflicts_detected": len(conflicts)},
            evidence_coverage={"indexed_evidence_total": len(ev_rows), "verified_hashes": sum(1 for e in ev_rows if e.get("integrity_state") == "verified"), "incomplete_provenance": incomplete_prov},
            limitations=limitations,
            data_quality={"conflicts_count": len(conflicts), "stale_evidence_count": len(stale_items), "note": "Duplicate screenshots/observations excluded from independent corroboration."},
            conflicts=conflicts,
            stale_items=stale_items,
        )
