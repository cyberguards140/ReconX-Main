"""
ReconX Stage 47 — Repository Intelligence Profiles, Locked Safety Guards & Full Parameter Schema.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)
from reconx.core.repo_intel.models import (
    REPO_INTEL_VERSION,
    RepoIntelConfig,
    ResolvedRepoFlag,
)

MANDATORY_REPO_GUARDS = frozenset({
    "require_secret_redaction",
    "forbid_private_repo_access",
    "forbid_token_validation",
    "enforce_ssrf_network_guard",
    "forbid_code_execution_or_clone",
})

REPO_INTEL_PROFILES: Dict[str, Dict[str, Any]] = {
    "passive_safe_baseline": {
        "description": "Strict passive discovery over collected web/JS/header artifacts without live probing.",
        "enable_provider_enrichment": False,
        "enable_vcs_probe": False,
        "enable_sourcemap_fetch": False,
        "enable_manifest_parsing": True,
        "enable_lockfile_parsing": True,
    },
    "public_repo_enriched": {
        "description": "Passive discovery plus Stage 40 public API metadata enrichment (GitHub/GitLab/Bitbucket/Codeberg/npm/PyPI).",
        "enable_provider_enrichment": True,
        "enable_vcs_probe": False,
        "enable_sourcemap_fetch": False,
    },
    "dependency_sbom_focus": {
        "description": "Deep package manifest & lockfile parsing across all 18 ecosystems with internal-package checks.",
        "enable_manifest_parsing": True,
        "enable_lockfile_parsing": True,
        "enable_internal_pkg_detection": True,
        "enable_pypi_enrichment": True,
        "enable_npm_enrichment": True,
    },
    "exposure_hygiene_audit": {
        "description": "Focused source-map, build-manifest, well-known metadata & redacted secret hygiene review.",
        "enable_secret_redaction_scan": True,
        "enable_entropy_secret_check": True,
        "enable_false_positive_filter": True,
        "enable_sourcemap_inspection": True,
        "enable_build_artifact_detection": True,
    },
    "ci_dry_run_preview": {
        "description": "Deterministic zero-write dry-run preview producing plans & schema counts without DB persistence.",
        "dry_run": True,
        "enable_provider_enrichment": False,
    },
}


def _p(
    name: str,
    title: str,
    desc: str,
    ptype: ParameterType,
    control: ParameterControl,
    group: ParameterGroup,
    default: Any,
    flag: str,
    *,
    allowed: Optional[List[str]] = None,
    min_v: Optional[float] = None,
    max_v: Optional[float] = None,
) -> ParameterDefinition:
    ser = ParameterSerialization.BOOLEAN_SWITCH if ptype == ParameterType.BOOLEAN else ParameterSerialization.FLAG_VALUE_SPACE
    return ParameterDefinition(
        parameter_id=f"repo_intel.{name}",
        tool_id="repo_intel",
        name=title,
        description=desc,
        long_flag=flag,
        param_type=ptype,
        control=control,
        group=group,
        default=default,
        allowed_values=allowed,
        min_value=min_v,
        max_value=max_v,
        serialization=ser,
        risk_level="safe",
        is_supported=True,
    )


REPO_INTEL_PARAMETERS: List[ParameterDefinition] = [
    _p("profile", "Execution Profile", "Repository intelligence execution profile.", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.GENERAL, "passive_safe_baseline", "--profile", allowed=list(REPO_INTEL_PROFILES.keys())),
    _p("target_scope", "Target Scope", "Authorized target domain or engagement scope.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET, "default", "--target"),
    _p("workspace_id", "Workspace ID", "Isolated workspace identifier.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET, "default", "--workspace"),
    # Boolean Parameters (38 total incl. 5 locked mandatory safety guards)
    _p("enable_url_discovery", "Discover Repository URLs", "Extract and normalize GitHub/GitLab/Bitbucket/Codeberg/self-hosted git references.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--discover-urls"),
    _p("enable_manifest_parsing", "Parse Package Manifests", "Parse declared package manifests across npm/PyPI/Cargo/Go/Maven/Gradle/Ruby/Composer.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--manifests"),
    _p("enable_lockfile_parsing", "Parse Lockfiles", "Parse resolved dependency lockfiles separately from declared constraints.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--lockfiles"),
    _p("enable_sourcemap_inspection", "Inspect Source Map References", "Detect sourceMappingURL comments and SourceMap headers via Stage 32.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--sourcemaps"),
    _p("enable_build_artifact_detection", "Detect Build Manifests & Bundles", "Detect webpack, vite, Next.js build manifests and chunk revision tags.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--build-artifacts"),
    _p("enable_well_known_metadata", "Inspect Well-Known & Doc Metadata", "Inspect security.txt, humans.txt, robots.txt, and docs for repository links.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--well-known"),
    _p("enable_vcs_probe", "Allow Passive VCS Metadata Classification", "Classify passively observed VCS exposure artifacts without active exploitation.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, False, "--vcs-meta"),
    _p("enable_sourcemap_fetch", "Inspect Inline Source Map JSON", "Inspect pre-collected or explicitly staged Source Map JSON structures safely.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, False, "--sourcemap-json"),
    _p("enable_secret_redaction_scan", "Scan & Redact Secrets", "Identify credential patterns and immediately redact with salted HMAC fingerprint.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, True, "--secret-scan"),
    _p("enable_entropy_secret_check", "Entropy Heuristic Check", "Apply Shannon entropy filtering on generic secret assignments.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--entropy"),
    _p("enable_false_positive_filter", "Suppress Placeholder False Positives", "Filter test/example/placeholder tokens and SRI hashes cleanly.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--fp-filter"),
    _p("enable_provider_enrichment", "Enrich via Stage 40 Public Providers", "Allow public read-only metadata lookup via Stage 40 adapters.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--enrich"),
    _p("enable_github_enrichment", "GitHub Public API", "Enable github_public metadata lookup.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--github"),
    _p("enable_gitlab_enrichment", "GitLab Public API", "Enable gitlab_public metadata lookup.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--gitlab"),
    _p("enable_bitbucket_enrichment", "Bitbucket Public API", "Enable bitbucket_public metadata lookup.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--bitbucket"),
    _p("enable_codeberg_enrichment", "Codeberg Public API", "Enable codeberg_public metadata lookup.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--codeberg"),
    _p("enable_pypi_enrichment", "PyPI JSON Registry", "Enable pypi_json public package metadata lookup.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--pypi"),
    _p("enable_npm_enrichment", "npm Public Registry", "Enable npm_registry public package metadata lookup.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--npm"),
    _p("enable_internal_pkg_detection", "Detect Internal Package Signals", "Highlight internal/scoped package naming for dependency hygiene awareness.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--internal-pkgs"),
    _p("enable_license_extraction", "Extract SPDX License Hints", "Extract license strings from manifests and public repo metadata.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--licenses"),
    _p("enable_commit_ref_extraction", "Extract Commit & Branch Refs", "Preserve branch, tag, release, and commit SHA details in repo_references.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--commit-refs"),
    _p("enable_fork_preservation", "Preserve Fork vs Upstream Identity", "Keep forks distinct from upstream canonical repositories.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, True, "--keep-forks"),
    _p("enable_correlator", "Correlate Across Stages 7/30-38/43-44", "Create repo_correlations linking repositories to domains/apps/JS/packages.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--correlate"),
    _p("enable_history_tracking", "Track Stage 45 Repo History", "Record added/changed/removed repository intelligence deltas.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--history"),
    _p("enable_graph_projection", "Enable Stage 46 Graph Projection", "Expose repository_intelligence projection in Stage 46 Graph Explorer.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--graph"),
    _p("strict_scope_isolation", "Strict Target & Workspace Isolation", "Prevent cross-workspace leakage across repositories and artifacts.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TARGET, True, "--strict-scope"),
    _p("allow_cache_reuse", "Reuse Stage 40 TTL Cache", "Reuse cached public metadata responses safely.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TIMING, True, "--cache"),
    _p("dry_run", "Dry-Run Without Persistence", "Execute analysis pipeline in memory without writing DB tables.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, False, "--dry-run"),
    _p("output_json", "JSON Export", "Allow redacted JSON repository export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-json"),
    _p("output_markdown", "Markdown Export", "Allow redacted Markdown repository report.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-md"),
    _p("output_csv", "CSV Formula-Safe Export", "Allow redacted CSV inventory export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-csv"),
    _p("output_html", "Escaped HTML Export", "Allow XSS-safe redacted HTML export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-html"),
    _p("audit_operations", "Audit Operations", "Record execution and export audit trails in repo_audit_logs.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--audit"),
    # 5 Locked Mandatory Safety Guards
    _p("require_secret_redaction", "Guard: Mandatory Secret Redaction", "Locked guard guaranteeing secrets are redacted with HMAC fingerprint before logs/DB/export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-redact"),
    _p("forbid_private_repo_access", "Guard: Forbid Private Repository Access", "Locked guard forbidding credential guessing or private repo access attempts.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-public-only"),
    _p("forbid_token_validation", "Guard: Forbid External Secret Validation", "Locked guard prohibiting calling external APIs to validate discovered tokens.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-no-token-val"),
    _p("enforce_ssrf_network_guard", "Guard: Mandatory SSRF Network Filter", "Locked guard blocking private/loopback/metadata/non-HTTP fetch targets.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-ssrf"),
    _p("forbid_code_execution_or_clone", "Guard: Forbid Auto-Clone & Code Execution", "Locked guard prohibiting git clone, npm/pip installs, or script evaluation.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-no-exec"),
    # Non-boolean tuning limits
    _p("max_repositories", "Max Repositories", "Bounded max canonical repositories per run.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 500, "--max-repos", min_v=1, max_v=10000),
    _p("max_manifests_per_run", "Max Manifests Per Run", "Bounded max manifests/lockfiles parsed per run.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 200, "--max-manifests", min_v=1, max_v=5000),
    _p("max_manifest_bytes", "Max Manifest Size (Bytes)", "Reject oversized manifests safely.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 2097152, "--max-manifest-bytes", min_v=1024, max_v=20971520),
    _p("max_sourcemap_bytes", "Max Source Map Size (Bytes)", "Reject oversized source maps safely.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 5242880, "--max-sourcemap-bytes", min_v=1024, max_v=52428800),
    _p("max_dependency_rows", "Max Dependencies Per Manifest", "Bound dependency extraction rows per manifest.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 5000, "--max-deps", min_v=1, max_v=50000),
    _p("request_timeout_seconds", "Provider Timeout (Seconds)", "HTTP timeout for public Stage 40 metadata lookups.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 10, "--timeout", min_v=1, max_v=60),
    _p("rate_limit_rpm", "Provider Rate Limit (RPM)", "Maximum requests per minute for public metadata APIs.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.PROBE, 30, "--rpm", min_v=1, max_v=300),
    _p("cache_ttl_seconds", "Cache TTL (Seconds)", "Cache duration for public metadata lookups.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 3600, "--cache-ttl", min_v=0, max_v=86400),
    _p("min_confidence", "Minimum Confidence Score", "Filter minimum confidence score [0.0, 1.0].", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.FILTER, 0.25, "--min-conf", min_v=0.0, max_v=1.0),
    _p("retention_days", "History Retention Days", "Metadata history retention window.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.GENERAL, 90, "--retention-days", min_v=1, max_v=3650),
    _p("custom_git_hosts", "Custom Self-Hosted Git Domains", "Comma-separated custom GitLab/Forgejo/Gitea hosts.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET, "", "--custom-git-hosts"),
    _p("internal_pkg_prefixes", "Internal Package Scope Prefixes", "Comma-separated prefixes signaling potential internal package names.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.DISCOVERY, "@internal/,internal-", "--internal-prefixes"),
]


def get_stage47_parameter_schema() -> ToolParameterSchema:
    params_dict = {d.parameter_id.split(".", 1)[1]: d for d in REPO_INTEL_PARAMETERS}
    b_cnt = sum(1 for d in REPO_INTEL_PARAMETERS if d.param_type == ParameterType.BOOLEAN)
    nb_cnt = len(REPO_INTEL_PARAMETERS) - b_cnt
    groups = sorted({d.group.value for d in REPO_INTEL_PARAMETERS})
    return ToolParameterSchema(
        tool_id="repo_intel",
        tool_name="Repository & Metadata Intelligence (Stage 47)",
        version=REPO_INTEL_VERSION,
        parameters=params_dict,
        groups=groups,
        total_parameters=len(REPO_INTEL_PARAMETERS),
        boolean_count=b_cnt,
        non_boolean_count=nb_cnt,
        supported_count=len(REPO_INTEL_PARAMETERS),
        unsupported_count=0,
    )


def resolve_repo_config(
    *,
    profile: Optional[str] = None,
    explicit_overrides: Optional[Dict[str, Any]] = None,
    persisted_config: Optional[Dict[str, Any]] = None,
) -> Tuple[RepoIntelConfig, Dict[str, ResolvedRepoFlag], List[str]]:
    """Precedence resolver preserving Omitted vs Explicit OFF vs ON and locked mandatory guards."""
    schema = get_stage47_parameter_schema()
    resolved_flags: Dict[str, ResolvedRepoFlag] = {}
    warnings: List[str] = []
    values: Dict[str, Any] = {}

    prof_name = (profile or (explicit_overrides or {}).get("profile") or "passive_safe_baseline").strip()
    if prof_name not in REPO_INTEL_PROFILES:
        warnings.append(f"Unknown repo_intel profile '{prof_name}'; falling back to 'passive_safe_baseline'.")
        prof_name = "passive_safe_baseline"
    prof_vals = REPO_INTEL_PROFILES.get(prof_name, {})

    for key, pdef in schema.parameters.items():
        if key in ("profile", "target_scope", "workspace_id"):
            continue
        if key in MANDATORY_REPO_GUARDS:
            if explicit_overrides and (explicit_overrides.get(key) is False or explicit_overrides.get(f"repo_intel.{key}") is False):
                raise ValueError(f"Mandatory safety guard '{key}' cannot be disabled.")
            values[key] = True
            resolved_flags[key] = ResolvedRepoFlag(key=key, value=True, source="mandatory_guard", locked=True)
            continue

        if explicit_overrides and key in explicit_overrides and explicit_overrides[key] is not None:
            val = explicit_overrides[key]
            src = "explicit_override"
        elif explicit_overrides and f"repo_intel.{key}" in explicit_overrides and explicit_overrides[f"repo_intel.{key}"] is not None:
            val = explicit_overrides[f"repo_intel.{key}"]
            src = "explicit_override"
        elif key in prof_vals and prof_vals[key] is not None:
            val = prof_vals[key]
            src = "profile"
        elif persisted_config and key in persisted_config and persisted_config[key] is not None:
            val = persisted_config[key]
            src = "persisted_config"
        else:
            val = pdef.default
            src = "system_default"
        values[key] = val
        resolved_flags[key] = ResolvedRepoFlag(key=key, value=val, source=src, locked=False)

    values["profile"] = prof_name
    cfg = RepoIntelConfig(**values, resolved_flags=resolved_flags)
    return cfg, resolved_flags, warnings
