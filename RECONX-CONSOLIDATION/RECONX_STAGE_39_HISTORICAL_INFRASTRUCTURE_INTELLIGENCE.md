# ReconX Stage 39 — Historical Infrastructure Intelligence Report

**Source:** [history.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/history.py)

## 1. Snapshot Digest & Drift Tracking
When `enable_historical_comparison=True`, every session computes a deterministic `InfraSnapshot` with SHA-256 `content_sha256` over sorted classifications, IPs per domain, ASNs per domain, CNAME final targets, and leaf TLS certificate SHA-256 fingerprints.
`compare_snapshots(baseline_id, current_id)` (and `compare_sessions`) emits typed `InfraChangeRecord` events:
- `newly_observed`, `no_longer_observed`, `provider_changed`, `ip_changed`, `asn_changed`, `dns_chain_changed`, `certificate_changed`, `reclassified`, `rule_updated` (`rule_version_changed=True` if `ruleset_version` changed).

## 2. Verification & Limitations
- Verified in `test_stage39_conflicts_overrides_optin_validation_and_history_diff` (CloudFront `13.32.0.10` -> Fastly `151.101.1.69` AS54113 shift produced expected `IP_CHANGED` / `PROVIDER_CHANGED` deltas).
- Snapshot & change records persist cleanly in `infra_intel_snapshots` and `infra_intel_changes`.
- Diff comparisons distinguish genuine infrastructure drift vs rule version upgrades via `ruleset_version`.
