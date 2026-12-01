"""
ReconX Stage 39 — Canonical WAF, CDN, Reverse Proxy & Hosting Infrastructure Intelligence Models.

Strictly separates CDN edge networks, Web Application Firewall (WAF) products/states,
reverse proxies, load balancers, cloud/hosting/managed platforms, DNS providers, registrars,
and AS operators, while maintaining conservative origin-versus-edge classifications.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


class ConfigValueSource(str, Enum):
    NOT_PROVIDED = "not_provided"
    EXPLICITLY_OFF = "explicitly_off"
    EXPLICITLY_ON = "explicitly_on"
    INHERITED_DEFAULT = "inherited_default"


class ResolvedFlag(BaseModel):
    model_config = ConfigDict(extra="ignore")

    param_id: str
    value: bool
    source: ConfigValueSource


class InfraCategory(str, Enum):
    CDN = "cdn"
    WAF = "waf"
    REVERSE_PROXY = "reverse_proxy"
    HOSTING_PROVIDER = "hosting_provider"
    CLOUD_PROVIDER = "cloud_provider"
    MANAGED_PLATFORM = "managed_platform"
    LOAD_BALANCER = "load_balancer"
    DNS_PROVIDER = "dns_provider"
    REGISTRAR = "registrar"
    AS_OPERATOR = "as_operator"
    EDGE_NETWORK = "edge_network"
    UNKNOWN = "unknown"


class WafDetectionState(str, Enum):
    EXPLICITLY_IDENTIFIED_PRODUCT = "explicitly_identified_product"
    STRONG_WAF_PROVIDER = "strong_waf_provider"
    WAF_BEHAVIOR_OBSERVED = "waf_behavior_observed"
    SUSPECTED_WAF_PRESENCE = "suspected_waf_presence"
    CDN_DETECTED_WAF_UNKNOWN = "cdn_detected_waf_unknown"
    NO_WAF_EVIDENCE = "no_waf_evidence"
    CONFLICTING_EVIDENCE = "conflicting_evidence"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class ProxyConfidenceState(str, Enum):
    DIRECTLY_IDENTIFIED_PROXY = "directly_identified_proxy"
    STRONG_PROXY_INDICATION = "strong_proxy_indication"
    GENERIC_PROXY_BEHAVIOR = "generic_proxy_behavior"
    UNKNOWN_PROXY = "unknown_proxy"
    CONFLICTING_EVIDENCE = "conflicting_evidence"


class OriginEdgeState(str, Enum):
    EDGE_STRONGLY_INDICATED = "edge_strongly_indicated"
    HOSTING_INDICATED = "hosting_indicated"
    ORIGIN_EXPLICITLY_KNOWN = "origin_explicitly_known"
    ORIGIN_SUSPECTED = "origin_suspected"
    ORIGIN_UNKNOWN = "origin_unknown"
    SHARED_INFRASTRUCTURE = "shared_infrastructure"
    CONFLICTING_EVIDENCE = "conflicting_evidence"


class InfraConfidenceBand(str, Enum):
    CONFIRMED_MULTI_SOURCE = "confirmed_multi_source"
    STRONGLY_SUPPORTED = "strongly_supported"
    PROBABLE = "probable"
    WEAK_INDICATION = "weak_indication"
    CONFLICTING = "conflicting"
    AMBIGUOUS = "ambiguous"
    HISTORICAL_ONLY = "historical_only"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    REJECTED_FALSE_POSITIVE = "rejected_false_positive"


class InfraEvidenceSource(str, Enum):
    DNS_A_AAAA = "dns_a_aaaa"
    DNS_CNAME = "dns_cname"
    DNS_NS = "dns_ns"
    DNS_MX_TXT = "dns_mx_txt"
    IP_DATASET_CIDR = "ip_dataset_cidr"
    ASN_REGISTRY = "asn_registry"
    RDAP_OWNERSHIP = "rdap_ownership"
    HTTP_HEADER = "http_header"
    HTTP_CACHE_HEADER = "http_cache_header"
    HTTP_COOKIE_NAME = "http_cookie_name"
    HTTP_WAF_BEHAVIOR = "http_waf_behavior"
    HTTP_REDIRECT_CHAIN = "http_redirect_chain"
    TLS_CERTIFICATE = "tls_certificate"
    TLS_HANDSHAKE_ALPN = "tls_handshake_alpn"
    STAGE20_SERVICE = "stage20_service"
    STAGE31_CDN_CORRELATOR = "stage31_cdn_correlator"
    STAGE38_TECH_DETECTION = "stage38_tech_detection"
    HISTORICAL_OBSERVATION = "historical_observation"
    BOUNDED_OPTIN_VALIDATION = "bounded_optin_validation"
    MANUAL_INPUT = "manual_input"


class InfraMatchingMethod(str, Enum):
    CNAME_SUFFIX_REGEX = "cname_suffix_regex"
    NS_PATTERN = "ns_pattern"
    CIDR_LONGEST_PREFIX = "cidr_longest_prefix"
    ASN_LOOKUP = "asn_lookup"
    HTTP_HEADER_REGEX = "http_header_regex"
    HTTP_COOKIE_NAME = "http_cookie_name"
    WAF_RESPONSE_PATTERN = "waf_response_pattern"
    TLS_ISSUER_SAN_MATCH = "tls_issuer_san_match"
    DNS_DISTRIBUTION_ANALYSIS = "dns_distribution_analysis"
    STAGE38_TECH_MAP = "stage38_tech_map"
    STAGE15_CLOUD_MAP = "stage15_cloud_map"


class ConflictKind(str, Enum):
    PROVIDER_CONTRADICTION = "provider_contradiction"
    ORIGIN_EDGE_AMBIGUITY = "origin_edge_ambiguity"
    CDN_WITHOUT_WAF_SPLIT = "cdn_without_waf_split"
    SPOOF_SUSPICION = "spoof_suspicion"
    CNAME_IP_MISMATCH = "cname_ip_mismatch"
    TLS_EDGE_MISMATCH = "tls_edge_mismatch"


class DuplicateEvidencePolicy(str, Enum):
    DEDUP_BY_SOURCE_AND_RULE = "dedup_by_source_and_rule"
    KEEP_ALL_OCCURRENCES = "keep_all_occurrences"


class ConflictingEvidencePolicy(str, Enum):
    PRESERVE_CONFLICTING_CANDIDATES = "preserve_conflicting_candidates"
    FLAG_DOMINANT_KEEP_CONFLICTS = "flag_dominant_keep_conflicts"


class ClassificationPolicy(str, Enum):
    CONSERVATIVE_EVIDENCE_FIRST = "conservative_evidence_first"
    MULTI_SOURCE_REQUIRED_HIGH_CONF = "multi_source_required_high_conf"
    STRICT_CONFIRMED_ONLY = "strict_confirmed_only"


class OverrideAction(str, Enum):
    REJECT_CLASSIFICATION = "reject_classification"
    CORRECT_PROVIDER = "correct_provider"
    CORRECT_ROLE = "correct_role"
    ADJUST_CONFIDENCE = "adjust_confidence"
    MARK_ORIGIN_CONFIRMED = "mark_origin_confirmed"


class InfraChangeType(str, Enum):
    NEWLY_OBSERVED = "newly_observed"
    NO_LONGER_OBSERVED = "no_longer_observed"
    PROVIDER_CHANGED = "provider_changed"
    IP_CHANGED = "ip_changed"
    ASN_CHANGED = "asn_changed"
    DNS_CHAIN_CHANGED = "dns_chain_changed"
    CERTIFICATE_CHANGED = "certificate_changed"
    RECLASSIFIED = "reclassified"
    HISTORICAL_ONLY = "historical_only"
    CONFLICTING = "conflicting"
    RULE_UPDATED = "rule_updated"


class InfraProviderIdentity(BaseModel):
    model_config = ConfigDict(extra="ignore")

    provider_id: str
    canonical_name: str
    category: InfraCategory = InfraCategory.UNKNOWN
    website: Optional[str] = None
    asns: List[int] = Field(default_factory=list)
    aliases: List[str] = Field(default_factory=list)
    is_builtin: bool = True
    description: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class InfraProviderRule(BaseModel):
    model_config = ConfigDict(extra="ignore")

    rule_id: str
    provider_id: str
    provider_name: str
    category: InfraCategory
    waf_product: Optional[str] = None
    proxy_product: Optional[str] = None
    evidence_source: InfraEvidenceSource
    matching_method: InfraMatchingMethod
    header_name: Optional[str] = None
    pattern: str
    confidence_weight: float = 0.80
    priority: int = 50
    spoofable: bool = False
    rule_version: str = "1.0.0"
    enabled: bool = True
    is_builtin: bool = True
    documentation: str = ""


class InfraEvidenceRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    evidence_id: str = Field(default_factory=lambda: f"iev-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    classification_id: str = ""
    rule_id: str
    rule_version: str = "1.0.0"
    source_stage: str
    evidence_source: InfraEvidenceSource
    matching_method: InfraMatchingMethod
    source_location: str
    matched_pattern: str
    raw_excerpt_redacted: Optional[str] = None
    confidence_contribution: float = 0.75
    is_spoofable: bool = False
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class DnsCnameChainRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    chain_rec_id: str = Field(default_factory=lambda: f"idns-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    domain: str
    initial_hostname: str
    final_target: Optional[str] = None
    hop_count: int = 0
    chain_hops: List[Dict[str, Any]] = Field(default_factory=list)
    a_records: List[str] = Field(default_factory=list)
    aaaa_records: List[str] = Field(default_factory=list)
    nameservers: List[str] = Field(default_factory=list)
    mx_records: List[str] = Field(default_factory=list)
    txt_records: List[str] = Field(default_factory=list)
    dns_provider: Optional[str] = None
    registrar: Optional[str] = None
    traffic_distribution: str = "single_endpoint"
    min_ttl: Optional[int] = None
    has_loop: bool = False
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AsnIpAssociationRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    ip_rec_id: str = Field(default_factory=lambda: f"iasn-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    domain: str
    ip_address: str
    ip_version: int = 4
    ip_scope: str = "PUBLIC"
    asn: Optional[int] = None
    as_org: Optional[str] = None
    cidr: Optional[str] = None
    rdap_org: Optional[str] = None
    cloud_dataset_provider: Optional[str] = None
    cloud_dataset_service: Optional[str] = None
    region: Optional[str] = None
    origin_edge_state: OriginEdgeState = OriginEdgeState.ORIGIN_UNKNOWN
    is_anycast: bool = False
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TlsCorrelationRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    tls_corr_id: str = Field(default_factory=lambda: f"itls-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    domain: str
    port: int = 443
    issuer_org: Optional[str] = None
    subject_cn: Optional[str] = None
    san_domains: List[str] = Field(default_factory=list)
    san_count: int = 0
    cert_sha256: Optional[str] = None
    tls_version: Optional[str] = None
    cipher_suite: Optional[str] = None
    alpn: Optional[str] = None
    shared_edge_cert: bool = False
    matched_provider_id: Optional[str] = None
    consistent_with_edge: bool = True
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class InfraConflictRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    conflict_id: str = Field(default_factory=lambda: f"iconf-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    classification_id: str = ""
    domain: str
    conflict_kind: ConflictKind
    detail_a: str
    detail_b: str
    resolution_note: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class InfraOverrideRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    override_id: str = Field(default_factory=lambda: f"iov-{uuid.uuid4().hex[:12]}")
    session_id: Optional[str] = None
    classification_id: Optional[str] = None
    provider_id: Optional[str] = None
    action: OverrideAction
    corrected_provider: Optional[str] = None
    corrected_role: Optional[InfraCategory] = None
    adjusted_confidence: Optional[float] = None
    reason: str
    reviewer_note: Optional[str] = None
    created_by: str = "researcher"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class InfraClassificationRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    classification_id: str = Field(default_factory=lambda: f"icls-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    domain: str
    application: Optional[str] = None
    provider_id: str
    provider_name: str
    product_name: Optional[str] = None
    infra_role: InfraCategory
    waf_state: WafDetectionState = WafDetectionState.NO_WAF_EVIDENCE
    proxy_state: ProxyConfidenceState = ProxyConfidenceState.UNKNOWN_PROXY
    origin_edge_state: OriginEdgeState = OriginEdgeState.ORIGIN_UNKNOWN
    confidence: float = 0.70
    confidence_band: InfraConfidenceBand = InfraConfidenceBand.PROBABLE
    confidence_explanation: str = ""
    observed_ips: List[str] = Field(default_factory=list)
    observed_asns: List[int] = Field(default_factory=list)
    cname_chain: List[str] = Field(default_factory=list)
    related_tech_ids: List[str] = Field(default_factory=list)
    evidence_records: List[InfraEvidenceRecord] = Field(default_factory=list)
    evidence_sources: List[str] = Field(default_factory=list)
    matching_rules: List[str] = Field(default_factory=list)
    conflicts: List[InfraConflictRecord] = Field(default_factory=list)
    has_conflict: bool = False
    is_shared_infra: bool = False
    is_false_positive: bool = False
    overrides: List[InfraOverrideRecord] = Field(default_factory=list)
    limitations_note: str = ""
    rule_version: str = "3.9.0"
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class InfraSnapshot(BaseModel):
    model_config = ConfigDict(extra="ignore")

    snapshot_id: str = Field(default_factory=lambda: f"isnap-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    target: str
    canonical_key: str
    ruleset_version: str = "3.9.0"
    content_sha256: str
    total_classifications: int = 0
    digest: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class InfraChangeRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    change_id: str = Field(default_factory=lambda: f"ichg-{uuid.uuid4().hex[:12]}")
    baseline_snapshot_id: str
    current_snapshot_id: str
    target: str
    subject_identity: str
    change_type: InfraChangeType
    field_changed: str
    before_summary: Optional[str] = None
    after_summary: Optional[str] = None
    rule_version_changed: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class InfraDiffReport(BaseModel):
    model_config = ConfigDict(extra="ignore")

    baseline_snapshot_id: str
    current_snapshot_id: str
    target: str
    baseline_ruleset_version: str = "3.9.0"
    current_ruleset_version: str = "3.9.0"
    rule_version_changed: bool = False
    total_changes: int = 0
    newly_observed_count: int = 0
    no_longer_observed_count: int = 0
    provider_changed_count: int = 0
    ip_changed_count: int = 0
    asn_changed_count: int = 0
    dns_chain_changed_count: int = 0
    certificate_changed_count: int = 0
    reclassified_count: int = 0
    changes: List[InfraChangeRecord] = Field(default_factory=list)


class InfraIntelConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")

    profile: str = "passive_standard"
    # Classification toggles (15)
    enable_infra_intelligence: Optional[bool] = None
    enable_cdn_identification: Optional[bool] = None
    enable_waf_identification: Optional[bool] = None
    enable_reverse_proxy_identification: Optional[bool] = None
    enable_hosting_identification: Optional[bool] = None
    enable_cloud_provider_identification: Optional[bool] = None
    enable_load_balancer_identification: Optional[bool] = None
    enable_origin_edge_classification: Optional[bool] = None
    enable_dns_classification: Optional[bool] = None
    enable_asn_classification: Optional[bool] = None
    enable_http_classification: Optional[bool] = None
    enable_tls_classification: Optional[bool] = None
    enable_historical_comparison: Optional[bool] = None
    enable_graph_integration: Optional[bool] = None
    enable_evidence_correlation: Optional[bool] = None
    # Evidence & matching configuration (9)
    enable_stage38_reuse: Optional[bool] = None
    enable_cloud_dataset_matching: Optional[bool] = None
    signature_catalogue_path: Optional[str] = None
    min_confidence_threshold: float = 0.25
    dns_evidence_weight: float = 0.90
    asn_evidence_weight: float = 0.92
    http_evidence_weight: float = 0.85
    tls_evidence_weight: float = 0.78
    duplicate_evidence_policy: DuplicateEvidencePolicy = DuplicateEvidencePolicy.DEDUP_BY_SOURCE_AND_RULE
    conflicting_evidence_policy: ConflictingEvidencePolicy = ConflictingEvidencePolicy.PRESERVE_CONFLICTING_CANDIDATES
    classification_policy: ClassificationPolicy = ClassificationPolicy.CONSERVATIVE_EVIDENCE_FIRST
    historical_comparison_window_days: int = 90
    # Optional bounded validation settings (strictly opt-in, default OFF; 9)
    enable_optional_validation: Optional[bool] = None
    validation_scope_approved: Optional[bool] = None
    allowed_validation_methods: str = "HEAD,GET"
    max_validation_requests: int = 3
    validation_timeout_seconds: float = 5.0
    validation_concurrency: int = 2
    max_validation_response_bytes: int = 65536
    allow_validation_redirects: Optional[bool] = None
    read_only_validation_only: Optional[bool] = None
    # Resource bounds (9)
    max_domains_processed: int = 500
    max_dns_records: int = 5000
    max_cname_depth: int = 10
    max_evidence_records: int = 2000
    max_graph_nodes: int = 400
    max_graph_edges: int = 1200
    max_traversal_depth: int = 4
    processing_timeout_seconds: float = 30.0
    max_concurrency: int = 4
    allow_cancellation: Optional[bool] = None
    allow_custom_rules: Optional[bool] = None
    # Mandatory non-overridable privacy & safety guards (5)
    redact_sensitive_headers: Optional[bool] = None
    redact_cookie_values: Optional[bool] = None
    redact_secrets: Optional[bool] = None
    redact_exports: Optional[bool] = None
    prevent_waf_bypass_probes: Optional[bool] = None
    # Output toggles (10)
    output_json: Optional[bool] = None
    output_markdown: Optional[bool] = None
    output_html: Optional[bool] = None
    output_csv: Optional[bool] = None
    include_evidence: Optional[bool] = None
    include_confidence: Optional[bool] = None
    include_graph: Optional[bool] = None
    include_historical_changes: Optional[bool] = None
    include_conflicts: Optional[bool] = None
    include_provenance: Optional[bool] = None

    resolved_flags: Dict[str, ResolvedFlag] = Field(default_factory=dict)


class InfraIntelSession(BaseModel):
    model_config = ConfigDict(extra="ignore")

    session_id: str = Field(default_factory=lambda: f"infra-{uuid.uuid4().hex[:12]}")
    target: str
    profile: str = "passive_standard"
    status: str = "completed"
    cancelled: bool = False
    ruleset_version: str = "3.9.0"
    config: InfraIntelConfig = Field(default_factory=InfraIntelConfig)
    provider_catalogue: List[InfraProviderIdentity] = Field(default_factory=list)
    classifications: List[InfraClassificationRecord] = Field(default_factory=list)
    dns_chains: List[DnsCnameChainRecord] = Field(default_factory=list)
    asn_ip_records: List[AsnIpAssociationRecord] = Field(default_factory=list)
    tls_correlations: List[TlsCorrelationRecord] = Field(default_factory=list)
    conflicts: List[InfraConflictRecord] = Field(default_factory=list)
    overrides: List[InfraOverrideRecord] = Field(default_factory=list)
    snapshots: List[InfraSnapshot] = Field(default_factory=list)
    graph_metrics: Dict[str, Any] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None

    @property
    def summary_counts(self) -> Dict[str, int]:
        active = [c for c in self.classifications if not c.is_false_positive]
        return {
            "total_classifications": len(active),
            "cdn_count": sum(1 for c in active if c.infra_role == InfraCategory.CDN),
            "waf_count": sum(1 for c in active if c.infra_role == InfraCategory.WAF),
            "proxy_count": sum(1 for c in active if c.infra_role == InfraCategory.REVERSE_PROXY),
            "hosting_count": sum(
                1
                for c in active
                if c.infra_role in (InfraCategory.HOSTING_PROVIDER, InfraCategory.CLOUD_PROVIDER, InfraCategory.MANAGED_PLATFORM)
            ),
            "lb_count": sum(1 for c in active if c.infra_role == InfraCategory.LOAD_BALANCER),
            "dns_provider_count": sum(1 for c in active if c.infra_role == InfraCategory.DNS_PROVIDER),
            "conflict_count": sum(1 for c in active if c.has_conflict),
            "evidence_count": sum(len(c.evidence_records) for c in self.classifications),
            "dns_chain_count": len(self.dns_chains),
            "asn_ip_count": len(self.asn_ip_records),
            "tls_correlation_count": len(self.tls_correlations),
        }
