# STAGE 41 — Stage 39 Infrastructure & Stage 20 Integration

**Audit Date:** 2026-11-29  
**Source Modules:** [ingestion.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/ingestion.py), [version_engine.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/version_engine.py), [graph.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/graph.py)

---

## 1. Stage 39 Hosting & Edge Context (`ingest_stage39_infrastructure`)

Stage 41 queries `infra_intel_service` (`Stage 39`) for `InfraClassificationRecord` entries per target/domain, attaching `infra_context = "{provider_name} ({infra_role})"` onto matching application observations and projecting `INFRASTRUCTURE` nodes (`tech_to_hosting_infra` edges) into Stage 22 topology.
This allows operators to distinguish vendor-managed CDN/edge platforms (`Cloudflare Edge`, `AWS CloudFront`) from self-hosted server software cleanly.

## 2. Stage 20 Service Version Reuse (`ingest_stage20_versions`)

- Stage 41 reuses Stage 20 `VersionNormalizer.normalize_version()` inside `LifecycleVersionEngine.parse_version()` rather than re-inventing OS distribution extraction.
- Direct `ServiceVersionObservation` inputs from Stage 20 (such as OpenSSH `8.9p1 Ubuntu-3ubuntu0.10`) ingest cleanly with `disclosure_state` mapped to Stage 41 `source_confidence_kind`, preserving `distribution_suffix = "Ubuntu-3ubuntu0.10"` and `build_or_revision = "p1"` while keeping original version strings intact.
