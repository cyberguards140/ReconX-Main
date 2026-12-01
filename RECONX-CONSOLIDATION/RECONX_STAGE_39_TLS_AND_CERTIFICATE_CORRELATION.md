# ReconX Stage 39 — TLS & Certificate Correlation Report

**Source:** [ingestion.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/ingestion.py#L690-L764)

## 1. TLS Certificate & Handshake Signals Correlated
Stage 39 ingests Stage 17 `CertificateDossier` and Stage 21 `TLSObservation` (`negotiated_protocol`, `negotiated_cipher`, `alpn_result.negotiated`, `leaf_certificate.issuer_org`, `subject_cn`, `san_entries`, `fingerprint_sha256`):
- Detects shared edge certificates (`shared_edge_cert=True` when SAN count indicates multi-tenant edge or shared edge CN/issuer patterns like `sni.cloudflaressl.com`).
- Matches TLS issuer/CN metadata to edge providers (`cloudflare_cdn`, `amazon_cloudfront`, `fastly_cdn`, `akamai_cdn`, `imperva_cdn`) weighted by `tls_evidence_weight` (`default=0.78`).
- Populates `TlsCorrelationRecord` in SQLite table `infra_intel_tls_correlations` and links `DOMAIN -> CERTIFICATE` edges (`SERVICE_PRESENTS_CERT`) in Stage 22 topology.

## 2. Verification & Bug Fixed During Testing
- Caught and resolved `ALPNResult.negotiated` vs `selected_protocol` attribute mismatch in `ingestion.py:761` so Stage 21 `ALPNResult` instances extract ALPN cleanly (`h2`, `http/1.1`).
- Verified in `test_stage39_multi_stage_reuse_and_conservative_origin_edge`.
- Does not synthesize TLS handshakes without Stage 17/21 dossiers or passive TLS fixtures.
