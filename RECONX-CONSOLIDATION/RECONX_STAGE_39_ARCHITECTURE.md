# ReconX Stage 39 — Architecture Report

**Evidence Source:** [src/reconx/core/infra_intel/](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/service.py)

## 1. Intelligence Pipeline Alignment
Stage 39 implements ReconX's local-first workflow:
`Collect (Stages 12–38 + Opt-In Bounded GET/HEAD) -> Normalize (Providers, IPs, CNAMEs) -> Correlate (Evidence Bucketing & WAF/Origin State Machines) -> Graph Project (Stage 22) -> Snapshot & Diff -> Persist (SQLite FK p400_30) -> Redacted Export / UI`.

## 2. Layered Module Responsibilities
- **Ingress & Reuse (`ingestion.py`):** Consumes Stages 12–13 DNS dossiers/records, Stage 14 IP/ASN/RDAP dossiers, Stage 15 longest-prefix Cloud/CDN CIDRs (`cloud_dataset_manager`), Stages 17 & 21 X.509/TLS telemetry, Stages 19–20 service/version records, Stage 24 HTTP headers/cookies/cache/WAF indicators, and Stage 38 technology detections without copying Stage 38 tables.
- **Correlation Engine (`correlator.py`):** Groups raw signals by `(domain, provider_id, infra_role)` (or unmerged when `enable_evidence_correlation=False`), deduplicates `(evidence_source, rule_id, source_location)`, evaluates WAF distinction (`CDN_DETECTED_WAF_UNKNOWN` vs explicit WAF products), and enforces conservative `OriginEdgeState` attribution.
- **Persistence & State (`persistence.py`):** Stores `InfraIntelSession`, `InfraClassificationRecord`, `InfraEvidenceRecord`, `DnsCnameChainRecord`, `AsnIpAssociationRecord`, `TlsCorrelationRecord`, `InfraConflictRecord`, `InfraOverrideRecord`, `InfraSnapshot`, and `InfraChangeRecord` cleanly in SQLite (`reconx.db`).
- **Presentation (`cli/infra_intel.py`, `api/routes/infra_intel.py`, `reconx-dashboard-v2.html`):** All surfaces bind to the single `InfraIntelService` and `get_stage39_parameter_schema()` source of truth.

## 3. Limitations & Boundaries
- Strictly non-invasive: never attempts WAF bypass, payload fuzzing, or unauthorized origin IP brute-forcing (`prevent_waf_bypass_probes=True`, `read_only_validation_only=True`).
- Does not modify existing Stage 22 `TopologyRelationshipType` enum members (`37` unchanged).
