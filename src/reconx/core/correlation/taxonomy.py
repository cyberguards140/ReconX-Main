"""
ReconX Stage 44 — Universal Relationship Taxonomy Registry.

Defines directionality, allowed source/target canonical types, default epistemic class,
evidence requirements, ownership safety guarantees, and Stage 22 topology bridges across
all 8 relationship families (A..H).
"""

from __future__ import annotations

from typing import Dict, Optional

from reconx.core.correlation.models import (
    CorrelationRelationshipType as RT,
    EpistemicClass as EC,
    RelationshipDirection as RD,
    TaxonomySpec,
)

RELATIONSHIP_TAXONOMY: Dict[RT, TaxonomySpec] = {
    # A. Domain & DNS
    RT.DOMAIN_HAS_SUBDOMAIN: TaxonomySpec(
        relationship_type=RT.DOMAIN_HAS_SUBDOMAIN, family="domain_dns", direction=RD.DIRECTED,
        allowed_source_types=["root_domain", "subdomain", "hostname"],
        allowed_target_types=["subdomain", "hostname", "fqdn"],
        default_epistemic_class=EC.DERIVED, required_evidence_fields=["obs_id", "source_tool"],
        stage22_mapping="ROOT_TO_SUBDOMAIN",
        description="Root domain or parent zone has child subdomain/hostname.",
    ),
    RT.HOSTNAME_RESOLVES_TO_IP: TaxonomySpec(
        relationship_type=RT.HOSTNAME_RESOLVES_TO_IP, family="domain_dns", direction=RD.DIRECTED,
        allowed_source_types=["root_domain", "subdomain", "hostname", "fqdn"],
        allowed_target_types=["ipv4", "ipv6"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id", "source_tool"],
        stage22_mapping="HOSTNAME_RESOLVES_TO_IPV4",
        description="Hostname resolved via DNS A/AAAA observation to IP address.",
    ),
    RT.HOSTNAME_ALIASES_CNAME: TaxonomySpec(
        relationship_type=RT.HOSTNAME_ALIASES_CNAME, family="domain_dns", direction=RD.DIRECTED,
        allowed_source_types=["root_domain", "subdomain", "hostname", "fqdn"],
        allowed_target_types=["hostname", "fqdn", "root_domain"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        stage22_mapping="HOSTNAME_ALIASES_CNAME",
        description="Hostname aliases via DNS CNAME record.",
    ),
    RT.DOMAIN_USES_NAMESERVER: TaxonomySpec(
        relationship_type=RT.DOMAIN_USES_NAMESERVER, family="domain_dns", direction=RD.DIRECTED,
        allowed_source_types=["root_domain", "subdomain", "hostname"],
        allowed_target_types=["nameserver", "hostname"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        stage22_mapping="DOMAIN_HAS_NS",
        description="Domain delegates authoritative resolution to nameserver.",
    ),
    RT.DOMAIN_USES_MAIL_EXCHANGER: TaxonomySpec(
        relationship_type=RT.DOMAIN_USES_MAIL_EXCHANGER, family="domain_dns", direction=RD.DIRECTED,
        allowed_source_types=["root_domain", "subdomain", "hostname"],
        allowed_target_types=["mx_record", "hostname"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        stage22_mapping="DOMAIN_HAS_MX",
        description="Domain routes mail via DNS MX record.",
    ),
    RT.DOMAIN_PUBLISHES_DNS_RECORD: TaxonomySpec(
        relationship_type=RT.DOMAIN_PUBLISHES_DNS_RECORD, family="domain_dns", direction=RD.DIRECTED,
        allowed_source_types=["root_domain", "subdomain", "hostname", "fqdn"],
        allowed_target_types=["dns_record", "txt_record", "caa_record", "mx_record", "nameserver"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        stage22_mapping="DOMAIN_HAS_TXT",
        description="Domain publishes typed DNS resource record.",
    ),
    RT.HOSTNAME_SHARES_IP: TaxonomySpec(
        relationship_type=RT.HOSTNAME_SHARES_IP, family="domain_dns", direction=RD.UNDIRECTED,
        allowed_source_types=["root_domain", "subdomain", "hostname", "fqdn"],
        allowed_target_types=["root_domain", "subdomain", "hostname", "fqdn"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id", "shared_ip"],
        ownership_implied=False, stage22_mapping="SHARED_INFRASTRUCTURE",
        description="Two hostnames resolve to the same IP address.",
        safety_note="Shared IP resolution does NOT establish common administrative ownership.",
    ),
    RT.HOSTNAME_SHARES_NAMESERVER: TaxonomySpec(
        relationship_type=RT.HOSTNAME_SHARES_NAMESERVER, family="domain_dns", direction=RD.UNDIRECTED,
        allowed_source_types=["root_domain", "subdomain", "hostname"],
        allowed_target_types=["root_domain", "subdomain", "hostname"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id", "shared_nameserver"],
        ownership_implied=False, stage22_mapping="SHARED_INFRASTRUCTURE",
        description="Two domains share an authoritative nameserver.",
        safety_note="Shared nameserver infrastructure does NOT establish common ownership.",
    ),
    RT.DOMAIN_ASSOCIATED_WITH_CERTIFICATE: TaxonomySpec(
        relationship_type=RT.DOMAIN_ASSOCIATED_WITH_CERTIFICATE, family="domain_dns", direction=RD.DIRECTED,
        allowed_source_types=["root_domain", "subdomain", "hostname"],
        allowed_target_types=["cert_domain_ref", "evidence_artifact"],
        default_epistemic_class=EC.SOURCE_REPORTED, required_evidence_fields=["obs_id"],
        stage22_mapping="DOMAIN_USES_CERTIFICATE",
        description="Domain appears in observed TLS certificate or Certificate Transparency log.",
    ),
    RT.DOMAIN_REFERENCES_EXTERNAL_HOSTNAME: TaxonomySpec(
        relationship_type=RT.DOMAIN_REFERENCES_EXTERNAL_HOSTNAME, family="domain_dns", direction=RD.DIRECTED,
        allowed_source_types=["root_domain", "subdomain", "hostname", "web_origin"],
        allowed_target_types=["hostname", "fqdn", "root_domain"],
        default_epistemic_class=EC.DERIVED, required_evidence_fields=["obs_id"],
        description="Domain references an external hostname in DNS, HTTP, CSP or script evidence.",
    ),
    # B. Network
    RT.IP_BELONGS_TO_ASN: TaxonomySpec(
        relationship_type=RT.IP_BELONGS_TO_ASN, family="network", direction=RD.DIRECTED,
        allowed_source_types=["ipv4", "ipv6"], allowed_target_types=["asn"],
        default_epistemic_class=EC.SOURCE_REPORTED, required_evidence_fields=["obs_id"],
        stage22_mapping="IP_IN_ASN",
        description="IP address belongs to reported Autonomous System Number (ASN).",
    ),
    RT.IP_BELONGS_TO_CIDR: TaxonomySpec(
        relationship_type=RT.IP_BELONGS_TO_CIDR, family="network", direction=RD.DIRECTED,
        allowed_source_types=["ipv4", "ipv6"], allowed_target_types=["cidr"],
        default_epistemic_class=EC.DERIVED, required_evidence_fields=["obs_id"],
        stage22_mapping="IP_IN_CIDR",
        description="IP address falls deterministically within CIDR prefix.",
    ),
    RT.IP_ASSOCIATED_WITH_HOSTING_PROVIDER: TaxonomySpec(
        relationship_type=RT.IP_ASSOCIATED_WITH_HOSTING_PROVIDER, family="network", direction=RD.DIRECTED,
        allowed_source_types=["ipv4", "ipv6"], allowed_target_types=["hosting_provider", "cdn_provider"],
        default_epistemic_class=EC.SOURCE_REPORTED, required_evidence_fields=["obs_id"],
        stage22_mapping="IP_HOSTED_BY",
        description="IP range attributed to hosting or edge infrastructure provider.",
    ),
    RT.IP_EXPOSES_OBSERVED_SERVICE: TaxonomySpec(
        relationship_type=RT.IP_EXPOSES_OBSERVED_SERVICE, family="network", direction=RD.DIRECTED,
        allowed_source_types=["ipv4", "ipv6"], allowed_target_types=["network_service", "port"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        stage22_mapping="IP_EXPOSES_PORT",
        description="IP exposes directly observed listening port or network service.",
    ),
    RT.PORT_RUNS_SERVICE: TaxonomySpec(
        relationship_type=RT.PORT_RUNS_SERVICE, family="network", direction=RD.DIRECTED,
        allowed_source_types=["port"], allowed_target_types=["network_service"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        stage22_mapping="PORT_IDENTIFIES_SERVICE",
        description="Observed port associated with identified service.",
    ),
    RT.SERVICE_USES_PROTOCOL: TaxonomySpec(
        relationship_type=RT.SERVICE_USES_PROTOCOL, family="network", direction=RD.DIRECTED,
        allowed_source_types=["network_service"], allowed_target_types=["protocol"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        stage22_mapping="SERVICE_USES_TLS",
        description="Network service communicates via observed protocol.",
    ),
    RT.SERVICE_IDENTIFIED_AS_PRODUCT: TaxonomySpec(
        relationship_type=RT.SERVICE_IDENTIFIED_AS_PRODUCT, family="network", direction=RD.DIRECTED,
        allowed_source_types=["network_service"], allowed_target_types=["product", "technology"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        stage22_mapping="SERVICE_USES_PRODUCT",
        description="Service banner or fingerprint associated with software product.",
    ),
    RT.SERVICE_ASSOCIATED_WITH_CERTIFICATE: TaxonomySpec(
        relationship_type=RT.SERVICE_ASSOCIATED_WITH_CERTIFICATE, family="network", direction=RD.DIRECTED,
        allowed_source_types=["network_service", "port"], allowed_target_types=["cert_domain_ref", "evidence_artifact"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        stage22_mapping="SERVICE_PRESENTS_CERT",
        description="TLS service presented X.509 certificate.",
    ),
    RT.IP_ASSOCIATED_WITH_INFRA_OBSERVATION: TaxonomySpec(
        relationship_type=RT.IP_ASSOCIATED_WITH_INFRA_OBSERVATION, family="network", direction=RD.DIRECTED,
        allowed_source_types=["ipv4", "ipv6"], allowed_target_types=["infra_observation"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        description="IP linked to edge/routing/anycast observation.",
    ),
    # C. Web
    RT.WEB_ORIGIN_HOSTS_APPLICATION: TaxonomySpec(
        relationship_type=RT.WEB_ORIGIN_HOSTS_APPLICATION, family="web", direction=RD.DIRECTED,
        allowed_source_types=["web_origin", "vhost"], allowed_target_types=["frontend_app", "http_resource"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        description="Web origin serves identified web application.",
    ),
    RT.APPLICATION_CONTAINS_PAGE: TaxonomySpec(
        relationship_type=RT.APPLICATION_CONTAINS_PAGE, family="web", direction=RD.DIRECTED,
        allowed_source_types=["frontend_app", "web_origin"], allowed_target_types=["web_page", "app_page"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        description="Application contains crawled or mapped page.",
    ),
    RT.PAGE_REFERENCES_RESOURCE: TaxonomySpec(
        relationship_type=RT.PAGE_REFERENCES_RESOURCE, family="web", direction=RD.DIRECTED,
        allowed_source_types=["web_page", "app_page", "url"], allowed_target_types=["http_resource", "static_asset", "url"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        description="Web page references resource or static asset.",
    ),
    RT.PAGE_LOADS_JS_ASSET: TaxonomySpec(
        relationship_type=RT.PAGE_LOADS_JS_ASSET, family="web", direction=RD.DIRECTED,
        allowed_source_types=["web_page", "app_page", "frontend_app"], allowed_target_types=["js_asset", "script_bundle"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        description="Web page loads JavaScript asset or bundle.",
    ),
    RT.PAGE_REFERENCES_API_ENDPOINT: TaxonomySpec(
        relationship_type=RT.PAGE_REFERENCES_API_ENDPOINT, family="web", direction=RD.DIRECTED,
        allowed_source_types=["web_page", "app_page"], allowed_target_types=["api_endpoint", "url"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        description="Page triggers or references API endpoint.",
    ),
    RT.URL_REDIRECTS_TO_URL: TaxonomySpec(
        relationship_type=RT.URL_REDIRECTS_TO_URL, family="web", direction=RD.DIRECTED,
        allowed_source_types=["url", "web_origin", "web_page"], allowed_target_types=["url", "web_origin", "web_page"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        ownership_implied=False,
        description="HTTP redirect observation between URLs.",
        safety_note="Redirects are observed behavior only and do not guarantee permanent ownership.",
    ),
    RT.HOSTNAME_SERVES_WEB_ORIGIN: TaxonomySpec(
        relationship_type=RT.HOSTNAME_SERVES_WEB_ORIGIN, family="web", direction=RD.DIRECTED,
        allowed_source_types=["hostname", "subdomain", "root_domain", "vhost"], allowed_target_types=["web_origin", "url"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        description="Hostname serves HTTP/HTTPS web origin.",
    ),
    RT.WEB_ORIGIN_USES_CDN: TaxonomySpec(
        relationship_type=RT.WEB_ORIGIN_USES_CDN, family="web", direction=RD.DIRECTED,
        allowed_source_types=["web_origin", "hostname"], allowed_target_types=["cdn_provider"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        stage22_mapping="HOSTNAME_USES_CDN",
        description="Web origin fronts traffic through CDN provider.",
    ),
    RT.WEB_ORIGIN_PROTECTED_BY_WAF: TaxonomySpec(
        relationship_type=RT.WEB_ORIGIN_PROTECTED_BY_WAF, family="web", direction=RD.DIRECTED,
        allowed_source_types=["web_origin", "hostname"], allowed_target_types=["waf_product"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        description="Web origin exhibits evidence of WAF product.",
    ),
    RT.WEB_ORIGIN_ASSOCIATED_WITH_HOSTING_PROVIDER: TaxonomySpec(
        relationship_type=RT.WEB_ORIGIN_ASSOCIATED_WITH_HOSTING_PROVIDER, family="web", direction=RD.DIRECTED,
        allowed_source_types=["web_origin", "hostname"], allowed_target_types=["hosting_provider"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        description="Web origin associated with cloud or hosting provider.",
    ),
    # D. JavaScript & API
    RT.APPLICATION_USES_FRONTEND_ASSET: TaxonomySpec(
        relationship_type=RT.APPLICATION_USES_FRONTEND_ASSET, family="js_api", direction=RD.DIRECTED,
        allowed_source_types=["frontend_app", "web_origin"], allowed_target_types=["js_asset", "script_bundle", "source_map", "static_asset"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        description="Application utilizes discovered frontend JavaScript/static asset.",
    ),
    RT.ASSET_REFERENCES_API_ENDPOINT: TaxonomySpec(
        relationship_type=RT.ASSET_REFERENCES_API_ENDPOINT, family="js_api", direction=RD.DIRECTED,
        allowed_source_types=["js_asset", "script_bundle", "source_map"], allowed_target_types=["api_endpoint", "graphql_ref", "websocket_endpoint"],
        default_epistemic_class=EC.DERIVED, required_evidence_fields=["obs_id"],
        description="Static/JS asset contains extracted reference to API endpoint.",
    ),
    RT.ASSET_CONTAINS_API_CLIENT: TaxonomySpec(
        relationship_type=RT.ASSET_CONTAINS_API_CLIENT, family="js_api", direction=RD.DIRECTED,
        allowed_source_types=["js_asset", "script_bundle"], allowed_target_types=["frontend_call_site", "technology"],
        default_epistemic_class=EC.DERIVED, required_evidence_fields=["obs_id"],
        description="JavaScript bundle embeds API client wrapper or SDK.",
    ),
    RT.FRONTEND_CALL_SITE_REFERENCES_ENDPOINT: TaxonomySpec(
        relationship_type=RT.FRONTEND_CALL_SITE_REFERENCES_ENDPOINT, family="js_api", direction=RD.DIRECTED,
        allowed_source_types=["frontend_call_site"], allowed_target_types=["api_endpoint"],
        default_epistemic_class=EC.DERIVED, required_evidence_fields=["obs_id"],
        description="Call site in frontend code targets API endpoint.",
    ),
    RT.ENDPOINT_BELONGS_TO_API_GROUP: TaxonomySpec(
        relationship_type=RT.ENDPOINT_BELONGS_TO_API_GROUP, family="js_api", direction=RD.DIRECTED,
        allowed_source_types=["api_endpoint"], allowed_target_types=["api_group"],
        default_epistemic_class=EC.DERIVED, required_evidence_fields=["obs_id"],
        description="API endpoint grouped under API service prefix/resource group.",
    ),
    RT.ENDPOINT_DOCUMENTED_BY_SCHEMA: TaxonomySpec(
        relationship_type=RT.ENDPOINT_DOCUMENTED_BY_SCHEMA, family="js_api", direction=RD.DIRECTED,
        allowed_source_types=["api_endpoint", "api_operation"], allowed_target_types=["api_schema", "api_operation"],
        default_epistemic_class=EC.DERIVED, required_evidence_fields=["obs_id"],
        description="API endpoint matches documented OpenAPI/Swagger/GraphQL schema operation.",
    ),
    RT.ENDPOINT_EXPOSES_PARAMETER: TaxonomySpec(
        relationship_type=RT.ENDPOINT_EXPOSES_PARAMETER, family="js_api", direction=RD.DIRECTED,
        allowed_source_types=["api_endpoint", "api_operation"], allowed_target_types=["parameter_def", "query_param"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        description="API endpoint exposes query, path, header or body parameter.",
    ),
    RT.ENDPOINT_COMMUNICATES_THROUGH_PROTOCOL: TaxonomySpec(
        relationship_type=RT.ENDPOINT_COMMUNICATES_THROUGH_PROTOCOL, family="js_api", direction=RD.DIRECTED,
        allowed_source_types=["api_endpoint"], allowed_target_types=["protocol"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        description="API endpoint uses REST/GraphQL/WebSocket/SSE protocol.",
    ),
    RT.API_GROUP_ASSOCIATED_WITH_APPLICATION: TaxonomySpec(
        relationship_type=RT.API_GROUP_ASSOCIATED_WITH_APPLICATION, family="js_api", direction=RD.DIRECTED,
        allowed_source_types=["api_group"], allowed_target_types=["frontend_app", "web_origin"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        description="API service group correlates with owning application.",
    ),
    RT.FRONTEND_APP_COMMUNICATES_WITH_BACKEND: TaxonomySpec(
        relationship_type=RT.FRONTEND_APP_COMMUNICATES_WITH_BACKEND, family="js_api", direction=RD.DIRECTED,
        allowed_source_types=["frontend_app", "web_origin"], allowed_target_types=["web_origin", "hostname", "api_group"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        description="Frontend application communicates with backend origin/API group via Stage 37 evidence.",
    ),
    # E. Technology
    RT.APPLICATION_USES_TECHNOLOGY: TaxonomySpec(
        relationship_type=RT.APPLICATION_USES_TECHNOLOGY, family="technology", direction=RD.DIRECTED,
        allowed_source_types=["frontend_app", "web_origin", "hostname"], allowed_target_types=["technology", "product"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        description="Application identified as running software technology.",
        safety_note="Must not rely on ambiguous single header without confidence cap; never infers exploitability.",
    ),
    RT.TECHNOLOGY_HAS_PRODUCT_IDENTITY: TaxonomySpec(
        relationship_type=RT.TECHNOLOGY_HAS_PRODUCT_IDENTITY, family="technology", direction=RD.DIRECTED,
        allowed_source_types=["technology"], allowed_target_types=["product"],
        default_epistemic_class=EC.DERIVED, required_evidence_fields=["obs_id"],
        description="Normalized technology resolves to authoritative product catalog identity.",
    ),
    RT.PRODUCT_BELONGS_TO_VENDOR: TaxonomySpec(
        relationship_type=RT.PRODUCT_BELONGS_TO_VENDOR, family="technology", direction=RD.DIRECTED,
        allowed_source_types=["product", "technology"], allowed_target_types=["vendor"],
        default_epistemic_class=EC.SOURCE_REPORTED, required_evidence_fields=["obs_id"],
        description="Product attributed to software vendor.",
    ),
    RT.PRODUCT_HAS_DETECTED_VERSION: TaxonomySpec(
        relationship_type=RT.PRODUCT_HAS_DETECTED_VERSION, family="technology", direction=RD.DIRECTED,
        allowed_source_types=["product", "technology"], allowed_target_types=["software_version"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        description="Product paired with detected software version.",
    ),
    RT.VERSION_HAS_LIFECYCLE_STATUS: TaxonomySpec(
        relationship_type=RT.VERSION_HAS_LIFECYCLE_STATUS, family="technology", direction=RD.DIRECTED,
        allowed_source_types=["software_version", "technology"], allowed_target_types=["lifecycle_record"],
        default_epistemic_class=EC.SOURCE_REPORTED, required_evidence_fields=["obs_id"],
        description="Detected version mapped to Stage 41 support/lifecycle evaluation (non-vulnerability awareness only).",
    ),
    RT.APPLICATION_USES_FRAMEWORK: TaxonomySpec(
        relationship_type=RT.APPLICATION_USES_FRAMEWORK, family="technology", direction=RD.DIRECTED,
        allowed_source_types=["frontend_app", "web_origin"], allowed_target_types=["technology", "product"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        description="Application employs web or frontend framework.",
    ),
    RT.WEB_ORIGIN_EXPOSES_TECHNOLOGY_EVIDENCE: TaxonomySpec(
        relationship_type=RT.WEB_ORIGIN_EXPOSES_TECHNOLOGY_EVIDENCE, family="technology", direction=RD.DIRECTED,
        allowed_source_types=["web_origin", "web_page"], allowed_target_types=["technology", "evidence_artifact"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        description="Web origin directly emitted header/body/asset technology clue.",
    ),
    RT.TECHNOLOGY_ASSOCIATED_WITH_HOSTING_INFRA: TaxonomySpec(
        relationship_type=RT.TECHNOLOGY_ASSOCIATED_WITH_HOSTING_INFRA, family="technology", direction=RD.DIRECTED,
        allowed_source_types=["technology", "product"], allowed_target_types=["hosting_provider", "cdn_provider", "reverse_proxy"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        description="Detected stack element associated with hosting or delivery platform.",
    ),
    # F. Infrastructure
    RT.DOMAIN_USES_CDN: TaxonomySpec(
        relationship_type=RT.DOMAIN_USES_CDN, family="infrastructure", direction=RD.DIRECTED,
        allowed_source_types=["root_domain", "subdomain", "hostname"], allowed_target_types=["cdn_provider"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        stage22_mapping="HOSTNAME_USES_CDN",
        description="Domain/hostname routes through CDN edge provider.",
    ),
    RT.DOMAIN_USES_REVERSE_PROXY: TaxonomySpec(
        relationship_type=RT.DOMAIN_USES_REVERSE_PROXY, family="infrastructure", direction=RD.DIRECTED,
        allowed_source_types=["root_domain", "subdomain", "hostname", "web_origin"], allowed_target_types=["reverse_proxy"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        description="Domain/origin served behind reverse proxy.",
    ),
    RT.WEB_ORIGIN_HOSTED_BY_PROVIDER: TaxonomySpec(
        relationship_type=RT.WEB_ORIGIN_HOSTED_BY_PROVIDER, family="infrastructure", direction=RD.DIRECTED,
        allowed_source_types=["web_origin", "hostname"], allowed_target_types=["hosting_provider"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        stage22_mapping="IP_USES_CLOUD_PROVIDER",
        description="Web origin hosted on identified cloud/hosting provider.",
    ),
    RT.IP_ASSOCIATED_WITH_ASN: TaxonomySpec(
        relationship_type=RT.IP_ASSOCIATED_WITH_ASN, family="infrastructure", direction=RD.DIRECTED,
        allowed_source_types=["ipv4", "ipv6"], allowed_target_types=["asn"],
        default_epistemic_class=EC.SOURCE_REPORTED, required_evidence_fields=["obs_id"],
        stage22_mapping="IP_IN_ASN",
        description="IP routed via ASN.",
    ),
    RT.SERVICE_ASSOCIATED_WITH_INFRASTRUCTURE: TaxonomySpec(
        relationship_type=RT.SERVICE_ASSOCIATED_WITH_INFRASTRUCTURE, family="infrastructure", direction=RD.DIRECTED,
        allowed_source_types=["network_service"], allowed_target_types=["hosting_provider", "cdn_provider", "reverse_proxy", "infra_observation"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        description="Exposed service associated with edge or hosting infrastructure.",
    ),
    RT.HOSTNAME_SHARES_INFRASTRUCTURE: TaxonomySpec(
        relationship_type=RT.HOSTNAME_SHARES_INFRASTRUCTURE, family="infrastructure", direction=RD.UNDIRECTED,
        allowed_source_types=["hostname", "subdomain", "root_domain", "web_origin"],
        allowed_target_types=["hostname", "subdomain", "root_domain", "web_origin"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        ownership_implied=False, stage22_mapping="SHARED_INFRASTRUCTURE",
        description="Hostnames/origins share CDN/ASN/hosting/certificate infrastructure.",
        safety_note="Shared edge or hosting infrastructure does NOT establish common ownership.",
    ),
    RT.APPLICATION_DEPLOYED_ON_PLATFORM: TaxonomySpec(
        relationship_type=RT.APPLICATION_DEPLOYED_ON_PLATFORM, family="infrastructure", direction=RD.DIRECTED,
        allowed_source_types=["frontend_app", "web_origin"], allowed_target_types=["hosting_provider", "infra_observation"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        description="Application deployed on platform per non-CDN origin evidence.",
        safety_note="CDN edge IP alone never implies origin server or deployment identity.",
    ),
    RT.ORIGIN_OBSERVATION_ASSOCIATED_WITH_EDGE: TaxonomySpec(
        relationship_type=RT.ORIGIN_OBSERVATION_ASSOCIATED_WITH_EDGE, family="infrastructure", direction=RD.DIRECTED,
        allowed_source_types=["web_origin", "hostname", "infra_observation"], allowed_target_types=["cdn_provider", "waf_product", "reverse_proxy"],
        default_epistemic_class=EC.INFERRED, required_evidence_fields=["obs_id"],
        description="Origin HTTP/DNS observation linked with detected edge/CDN/WAF node.",
    ),
    # G. External Intelligence
    RT.ENTITY_REPORTED_BY_PROVIDER: TaxonomySpec(
        relationship_type=RT.ENTITY_REPORTED_BY_PROVIDER, family="external_intel", direction=RD.DIRECTED,
        allowed_source_types=["root_domain", "subdomain", "hostname", "ipv4", "ipv6", "url", "technology"],
        allowed_target_types=["provider_identity"],
        default_epistemic_class=EC.SOURCE_REPORTED, required_evidence_fields=["obs_id", "source_provider"],
        description="Canonical entity reported by Stage 40 external intelligence provider.",
    ),
    RT.ENTITY_REFERENCED_BY_EXTERNAL_SOURCE: TaxonomySpec(
        relationship_type=RT.ENTITY_REFERENCED_BY_EXTERNAL_SOURCE, family="external_intel", direction=RD.DIRECTED,
        allowed_source_types=["root_domain", "subdomain", "hostname", "ipv4", "ipv6", "url"],
        allowed_target_types=["external_source_record", "provider_observation"],
        default_epistemic_class=EC.SOURCE_REPORTED, required_evidence_fields=["obs_id"],
        description="Entity referenced in external passive dataset record.",
    ),
    RT.PROVIDER_OBS_CORROBORATES_OBS: TaxonomySpec(
        relationship_type=RT.PROVIDER_OBS_CORROBORATES_OBS, family="external_intel", direction=RD.BIDIRECTIONAL,
        allowed_source_types=["provider_observation"], allowed_target_types=["scan_observation", "dns_observation", "network_observation"],
        default_epistemic_class=EC.DERIVED, required_evidence_fields=["obs_id"],
        description="Independent provider observation agrees with local ReconX observation.",
    ),
    RT.PROVIDER_OBS_CONFLICTS_WITH_OBS: TaxonomySpec(
        relationship_type=RT.PROVIDER_OBS_CONFLICTS_WITH_OBS, family="external_intel", direction=RD.BIDIRECTIONAL,
        allowed_source_types=["provider_observation"], allowed_target_types=["scan_observation", "dns_observation", "network_observation"],
        default_epistemic_class=EC.CONFLICTING, required_evidence_fields=["obs_id"],
        description="External provider record contradicts stronger or newer local observation.",
    ),
    RT.ENTITY_ASSOCIATED_WITH_EXTERNAL_RECORD: TaxonomySpec(
        relationship_type=RT.ENTITY_ASSOCIATED_WITH_EXTERNAL_RECORD, family="external_intel", direction=RD.DIRECTED,
        allowed_source_types=["root_domain", "subdomain", "hostname", "ipv4", "ipv6"],
        allowed_target_types=["external_source_record", "provider_observation"],
        default_epistemic_class=EC.SOURCE_REPORTED, required_evidence_fields=["obs_id"],
        description="Entity linked to external intelligence record with source-specific ID.",
    ),
    # H. Tool & Evidence (isolated from target infrastructure by default)
    RT.OBS_PRODUCED_BY_TOOL: TaxonomySpec(
        relationship_type=RT.OBS_PRODUCED_BY_TOOL, family="tool_evidence", direction=RD.DIRECTED,
        allowed_source_types=["scan_observation", "dns_observation", "network_observation", "infra_observation"],
        allowed_target_types=["tool_identity"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        is_tool_ecosystem=True,
        description="Observation recorded by local tool execution.",
    ),
    RT.OBS_RETURNED_BY_PROVIDER: TaxonomySpec(
        relationship_type=RT.OBS_RETURNED_BY_PROVIDER, family="tool_evidence", direction=RD.DIRECTED,
        allowed_source_types=["provider_observation", "external_source_record"],
        allowed_target_types=["provider_identity"],
        default_epistemic_class=EC.SOURCE_REPORTED, required_evidence_fields=["obs_id"],
        is_tool_ecosystem=True,
        description="Observation returned by external intelligence provider.",
    ),
    RT.OBS_SUPPORTED_BY_EVIDENCE_ARTIFACT: TaxonomySpec(
        relationship_type=RT.OBS_SUPPORTED_BY_EVIDENCE_ARTIFACT, family="tool_evidence", direction=RD.DIRECTED,
        allowed_source_types=["scan_observation", "dns_observation", "network_observation"],
        allowed_target_types=["evidence_artifact"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        is_tool_ecosystem=True,
        description="Observation cryptographically or structurally linked to raw artifact.",
    ),
    RT.TOOL_IMPLEMENTS_CAPABILITY: TaxonomySpec(
        relationship_type=RT.TOOL_IMPLEMENTS_CAPABILITY, family="tool_evidence", direction=RD.DIRECTED,
        allowed_source_types=["tool_identity"], allowed_target_types=["dependency_identity"],
        default_epistemic_class=EC.SOURCE_REPORTED, required_evidence_fields=["obs_id"],
        is_tool_ecosystem=True,
        description="Tool provides declared reconnaissance capability.",
    ),
    RT.TOOL_USES_ADAPTER: TaxonomySpec(
        relationship_type=RT.TOOL_USES_ADAPTER, family="tool_evidence", direction=RD.DIRECTED,
        allowed_source_types=["tool_identity"], allowed_target_types=["adapter_identity"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        is_tool_ecosystem=True,
        description="Tool executes via registered ReconX adapter.",
    ),
    RT.TOOL_HAS_HEALTH_OBSERVATION: TaxonomySpec(
        relationship_type=RT.TOOL_HAS_HEALTH_OBSERVATION, family="tool_evidence", direction=RD.DIRECTED,
        allowed_source_types=["tool_identity", "provider_identity"], allowed_target_types=["health_check_record", "tool_version"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        is_tool_ecosystem=True,
        description="Tool or provider health reliability observation from Stage 42.",
    ),
    RT.EVIDENCE_SUPPORTS_RELATIONSHIP: TaxonomySpec(
        relationship_type=RT.EVIDENCE_SUPPORTS_RELATIONSHIP, family="tool_evidence", direction=RD.DIRECTED,
        allowed_source_types=["evidence_artifact"], allowed_target_types=["relationship_record"],
        default_epistemic_class=EC.DIRECTLY_OBSERVED, required_evidence_fields=["obs_id"],
        is_tool_ecosystem=True,
        description="Evidence artifact supports correlated relationship.",
    ),
}


def get_taxonomy_spec(rel_type: RT | str) -> Optional[TaxonomySpec]:
    try:
        key = rel_type if isinstance(rel_type, RT) else RT(str(rel_type).strip().lower())
    except ValueError:
        return None
    return RELATIONSHIP_TAXONOMY.get(key)


def is_valid_relationship_type(rel_type: str) -> bool:
    return get_taxonomy_spec(rel_type) is not None
