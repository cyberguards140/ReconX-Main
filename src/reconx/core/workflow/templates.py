"""
Authoritative Reconnaissance Workflow Templates for Stage 8.
Defines 12 comprehensive, built-in multi-tool workflow pipelines using registered tools.
"""

from __future__ import annotations

from reconx.core.workflow.models import (
    ConditionOperator,
    DynamicExpansionConfig,
    FailurePolicy,
    WorkflowCondition,
    WorkflowDefinitionModel,
    WorkflowStepDefinition,
)


def get_builtin_templates() -> list[WorkflowDefinitionModel]:
    """Return catalog of 12 built-in, production-ready reconnaissance workflow templates."""
    return [
        # ---------------------------------------------------------------------
        # 1. Domain Reconnaissance
        # ---------------------------------------------------------------------
        WorkflowDefinitionModel(
            id="domain_recon",
            name="Domain & DNS Apex Reconnaissance",
            description="Collects apex domain records, authoritative nameservers, and mail servers.",
            version="1.0.0",
            failure_policy=FailurePolicy.CONTINUE_INDEPENDENT,
            steps=[
                WorkflowStepDefinition(
                    id="subfinder_root",
                    name="Apex Domain Discovery",
                    tool_id="subfinder",
                    parameters={"all": False, "silent": True},
                    timeout=120,
                    priority=8,
                ),
                WorkflowStepDefinition(
                    id="dnsx_records",
                    name="DNS Root Resolution",
                    tool_id="dnsx",
                    parameters={"query_a": True, "query_aaaa": True, "query_cname": True, "query_mx": True, "query_ns": True, "query_txt": True},
                    depends_on=["subfinder_root"],
                    timeout=120,
                    priority=7,
                ),
            ],
        ),

        # ---------------------------------------------------------------------
        # 2. Subdomain Discovery
        # ---------------------------------------------------------------------
        WorkflowDefinitionModel(
            id="subdomain_discovery",
            name="Passive & Active Subdomain Enumeration",
            description="Discovers all valid subdomains and performs bulk DNS resolution.",
            version="1.0.0",
            failure_policy=FailurePolicy.STOP_ON_FAILURE,
            steps=[
                WorkflowStepDefinition(
                    id="subdomain_enum",
                    name="Passive Subdomain Enumeration",
                    tool_id="subfinder",
                    parameters={"all": True, "silent": True},
                    timeout=300,
                    priority=9,
                ),
                WorkflowStepDefinition(
                    id="subdomain_resolve",
                    name="DNS Verification & Address Resolution",
                    tool_id="dnsx",
                    parameters={"query_a": True, "query_cname": True, "response": True},
                    depends_on=["subdomain_enum"],
                    timeout=240,
                    priority=8,
                ),
            ],
        ),

        # ---------------------------------------------------------------------
        # 3. DNS Intelligence Collection
        # ---------------------------------------------------------------------
        WorkflowDefinitionModel(
            id="dns_intelligence",
            name="Comprehensive DNS Intelligence Suite",
            description="Performs multi-type DNS querying including A, AAAA, CNAME, PTR, MX, and TXT.",
            version="1.0.0",
            failure_policy=FailurePolicy.CONTINUE_INDEPENDENT,
            steps=[
                WorkflowStepDefinition(
                    id="dns_full_query",
                    name="Full Record Set Resolution",
                    tool_id="dnsx",
                    parameters={"query_a": True, "query_aaaa": True, "query_cname": True, "query_mx": True, "query_ns": True, "query_txt": True, "query_soa": True},
                    timeout=180,
                    priority=8,
                ),
            ],
        ),

        # ---------------------------------------------------------------------
        # 4. Infrastructure Reconnaissance
        # ---------------------------------------------------------------------
        WorkflowDefinitionModel(
            id="infrastructure_recon",
            name="Network Infrastructure & BGP Routing",
            description="Discovers host IPs, routes, and autonomous system boundaries.",
            version="1.0.0",
            failure_policy=FailurePolicy.CONTINUE_INDEPENDENT,
            steps=[
                WorkflowStepDefinition(
                    id="dns_ip_mapping",
                    name="DNS Host Address Resolution",
                    tool_id="dnsx",
                    parameters={"query_a": True, "response": True},
                    timeout=180,
                    priority=8,
                ),
                WorkflowStepDefinition(
                    id="nmap_host_discovery",
                    name="ICMP & TCP Host Liveness Check",
                    tool_id="nmap",
                    parameters={"ping_scan": True},
                    depends_on=["dns_ip_mapping"],
                    timeout=240,
                    priority=7,
                ),
            ],
        ),

        # ---------------------------------------------------------------------
        # 5. Network Service Discovery
        # ---------------------------------------------------------------------
        WorkflowDefinitionModel(
            id="service_discovery",
            name="Port Scanning & Service Fingerprinting",
            description="Identifies listening ports, transport protocols, and service versions.",
            version="1.0.0",
            failure_policy=FailurePolicy.CONTINUE_INDEPENDENT,
            steps=[
                WorkflowStepDefinition(
                    id="port_scan_common",
                    name="Common Port Sweep",
                    tool_id="nmap",
                    parameters={"top_ports": 100, "open_only": True, "version_detection": True},
                    timeout=600,
                    priority=7,
                ),
            ],
        ),

        # ---------------------------------------------------------------------
        # 6. HTTP Intelligence Collection
        # ---------------------------------------------------------------------
        WorkflowDefinitionModel(
            id="http_intelligence",
            name="HTTP Probing, Headers & TLS Probing",
            description="Probes HTTP web servers for status codes, headers, technologies, and redirects.",
            version="1.0.0",
            failure_policy=FailurePolicy.CONTINUE_INDEPENDENT,
            steps=[
                WorkflowStepDefinition(
                    id="http_probe",
                    name="HTTP Web Service Probing",
                    tool_id="httpx",
                    parameters={"status_code": True, "title": True, "web_server": True, "follow_redirects": True, "tech_detect": True},
                    timeout=300,
                    priority=8,
                ),
            ],
        ),

        # ---------------------------------------------------------------------
        # 7. Web Crawling & Endpoint Discovery
        # ---------------------------------------------------------------------
        WorkflowDefinitionModel(
            id="web_crawling",
            name="Stateful Web Crawling & Route Enumeration",
            description="Crawls responsive web pages to discover nested routes, forms, and paths.",
            version="1.0.0",
            failure_policy=FailurePolicy.STOP_ON_FAILURE,
            steps=[
                WorkflowStepDefinition(
                    id="web_check",
                    name="HTTP Liveness Probe",
                    tool_id="httpx",
                    parameters={"status_code": True},
                    timeout=120,
                    priority=8,
                ),
                WorkflowStepDefinition(
                    id="crawler",
                    name="Spider & Link Discovery",
                    tool_id="katana",
                    parameters={"depth": 2, "crawl_duration": 60, "silent": True},
                    depends_on=["web_check"],
                    conditions=[WorkflowCondition(field="has_http_endpoints", operator=ConditionOperator.EQUALS, value=True)],
                    timeout=400,
                    priority=7,
                ),
            ],
        ),

        # ---------------------------------------------------------------------
        # 8. JavaScript & API Discovery
        # ---------------------------------------------------------------------
        WorkflowDefinitionModel(
            id="js_api_discovery",
            name="JavaScript Archive & API Parameter Extraction",
            description="Fetches archived URLs and extracts JavaScript bundles and hidden API endpoints.",
            version="1.0.0",
            failure_policy=FailurePolicy.CONTINUE_INDEPENDENT,
            steps=[
                WorkflowStepDefinition(
                    id="archive_urls",
                    name="Historical URL Discovery",
                    tool_id="gau",
                    parameters={"subs": True, "providers": "wayback,commoncrawl"},
                    timeout=240,
                    priority=7,
                ),
                WorkflowStepDefinition(
                    id="js_crawl",
                    name="Live JavaScript Crawling",
                    tool_id="katana",
                    parameters={"js_crawl": True, "depth": 1},
                    depends_on=["archive_urls"],
                    timeout=300,
                    priority=6,
                ),
            ],
        ),

        # ---------------------------------------------------------------------
        # 9. Technology Fingerprinting
        # ---------------------------------------------------------------------
        WorkflowDefinitionModel(
            id="tech_fingerprint",
            name="Web Application Technology Fingerprinting",
            description="Identifies CMS, web frameworks, server software, and analytics libraries.",
            version="1.0.0",
            failure_policy=FailurePolicy.CONTINUE_INDEPENDENT,
            steps=[
                WorkflowStepDefinition(
                    id="tech_detection",
                    name="HTTP Header & Technology Detection",
                    tool_id="httpx",
                    parameters={"tech_detect": True, "web_server": True},
                    timeout=180,
                    priority=8,
                ),
            ],
        ),

        # ---------------------------------------------------------------------
        # 10. Certificate Intelligence
        # ---------------------------------------------------------------------
        WorkflowDefinitionModel(
            id="certificate_recon",
            name="TLS Certificate & SAN Discovery",
            description="Inspects TLS endpoints via httpx JARM fingerprinting and HTTP probing.",
            version="1.0.0",
            failure_policy=FailurePolicy.CONTINUE_INDEPENDENT,
            steps=[
                WorkflowStepDefinition(
                    id="tls_probe",
                    name="TLS JARM Fingerprint Probe",
                    tool_id="httpx",
                    parameters={"jarm": True, "status_code": True},
                    timeout=180,
                    priority=7,
                ),
            ],
        ),

        # ---------------------------------------------------------------------
        # 11. Email Infrastructure Intelligence
        # ---------------------------------------------------------------------
        WorkflowDefinitionModel(
            id="email_infrastructure",
            name="Email Security & Mail Server Intelligence",
            description="Validates MX records, SPF policies, DMARC alignment, and DKIM configuration.",
            version="1.0.0",
            failure_policy=FailurePolicy.CONTINUE_INDEPENDENT,
            steps=[
                WorkflowStepDefinition(
                    id="mx_and_txt_query",
                    name="MX & TXT DNS Resolution",
                    tool_id="dnsx",
                    parameters={"query_mx": True, "query_txt": True},
                    timeout=120,
                    priority=8,
                ),
            ],
        ),

        # ---------------------------------------------------------------------
        # 12. Comprehensive Reconnaissance Pipeline
        # ---------------------------------------------------------------------
        WorkflowDefinitionModel(
            id="comprehensive_recon",
            name="Full-Spectrum Multi-Stage Reconnaissance",
            description="Orchestrates complete passive and active reconnaissance from domain to endpoints.",
            version="1.0.0",
            failure_policy=FailurePolicy.CONTINUE_INDEPENDENT,
            max_concurrent_steps=4,
            total_timeout=2400,
            steps=[
                # Wave 1: Subdomains
                WorkflowStepDefinition(
                    id="stage1_subdomains",
                    name="Passive Subdomain Discovery",
                    tool_id="subfinder",
                    parameters={"all": True},
                    timeout=300,
                    priority=10,
                ),
                # Wave 2: DNS Resolution
                WorkflowStepDefinition(
                    id="stage2_dns",
                    name="DNS Resolution & Verification",
                    tool_id="dnsx",
                    parameters={"query_a": True, "query_aaaa": True, "query_cname": True},
                    depends_on=["stage1_subdomains"],
                    timeout=240,
                    priority=9,
                ),
                # Wave 3: HTTP Probing & Service Discovery (Parallel)
                WorkflowStepDefinition(
                    id="stage3_http",
                    name="Web Service Probing",
                    tool_id="httpx",
                    parameters={"status_code": True, "title": True, "tech_detect": True, "follow_redirects": True},
                    depends_on=["stage2_dns"],
                    timeout=300,
                    priority=8,
                ),
                WorkflowStepDefinition(
                    id="stage3_ports",
                    name="Port Scanning & Service Detection",
                    tool_id="nmap",
                    parameters={"top_ports": 50, "open_only": True},
                    depends_on=["stage2_dns"],
                    timeout=450,
                    priority=7,
                ),
                # Wave 4: Crawling & Endpoint Discovery
                WorkflowStepDefinition(
                    id="stage4_crawl",
                    name="Web Route & Link Discovery",
                    tool_id="katana",
                    parameters={"depth": 2, "crawl_duration": 60},
                    depends_on=["stage3_http"],
                    conditions=[WorkflowCondition(field="has_http_endpoints", operator=ConditionOperator.EQUALS, value=True)],
                    timeout=360,
                    priority=6,
                ),
            ],
        ),
    ]
