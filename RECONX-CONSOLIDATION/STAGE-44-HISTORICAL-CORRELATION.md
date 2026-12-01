# STAGE 44 — Historical Correlation & Temporal Intelligence

Implemented in [history.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/history.py) and stored in `corr_historical_states` & `corr_graph_snapshots`:
- Emits typed transitions: `newly_discovered`, `corroborated`, `confidence_increased`, `confidence_decreased`, `changed`, `no_longer_observed`, `contradicted`, `superseded`, `restored`, `expired`.
- **Non-Destructive Guarantee:** Relationships omitted by a single full run transition to `not_observed_latest` (`no_longer_observed`) rather than being deleted, and transition back to `restored` when re-observed (`test_temporal_history_and_per_rule_error_isolation`).
- Supports baseline-to-current correlation snapshot comparison (`GET /api/v1/correlation/history/compare`, CLI `reconx correlation history --compare`).
