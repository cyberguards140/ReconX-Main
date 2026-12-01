"""
ReconX Stage 49 — Reusable Versioned Workflow Templates (A–H), Cloning & Safe Import/Export.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional
import yaml

from reconx.core.unified_workflow.models import (
    RetryPolicySpec,
    STAGE49_VERSION,
    WorkflowStepContract,
    WorkflowTemplateContract,
)


def _s(
    sid: str,
    name: str,
    cap: str,
    tool: str,
    *,
    deps: Optional[List[str]] = None,
    mandatory: bool = False,
    failure_policy: str = "continue",
    req_in: Optional[List[str]] = None,
    out_refs: Optional[List[str]] = None,
    ev_req: Optional[List[str]] = None,
    ttl: Optional[int] = None,
    billable: bool = False,
) -> WorkflowStepContract:
    return WorkflowStepContract(
        step_id=sid,
        name=name,
        capability_id=cap,
        tool_id=tool,
        mandatory=mandatory,
        depends_on=deps or [],
        required_inputs=req_in or ["target_scope"],
        required_upstream_outputs=deps or [],
        failure_policy=failure_policy,
        freshness_ttl_seconds=ttl,
        output_refs=out_refs or [f"out:{sid}"],
        evidence_requirements=ev_req or [cap],
        retry_policy=RetryPolicySpec(max_retries=1, backoff_seconds=1.0, externally_billable=billable),
    )


def get_builtin_stage49_templates() -> List[WorkflowTemplateContract]:
    """Return the 8 comprehensive, dependency-aware Stage 49 templates (A–H)."""
    return [
        # A. Domain Intelligence Workflow
        WorkflowTemplateContract(
            template_id="domain_intelligence_workflow",
            name="A. Domain Intelligence Workflow",
            description="Domain validation -> subdomains -> permutations -> DNS -> IP/ASN -> certificates -> history -> evidence -> report.",
            category="domain",
            supported_target_types=["domain", "subdomain"],
            steps=[
                _s("domain_validate", "Domain Scope Validation", "domain_intel", "domain", mandatory=True, failure_policy="stop"),
                _s("subdomain_discovery", "Subdomain Enumeration", "subdomain_enum", "subfinder", deps=["domain_validate"]),
                _s("permutation_discovery", "Subdomain Permutation Analysis", "subdomain_enum", "permutations", deps=["subdomain_discovery"]),
                _s("dns_resolution", "DNS Intelligence", "dns_intel", "dnsx", deps=["subdomain_discovery", "permutation_discovery"]),
                _s("ip_asn_intel", "IP & ASN Ownership Intel", "ip_asn_intel", "asn_intel", deps=["dns_resolution"]),
                _s("cert_intel", "TLS & Certificate Transparency", "certificate_intel", "certificates", deps=["dns_resolution"]),
                _s("history_diff", "Stage 45 Historical Comparison", "historical_comparison", "evolution", deps=["ip_asn_intel", "cert_intel"]),
                _s("evidence_preserve", "Unified Evidence Preservation", "evidence_indexing", "evidence", deps=["history_diff"], mandatory=True),
                _s("report_generate", "Domain Intelligence Report", "reporting", "reporting", deps=["evidence_preserve"]),
            ],
            default_config={"enable_port_discovery": False, "enable_crawling": False, "enable_external_providers": False},
        ),
        # B. Network Intelligence Workflow
        WorkflowTemplateContract(
            template_id="network_intelligence_workflow",
            name="B. Network Intelligence Workflow",
            description="Authorized network scope -> IP/CIDR -> port discovery -> service ID -> versions -> TLS -> topology -> evidence -> report.",
            category="network",
            supported_target_types=["ip", "cidr", "domain"],
            steps=[
                _s("scope_validate", "Authorized Network Scope Check", "tool_health_preflight", "tool_health", mandatory=True, failure_policy="stop"),
                _s("ip_cidr_intel", "IP & CIDR Enrichment", "ip_asn_intel", "ip_intel", deps=["scope_validate"]),
                _s("port_discovery", "Port Discovery", "port_discovery", "nmap", deps=["ip_cidr_intel"]),
                _s("service_ident", "Service Identification", "service_detection", "services", deps=["port_discovery"]),
                _s("version_intel", "Service Version Intelligence", "tech_lifecycle", "versions", deps=["service_ident"]),
                _s("tls_intel", "TLS & Cipher Analysis", "tls_inspection", "sslscan", deps=["service_ident"]),
                _s("topology_corr", "Network Topology & Correlation", "correlation", "correlation", deps=["version_intel", "tls_intel"]),
                _s("evidence_preserve", "Unified Evidence Preservation", "evidence_indexing", "evidence", deps=["topology_corr"]),
                _s("report_generate", "Network Intelligence Report", "reporting", "reporting", deps=["evidence_preserve"]),
            ],
            default_config={"enable_port_discovery": True, "enable_service_detection": True},
        ),
        # C. Web Application Intelligence Workflow
        WorkflowTemplateContract(
            template_id="web_application_workflow",
            name="C. Web Application Intelligence Workflow",
            description="HTTP -> crawl -> content -> app mapping -> JS assets -> endpoints -> API -> params -> tech -> WAF/CDN -> visual -> evidence -> report.",
            category="web",
            supported_target_types=["url", "domain", "subdomain"],
            steps=[
                _s("http_probe", "HTTP Probing & Headers", "http_probing", "httpx", mandatory=True),
                _s("web_crawl", "Bounded Web Crawling", "crawling", "katana", deps=["http_probe"]),
                _s("content_disc", "Content Discovery", "content_discovery", "ffuf", deps=["http_probe"]),
                _s("js_assets", "JavaScript Asset Extraction", "js_analysis", "js_discovery", deps=["http_probe", "web_crawl"]),
                _s("api_extract", "Endpoint & API Inventory", "api_discovery", "api_intelligence", deps=["js_assets", "web_crawl"]),
                _s("param_intel", "API & Query Parameter Intel", "parameter_intel", "api_parameters", deps=["api_extract"]),
                _s("tech_fp", "Technology Fingerprinting", "tech_fingerprinting", "tech_intel", deps=["http_probe", "js_assets"]),
                _s("waf_cdn", "WAF / CDN / Hosting Intel", "waf_cdn_hosting", "infra_intel", deps=["http_probe"]),
                _s("visual_cap", "Visual Screenshot & Classification", "visual_intel", "visual_intel", deps=["http_probe"]),
                _s("evidence_preserve", "Unified Evidence Preservation", "evidence_indexing", "evidence", deps=["param_intel", "tech_fp", "waf_cdn", "visual_cap"]),
                _s("report_generate", "Web Application Report", "reporting", "reporting", deps=["evidence_preserve"]),
            ],
            default_config={"enable_crawling": True, "enable_content_discovery": True, "enable_visual_intel": True},
        ),
        # D. API Intelligence Workflow
        WorkflowTemplateContract(
            template_id="api_intelligence_workflow",
            name="D. API Intelligence Workflow",
            description="API reference discovery -> OpenAPI/Swagger -> endpoint inventory -> parameter intel -> frontend/backend correlation -> history -> report.",
            category="api",
            supported_target_types=["url", "domain"],
            steps=[
                _s("api_refs", "API Reference Discovery", "js_analysis", "js_endpoints"),
                _s("openapi_schema", "OpenAPI / Swagger Schema Parse", "api_discovery", "api_schema", deps=["api_refs"]),
                _s("endpoint_inv", "Canonical Endpoint Inventory", "api_discovery", "api_intelligence", deps=["openapi_schema"]),
                _s("param_extract", "Schema & Request Parameter Intel", "parameter_intel", "api_parameters", deps=["endpoint_inv"]),
                _s("frontend_backend_map", "Frontend-Backend Relationship Map", "correlation", "app_communication", deps=["param_extract"]),
                _s("tech_corr", "Backend Technology Correlation", "tech_fingerprinting", "tech_intel", deps=["frontend_backend_map"]),
                _s("history_diff", "Historical API Evolution", "historical_comparison", "evolution", deps=["tech_corr"]),
                _s("report_generate", "API Intelligence Report", "reporting", "reporting", deps=["history_diff"]),
            ],
        ),
        # E. Infrastructure Intelligence Workflow
        WorkflowTemplateContract(
            template_id="infrastructure_intelligence_workflow",
            name="E. Infrastructure Intelligence Workflow",
            description="Domain & DNS -> IP/ASN -> certificates -> services -> cloud/hosting -> CDN/WAF -> graph mapping -> history -> report.",
            category="infrastructure",
            supported_target_types=["domain", "ip"],
            steps=[
                _s("dns_collect", "Domain & DNS Intelligence", "dns_intel", "dnsx"),
                _s("ip_asn", "IP & ASN Attribution", "ip_asn_intel", "asn_intel", deps=["dns_collect"]),
                _s("cert_collect", "Certificate Intelligence", "certificate_intel", "certificates", deps=["dns_collect"]),
                _s("hosting_cdn", "Cloud, Hosting, WAF & CDN Analysis", "waf_cdn_hosting", "infra_intel", deps=["ip_asn", "cert_collect"]),
                _s("graph_map", "Stage 46 Infrastructure Graph Projection", "graph_projection", "graph_explorer", deps=["hosting_cdn"]),
                _s("history_diff", "Infrastructure Drift Comparison", "historical_comparison", "evolution", deps=["graph_map"]),
                _s("report_generate", "Infrastructure Intelligence Report", "reporting", "reporting", deps=["history_diff"]),
            ],
        ),
        # F. Repository & Metadata Workflow
        WorkflowTemplateContract(
            template_id="repository_metadata_workflow",
            name="F. Repository & Metadata Workflow",
            description="Public repo references -> metadata extraction -> manifests/lockfiles -> source maps -> tech correlation -> history -> evidence -> report.",
            category="repository",
            supported_target_types=["domain", "url", "repo"],
            steps=[
                _s("repo_discover", "Public Repository & Exposure Discovery", "repo_intel", "repo_intel", mandatory=True),
                _s("manifest_parse", "Manifest, Lockfile & Sourcemap Intel", "repo_intel", "repo_intel", deps=["repo_discover"]),
                _s("tech_correlate", "Repository Technology & Lifecycle Link", "tech_lifecycle", "tech_lifecycle", deps=["manifest_parse"]),
                _s("history_diff", "Repository Exposure Change Detection", "historical_comparison", "evolution", deps=["tech_correlate"]),
                _s("evidence_preserve", "Evidence Indexing & Hash Check", "evidence_indexing", "evidence", deps=["history_diff"]),
                _s("report_generate", "Repository Intelligence Report", "reporting", "reporting", deps=["evidence_preserve"]),
            ],
        ),
        # G. Visual & Content Workflow
        WorkflowTemplateContract(
            template_id="visual_content_workflow",
            name="G. Visual & Content Workflow",
            description="Page selection -> headless screenshots -> classification -> perceptual hashing -> OCR fallback -> clustering -> visual diff -> evidence -> report.",
            category="visual",
            supported_target_types=["url", "domain"],
            steps=[
                _s("target_http", "Authorized Page Discovery", "http_probing", "httpx"),
                _s("visual_analysis", "Screenshot Capture, Hashing, Classification & Visual Diff", "visual_intel", "visual_intel", deps=["target_http"], mandatory=True),
                _s("graph_link", "Stage 46 Visual Intelligence Graph Link", "graph_projection", "graph_explorer", deps=["visual_analysis"]),
                _s("evidence_preserve", "Visual Evidence & SHA-256 Index", "evidence_indexing", "evidence", deps=["graph_link"]),
                _s("report_generate", "Visual Intelligence Summary Report", "reporting", "reporting", deps=["evidence_preserve"]),
            ],
        ),
        # H. Comprehensive Intelligence Workflow
        WorkflowTemplateContract(
            template_id="comprehensive_intelligence_workflow",
            name="H. Comprehensive Intelligence Workflow",
            description="Unified end-to-end orchestration connecting domain, DNS, HTTP, JS/API, tech/lifecycle, repo, visual, dedup, correlation, history, synthesis & reporting.",
            category="comprehensive",
            supported_target_types=["domain", "url", "ip"],
            steps=[
                _s("preflight_health", "Stage 42 Tool Health & Compatibility Preflight", "tool_health_preflight", "tool_health", mandatory=True, failure_policy="continue"),
                _s("domain_dns", "Domain, Subdomain & DNS Intelligence", "dns_intel", "dnsx", deps=["preflight_health"]),
                _s("infra_cert", "IP/ASN, Certificates & WAF/CDN Intelligence", "waf_cdn_hosting", "infra_intel", deps=["domain_dns"]),
                _s("web_js_api", "Web, JavaScript, API & Technology Stack", "api_discovery", "api_intelligence", deps=["domain_dns"]),
                _s("repo_intel", "Stage 47 Repository & Metadata Intelligence", "repo_intel", "repo_intel", deps=["domain_dns"]),
                _s("visual_intel", "Stage 48 Visual & Content Intelligence", "visual_intel", "visual_intel", deps=["web_js_api"]),
                _s("tech_lifecycle", "Stage 41 Technology Lifecycle Intelligence", "tech_lifecycle", "tech_lifecycle", deps=["web_js_api", "repo_intel"]),
                _s("deduplicate", "Stage 43 Canonical Deduplication", "deduplication", "deduplication", deps=["infra_cert", "visual_intel", "tech_lifecycle"]),
                _s("correlate", "Stage 44 Cross-Source Correlation", "correlation", "correlation", deps=["deduplicate"]),
                _s("history_diff", "Stage 45 Snapshot Comparison & Drift", "historical_comparison", "evolution", deps=["correlate"]),
                _s("synthesize", "Deterministic Intelligence Synthesis", "intelligence_synthesis", "synthesis", deps=["history_diff"], mandatory=True),
                _s("evidence_preserve", "Unified Evidence Index & Hash Audit", "evidence_indexing", "evidence", deps=["synthesize"], mandatory=True),
                _s("local_ai_assist", "Optional Bounded Local AI Summary", "local_ai", "local_ai", deps=["evidence_preserve"]),
                _s("report_generate", "Unified Executive/Technical Report", "reporting", "reporting", deps=["local_ai_assist"]),
            ],
        ),
    ]


class WorkflowTemplateManager:
    """Manages builtin and user-cloned templates with safe import/export."""

    def __init__(self) -> None:
        self._builtins: Dict[str, WorkflowTemplateContract] = {
            t.template_id: t for t in get_builtin_stage49_templates()
        }

    def list_templates(self, custom: Optional[List[WorkflowTemplateContract]] = None) -> List[WorkflowTemplateContract]:
        merged = dict(self._builtins)
        for c in (custom or []):
            merged[c.template_id] = c
        return list(merged.values())

    def get_template(self, template_id: str, custom: Optional[Dict[str, WorkflowTemplateContract]] = None) -> WorkflowTemplateContract:
        if custom and template_id in custom:
            return custom[template_id]
        if template_id in self._builtins:
            return self._builtins[template_id]
        raise KeyError(f"Unknown workflow template '{template_id}'.")

    def clone_template(
        self,
        source_id: str,
        *,
        new_template_id: str,
        new_name: str,
        disabled_steps: Optional[List[str]] = None,
        step_config_overrides: Optional[Dict[str, Dict[str, Any]]] = None,
        default_config: Optional[Dict[str, Any]] = None,
        custom: Optional[Dict[str, WorkflowTemplateContract]] = None,
    ) -> WorkflowTemplateContract:
        if new_template_id in self._builtins:
            raise ValueError(f"Cannot overwrite built-in immutable template '{new_template_id}'.")
        src = self.get_template(source_id, custom=custom)
        clone = src.model_copy(deep=True)
        clone.template_id = new_template_id
        clone.name = new_name
        clone.is_builtin = False
        clone.cloned_from = src.template_id
        disabled = set(disabled_steps or [])
        for st in clone.steps:
            if st.step_id in disabled:
                st.enabled = False
            if step_config_overrides and st.step_id in step_config_overrides:
                st.config.update(step_config_overrides[st.step_id])
        if default_config:
            clone.default_config.update(default_config)
        return clone

    @staticmethod
    def export_template(tmpl: WorkflowTemplateContract, fmt: str = "yaml") -> str:
        payload = tmpl.model_dump(mode="json")
        if fmt.lower() == "json":
            return json.dumps(payload, indent=2)
        if fmt.lower() in ("yaml", "yml"):
            return yaml.safe_dump(payload, sort_keys=False)
        raise ValueError(f"Unsupported template export format '{fmt}'.")

    @staticmethod
    def import_template(raw_text: str, *, fmt: str = "yaml") -> WorkflowTemplateContract:
        if len(raw_text or "") > 512_000:
            raise ValueError("Template payload exceeds safe 512KB size limit.")
        if fmt.lower() == "json":
            data = json.loads(raw_text)
        else:
            data = yaml.safe_load(raw_text)
        if not isinstance(data, dict):
            raise ValueError("Imported template must deserialize to an object/mapping.")
        data["is_builtin"] = False
        return WorkflowTemplateContract.model_validate(data)
